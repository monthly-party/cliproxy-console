"""bin/ wrappers find the real CLI, including when both sit in the same PATH directory."""
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
import json
import os
import subprocess
import tempfile
import threading
import unittest

from codex_compaction import CodexCompaction

BIN = Path(__file__).resolve().parents[1] / 'bin'


class RealCliLookup(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        # Port 9 is never the live proxy: codex-proxy asks the proxy for its models on every start.
        self.env = {'HOME': str(self.tmp), 'CLIPROXY_CONSOLE_CONFIG': str(self.tmp / 'none.env'), 'PROXY_PORT': '9'}

    def fake_cli(self, directory, name):
        directory.mkdir(parents=True, exist_ok=True)
        path = directory / name
        path.write_text(f'#!/bin/sh\necho "real {name} $*"\n')
        path.chmod(0o755)
        return path

    def run_wrapper(self, wrapper, path_dirs, argument='--version'):
        env = {**self.env, 'PATH': ':'.join(str(d) for d in path_dirs) + ':/usr/bin:/bin'}
        return subprocess.run([str(wrapper), argument], capture_output=True, text=True, env=env, timeout=10)

    def test_finds_cli_next_to_the_linked_wrapper(self):
        # The usual install: claude and the claude-proxy link both live in ~/.local/bin.
        local_bin = self.tmp / '.local/bin'
        self.fake_cli(local_bin, 'claude')
        os.symlink(BIN / 'claude-proxy', local_bin / 'claude-proxy')
        done = self.run_wrapper(local_bin / 'claude-proxy', [local_bin])
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(done.stdout.strip(), 'real claude --version')

    def test_skips_a_wrapper_linked_under_the_cli_name(self):
        shadow, real = self.tmp / 'shadow', self.tmp / 'real'
        shadow.mkdir()
        os.symlink(BIN / 'codex-proxy', shadow / 'codex')
        self.fake_cli(real, 'codex')
        done = self.run_wrapper(shadow / 'codex', [shadow, real])
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(done.stdout.strip(), 'real codex --version')

    def test_update_goes_straight_to_the_real_cli(self):
        # The console's Update button runs `<wrapper> update`: no client key and no proxy flags.
        local_bin = self.tmp / '.local/bin'
        for name in ('claude', 'codex'):
            self.fake_cli(local_bin, name)
            os.symlink(BIN / f'{name}-proxy', local_bin / f'{name}-proxy')
            done = self.run_wrapper(local_bin / f'{name}-proxy', [local_bin], 'update')
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertEqual(done.stdout.strip(), f'real {name} update')

    def test_claude_keeps_its_own_model_list(self):
        # Gateway discovery makes Claude Code list every pooled GPT model under a claude-* alias.
        local_bin = self.tmp / '.local/bin'
        cli = self.fake_cli(local_bin, 'claude')
        cli.write_text('#!/bin/sh\necho "$ANTHROPIC_BASE_URL ${CLAUDE_CODE_ENABLE_GATEWAY_MODEL_DISCOVERY-unset}"\n')
        os.symlink(BIN / 'claude-proxy', local_bin / 'claude-proxy')
        self.env['CLIPROXYAPI_CLIENT_KEY'] = 'test-key'
        done = self.run_wrapper(local_bin / 'claude-proxy', [local_bin], '-p')
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(done.stdout.strip(), 'http://127.0.0.1:9 unset')

    def codex_flags(self):
        done = self.run_wrapper(self.tmp / '.local/bin/codex-proxy', [self.tmp / '.local/bin'], 'app-server')
        self.assertEqual(done.returncode, 0, done.stderr)
        return done.stdout

    def test_codex_declares_remote_compaction_only_while_the_setting_is_on(self):
        # Codex skips background compaction, without an error, unless the provider declares v2.
        flag = '-c model_providers.cliproxy.capabilities.remote_compaction="v2"'
        self.fake_cli(self.tmp / '.local/bin', 'codex')
        os.symlink(BIN / 'codex-proxy', self.tmp / '.local/bin/codex-proxy')
        self.env['CLIPROXYAPI_CLIENT_KEY'] = 'test-key'
        console_dir = self.tmp / '.local/share/cliproxy/console'
        self.assertNotIn(flag, self.codex_flags())
        console_dir.mkdir(parents=True)
        self.assertNotIn(flag, self.codex_flags())
        CodexCompaction(console_dir).change(True)
        self.assertIn(flag, self.codex_flags())
        self.assertTrue(self.codex_flags().startswith('real codex app-server -c '))
        CodexCompaction(console_dir).change(False)
        self.assertNotIn(flag, self.codex_flags())

    def test_codex_reads_the_setting_from_the_configured_console_directory(self):
        self.fake_cli(self.tmp / '.local/bin', 'codex')
        os.symlink(BIN / 'codex-proxy', self.tmp / '.local/bin/codex-proxy')
        self.env['CLIPROXYAPI_CLIENT_KEY'] = 'test-key'
        console_dir = self.tmp / 'my console'
        console_dir.mkdir()
        (self.tmp / 'none.env').write_text(f'CONSOLE_DIR="{console_dir}"\n')
        CodexCompaction(console_dir).change(True)
        self.assertIn('remote_compaction="v2"', self.codex_flags())

    def serve_models(self, *slugs):
        requests = []

        class Models(BaseHTTPRequestHandler):
            def do_GET(self):
                requests.append((self.path, self.headers['Authorization']))
                self.send_response(200)
                self.end_headers()
                self.wfile.write(json.dumps({'models': [{'slug': slug, 'context_window': 400000} for slug in slugs]}).encode())

            def log_message(self, *args):
                pass

        server = HTTPServer(('127.0.0.1', 0), Models)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.env['PROXY_PORT'] = str(server.server_port)
        return server, requests

    def test_codex_lists_the_pool_without_claude_models(self):
        self.fake_cli(self.tmp / '.local/bin', 'codex')
        os.symlink(BIN / 'codex-proxy', self.tmp / '.local/bin/codex-proxy')
        self.env['CLIPROXYAPI_CLIENT_KEY'] = 'test-key'
        saved = self.tmp / '.cache/cliproxy-console/codex-models.json'
        flag = f'-c model_catalog_json="{saved}"'
        # No proxy and nothing saved yet: Codex still starts, on the proxy's full list.
        self.assertNotIn('model_catalog_json', self.codex_flags())
        server, requests = self.serve_models('gpt-6.3-astra', 'claude-opus-5-6', 'codex-auto-review')
        self.assertIn(flag, self.codex_flags())
        self.assertEqual(requests, [('/v1/models?client_version=--version', 'Bearer test-key')])
        kept = [{'slug': slug, 'context_window': 400000} for slug in ('gpt-6.3-astra', 'codex-auto-review')]
        self.assertEqual(json.loads(saved.read_text()), {'models': kept})
        server.shutdown()
        server.server_close()
        # The proxy is down: the last saved list is used, so Claude models don't come back.
        self.assertIn(flag, self.codex_flags())

    def test_reports_a_missing_cli(self):
        empty = self.tmp / 'empty'
        empty.mkdir()
        os.symlink(BIN / 'codex-proxy', empty / 'codex-proxy')
        done = self.run_wrapper(empty / 'codex-proxy', [empty])
        self.assertEqual(done.returncode, 127)
        self.assertIn('Cannot find the codex CLI', done.stderr)


if __name__ == '__main__':
    unittest.main()

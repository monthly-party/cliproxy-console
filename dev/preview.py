#!/usr/bin/env python3
"""Open the real dashboard on fake data: python3 dev/preview.py [port]

Serves gateway/dashboard.html unchanged except for a dataset switch at the bottom of the
page, and answers its API calls from dev/fixtures.py. ?data=worst picks a dataset and
survives a reload. Loopback only; never talks to the proxy and is not part of a deploy.
"""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qsl, urlsplit
import json
import sys

from fixtures import DATASETS, Dataset

PAGE = Path(__file__).resolve().parents[1] / 'gateway/dashboard.html'
PREFIX = '/v8/management'
SWITCH = '''<script>
(() => {
  const chosen = new URLSearchParams(location.search).get('data') || 'demo';
  const original = window.fetch;
  window.fetch = (url, options = {}) => original(url, { ...options, headers: { ...options.headers, 'X-Preview-Data': chosen } });
  addEventListener('DOMContentLoaded', () => {
    const bar = document.createElement('nav');
    bar.id = 'preview-switch';
    bar.style.cssText = 'position:fixed;left:50%;bottom:max(8px,var(--tabbar,0px));transform:translateX(-50%);z-index:99;display:flex;padding:2px;border-radius:7px;background:#8a8f98;font:600 11px system-ui';
    bar.innerHTML = NAMES.map((name) => `<a href="?data=${name}${location.hash}" style="padding:3px 8px;border-radius:5px;color:${name === chosen ? '#111;background:#fff' : '#fff'}">${name}</a>`).join('');
    if (!new URLSearchParams(location.search).has('bare')) document.body.append(bar);
  });
})();
</script>
<script>
'use strict';'''


class Preview(BaseHTTPRequestHandler):
    datasets = {}

    def log_message(self, *_):
        pass

    def send(self, status, body, kind):
        self.send_response(status)
        self.send_header('Content-Type', kind)
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(body)

    def answer(self):
        url = urlsplit(self.path)
        if url.path in ('/', '/management.html'):
            page = PAGE.read_text().replace("<script>\n'use strict';", SWITCH.replace('NAMES', json.dumps(DATASETS)), 1)
            self.send(200, page.encode(), 'text/html; charset=utf-8')
            return
        name = self.headers.get('X-Preview-Data', 'demo')
        if name not in DATASETS or not url.path.startswith(PREFIX):
            self.send(404, b'{}', 'application/json')
            return
        dataset = self.datasets.setdefault(name, Dataset(name))
        body = json.loads(self.rfile.read(int(self.headers.get('Content-Length') or 0)) or '{}')
        reply = dataset.reply(self.command, url.path.removeprefix(PREFIX), dict(parse_qsl(url.query)), body)
        status, document = reply or (404, {'error': 'not_in_preview'})
        self.send(status, json.dumps(document).encode(), 'application/json')

    do_GET = do_POST = do_DELETE = answer


if __name__ == '__main__':
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8330
    print(f'http://127.0.0.1:{port}/management.html?data=demo')
    ThreadingHTTPServer(('127.0.0.1', port), Preview).serve_forever()

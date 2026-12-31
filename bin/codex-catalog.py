#!/usr/bin/env python3
"""Save the proxy's Codex model list without Claude models and print the file's path.

Usage: codex-catalog.py <models url> <output of `codex --version`>
Prints nothing when the proxy can't be reached and no earlier list was saved.
"""
from pathlib import Path
import json
import os
import sys
import tempfile
import urllib.request

CACHE = Path(os.environ.get('XDG_CACHE_HOME') or Path.home() / '.cache') / 'cliproxy-console'
SAVED = CACHE / 'codex-models.json'


def fetch_models(url, version):
    # The proxy answers in Codex's own format, for that version, only when client_version is set.
    request = urllib.request.Request(
        f'{url}?client_version={version}',
        headers={'Authorization': f"Bearer {os.environ['CLIPROXYAPI_CLIENT_KEY']}"})
    with urllib.request.urlopen(request, timeout=5) as response:
        return json.load(response)['models']


def save(models):
    CACHE.mkdir(parents=True, exist_ok=True)
    # Several sessions can start at once, and Codex must never read a half-written file.
    with tempfile.NamedTemporaryFile('w', dir=CACHE, delete=False) as file:
        json.dump({'models': models}, file)
    os.replace(file.name, SAVED)


def main():
    url, version = sys.argv[1], sys.argv[2].split()[-1]
    try:
        models = [m for m in fetch_models(url, version) if not m['slug'].startswith('claude-')]
        if models:
            save(models)
    except (OSError, ValueError, KeyError) as error:
        print(f'Codex model list not refreshed: {error}', file=sys.stderr)
    if SAVED.exists():
        print(SAVED)


if __name__ == '__main__':
    main()

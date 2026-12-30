"""Whether codex-proxy lets Codex compact in the background. Off until the owner turns it on.

Codex prepares a compaction ahead of time only when its provider declares remote compaction
v2, which is a flag `bin/codex-proxy` passes when it starts Codex. The proxy has no part in
it, so the choice is a marker file in the console's directory: the wrapper passes the flag
while the file exists.
"""
MARKER = 'codex-background-compaction'


class CompactionError(Exception):
    def __init__(self, status, code):
        self.status = status
        self.code = code
        super().__init__(code)


class CodexCompaction:
    def __init__(self, console_dir):
        self.marker = console_dir / MARKER

    def state(self):
        return {'enabled': self.marker.is_file()}

    def change(self, enabled):
        try:
            self.save(enabled)
        except OSError:
            raise CompactionError(500, 'background_compaction_not_saved') from None
        return self.state()

    def save(self, enabled):
        # Off is the absence of the file, the same as on a new install.
        if not enabled:
            self.marker.unlink(missing_ok=True)
            return
        self.marker.touch(mode=0o600)

# Agent notes

- Installing on a new machine: follow `INSTALL.agent.md`.

- This repo is the source of truth for the console. `$CONSOLE_DIR` (from
  `~/.config/cliproxy-console/config.env`) is only a deploy target: don't edit files there, and
  never read or copy the proxy's `private/`, `auth/` or `home/` directories.
- Test with `make test`. Deploy by committing, then `make deploy`. Deploy restarts only the
  console and rolls back if a protected unit's PID changes.
- Never restart the proxy unit as part of console work; clients depend on it. The Settings
  page's Update button restarts it on purpose: only the owner presses it, never an agent
  while testing. Test the update against an isolated proxy on another port.
- `make test` points PROXY_PORT at port 9. A test that reaches the live proxy with a fake key
  gets localhost banned from the management API for 30 minutes, so fake every proxy call.
- Using reset tickets and changing the priority account are real account actions. Don't
  trigger them while testing.
- UI changes: `make preview` serves the page on fake data. Check the `worst`, `many` and `offline`
  datasets from 320 to 2560 px. Lay out with the `page` and `accounts` container queries, not the
  window's width.
- Machine-specific values (paths, ports, hostnames, logins, unit names) belong in config.env,
  never in tracked files.
- New UI that shows an account email must use `emailHTML(index, fallback, spot)` or `aliasOf`.

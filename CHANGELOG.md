# Changelog

## v0.1.0 — 2026-12-11

Initial release.

- Reports Linux node health as JSON: CPU usage, load average, memory,
  disk usage, uptime and the state of configurable systemd units.
- One-shot mode (`--once`) prints a single sample to stdout; server mode
  serves the same payload over HTTP at `/health`.
- Top-level `status` field is `ok` or `degraded`, so a watchdog or
  dashboard can alert on a single value.
- Server mode binds to 127.0.0.1 by default; another interface can be
  chosen explicitly with `--host`.
- Pure Python 3 standard library — no third-party dependencies.
- Licensed under MIT.

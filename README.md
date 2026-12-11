# node-health-exporter

A small, dependency-free exporter that reports the health of a Linux
node as JSON: CPU, memory, disk, uptime, load average and the state of
the systemd units you care about. Built for small fleets and home labs
where a full monitoring stack is more than the job needs.

- Pure Python 3 standard library — nothing to install.
- One file. Read it in two minutes, run it in one command.
- Prints a sample to stdout, or serves it over HTTP for a dashboard,
  a watchdog or a cron job to pick up.

## Run

```bash
# print one sample and exit
python3 node_health.py --once --name node-1

# serve on http://127.0.0.1:9101/health
python3 node_health.py --name node-1 \
    --services nginx.service postgresql.service \
    --paths / /data
```

Then:

```bash
curl http://127.0.0.1:9101/health
```

In server mode the exporter binds to `127.0.0.1` by default, so the
payload is only reachable from the machine itself. Pass `--host`
explicitly if you need it on another interface.

## Example output

```json
{
  "node": "node-1",
  "timestamp": 1765440000,
  "status": "ok",
  "cpu_percent": 12.4,
  "load_average": [0.42, 0.51, 0.66],
  "memory": {
    "total_bytes": 16777216000,
    "available_bytes": 8388608000,
    "used_percent": 50.0
  },
  "uptime_seconds": 804900,
  "disks": {
    "/": {"total_bytes": 107374182400, "free_bytes": 75161927680,
          "used_percent": 30.0}
  },
  "services": {
    "nginx.service": "active",
    "postgresql.service": "active"
  }
}
```

The top-level `status` is `ok` when every configured unit is active and
`degraded` otherwise, so a watchdog can alert on a single field. If
systemd is unavailable, units report `unknown`.

## Options

| Flag | Default | Meaning |
|---|---|---|
| `--host` | `127.0.0.1` | interface to bind in server mode |
| `--port` | `9101` | port in server mode |
| `--name` | system hostname | node name reported in the payload |
| `--services` | *(none)* | systemd units to include |
| `--paths` | `/` | mount points to include |
| `--once` | off | print one sample to stdout and exit |

## Tests

```bash
python3 -m unittest discover -s tests
```

## Notes

The exporter is read-only: it reads `/proc` and asks systemd for unit
states. It changes nothing on the node. Bind it to a private interface
or localhost — the payload describes your machine, so treat it like any
other internal metric.

---

© 2026 AtmosBoost LLC. See [LICENSE](LICENSE).

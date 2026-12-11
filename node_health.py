#!/usr/bin/env python3
"""Export basic Linux node health as JSON.

Collects CPU, memory, disk, uptime and the state of a configurable list
of systemd units, and serves the result over HTTP or prints it once.
Standard library only; no third-party packages required.

Usage:
    python3 node_health.py                 # serve on 127.0.0.1:9101
    python3 node_health.py --once          # print one sample and exit
    python3 node_health.py --services nginx.service postgresql.service
"""

import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PROC_STAT = "/proc/stat"
PROC_MEMINFO = "/proc/meminfo"
PROC_UPTIME = "/proc/uptime"


def read_cpu_times(path=PROC_STAT):
    """Return (idle, total) jiffies from the aggregate cpu line."""
    with open(path, "r", encoding="ascii") as fh:
        for line in fh:
            if line.startswith("cpu "):
                parts = [int(x) for x in line.split()[1:]]
                idle = parts[3] + (parts[4] if len(parts) > 4 else 0)
                return idle, sum(parts)
    raise ValueError("no aggregate cpu line in %s" % path)


def cpu_percent(prev, cur):
    """Busy percentage between two (idle, total) snapshots."""
    prev_idle, prev_total = prev
    cur_idle, cur_total = cur
    total_diff = cur_total - prev_total
    if total_diff <= 0:
        return 0.0
    idle_diff = cur_idle - prev_idle
    return round(100.0 * (total_diff - idle_diff) / total_diff, 1)


def read_memory(path=PROC_MEMINFO):
    """Parse /proc/meminfo into total/available bytes and used percent."""
    values = {}
    with open(path, "r", encoding="ascii") as fh:
        for line in fh:
            key, _, rest = line.partition(":")
            fields = rest.split()
            if fields:
                values[key.strip()] = int(fields[0]) * 1024  # kB -> bytes
    total = values.get("MemTotal", 0)
    available = values.get("MemAvailable", values.get("MemFree", 0))
    used_pct = 0.0
    if total:
        used_pct = round(100.0 * (total - available) / total, 1)
    return {"total_bytes": total, "available_bytes": available,
            "used_percent": used_pct}


def read_uptime(path=PROC_UPTIME):
    with open(path, "r", encoding="ascii") as fh:
        return float(fh.read().split()[0])


def disk_usage(paths):
    result = {}
    for path in paths:
        try:
            usage = shutil.disk_usage(path)
        except OSError:
            result[path] = {"error": "not accessible"}
            continue
        result[path] = {
            "total_bytes": usage.total,
            "free_bytes": usage.free,
            "used_percent": round(100.0 * usage.used / usage.total, 1)
            if usage.total else 0.0,
        }
    return result


def service_status(unit):
    """State of one systemd unit: active / inactive / failed / unknown."""
    try:
        out = subprocess.run(
            ["systemctl", "is-active", unit],
            capture_output=True, text=True, timeout=5,
        )
        state = out.stdout.strip()
        return state if state else "unknown"
    except (OSError, subprocess.SubprocessError):
        return "unknown"


def collect(node_name, services=(), disk_paths=("/",), status_fn=service_status,
            sample_interval=0.2):
    prev = read_cpu_times()
    time.sleep(sample_interval)
    cur = read_cpu_times()

    units = {unit: status_fn(unit) for unit in services}
    degraded = any(state != "active" for state in units.values())

    return {
        "node": node_name,
        "timestamp": int(time.time()),
        "status": "degraded" if degraded else "ok",
        "cpu_percent": cpu_percent(prev, cur),
        "load_average": [round(x, 2) for x in os.getloadavg()],
        "memory": read_memory(),
        "uptime_seconds": int(read_uptime()),
        "disks": disk_usage(list(disk_paths)),
        "services": units,
    }


def make_handler(node_name, services, disk_paths):
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path not in ("/", "/health"):
                self.send_error(404)
                return
            payload = collect(node_name, services, disk_paths)
            body = json.dumps(payload, indent=2).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass

    return Handler


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Export Linux node health as JSON over HTTP.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=9101)
    parser.add_argument("--name", default=os.uname().nodename,
                        help="node name reported in the payload")
    parser.add_argument("--services", nargs="*", default=[],
                        help="systemd units to report, e.g. nginx.service")
    parser.add_argument("--paths", nargs="*", default=["/"],
                        help="mount points to report disk usage for")
    parser.add_argument("--once", action="store_true",
                        help="print one JSON sample to stdout and exit")
    args = parser.parse_args(argv)

    if args.once:
        print(json.dumps(collect(args.name, args.services, args.paths),
                         indent=2))
        return 0

    server = ThreadingHTTPServer(
        (args.host, args.port),
        make_handler(args.name, args.services, args.paths))
    print("node-health-exporter: serving on http://%s:%d/health"
          % (args.host, args.port), file=sys.stderr)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())

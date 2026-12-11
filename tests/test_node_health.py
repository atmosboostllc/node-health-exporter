import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import node_health


class CpuPercentTests(unittest.TestCase):
    def test_half_busy(self):
        prev = (100, 1000)
        cur = (150, 1100)  # 50 idle of 100 new jiffies -> 50% busy
        self.assertEqual(node_health.cpu_percent(prev, cur), 50.0)

    def test_fully_idle(self):
        self.assertEqual(node_health.cpu_percent((0, 100), (100, 200)), 0.0)

    def test_no_progress(self):
        self.assertEqual(node_health.cpu_percent((10, 100), (10, 100)), 0.0)


class MemoryTests(unittest.TestCase):
    def test_parse_meminfo(self):
        sample = (
            "MemTotal:       16384000 kB\n"
            "MemFree:         2048000 kB\n"
            "MemAvailable:    8192000 kB\n"
            "Buffers:          512000 kB\n"
        )
        with tempfile.NamedTemporaryFile(
                "w", suffix=".txt", delete=False) as fh:
            fh.write(sample)
            path = fh.name
        try:
            mem = node_health.read_memory(path)
        finally:
            os.unlink(path)
        self.assertEqual(mem["total_bytes"], 16384000 * 1024)
        self.assertEqual(mem["available_bytes"], 8192000 * 1024)
        self.assertEqual(mem["used_percent"], 50.0)


class CollectTests(unittest.TestCase):
    def test_collect_shape_and_status_ok(self):
        payload = node_health.collect(
            "node-1",
            services=["alpha.service", "beta.service"],
            disk_paths=["/"],
            status_fn=lambda unit: "active",
            sample_interval=0,
        )
        self.assertEqual(payload["node"], "node-1")
        self.assertEqual(payload["status"], "ok")
        self.assertEqual(payload["services"],
                         {"alpha.service": "active",
                          "beta.service": "active"})
        self.assertIn("/", payload["disks"])
        json.dumps(payload)  # must be JSON-serializable

    def test_collect_degraded_when_a_unit_is_down(self):
        states = {"alpha.service": "active", "beta.service": "failed"}
        payload = node_health.collect(
            "node-1",
            services=list(states),
            disk_paths=["/"],
            status_fn=states.get,
            sample_interval=0,
        )
        self.assertEqual(payload["status"], "degraded")

    def test_disk_usage_missing_path(self):
        result = node_health.disk_usage(["/definitely/not/here"])
        self.assertIn("error", result["/definitely/not/here"])


if __name__ == "__main__":
    unittest.main()

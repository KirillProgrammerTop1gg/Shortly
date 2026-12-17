"""Sample NVIDIA GPU utilization and estimate energy during a timed operation."""

from __future__ import annotations

import csv
import io
import shutil
import subprocess
import threading
import time
from typing import Any


class NvidiaGpuMonitor:
    def __init__(self, interval_seconds: float = 0.5) -> None:
        self.interval_seconds = interval_seconds
        self.available = shutil.which("nvidia-smi") is not None
        self.samples: list[dict[str, float]] = []
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    def _sample(self) -> list[dict[str, float]]:
        if not self.available:
            return []
        command = [
            "nvidia-smi",
            "--query-gpu=utilization.gpu,memory.used,power.draw",
            "--format=csv,noheader,nounits",
        ]
        try:
            result = subprocess.run(
                command, check=True, capture_output=True, text=True, timeout=2
            )
        except (subprocess.SubprocessError, OSError):
            self.available = False
            return []
        rows = []
        for row in csv.reader(io.StringIO(result.stdout), skipinitialspace=True):
            if len(row) != 3:
                continue
            try:
                utilization, memory_mib, power_watts = (
                    float(value.strip()) for value in row
                )
            except ValueError:
                continue
            rows.append(
                {
                    "utilization_pct": utilization,
                    "memory_mib": memory_mib,
                    "power_watts": power_watts,
                }
            )
        return rows

    def _record_sample(self) -> None:
        sampled_at = time.perf_counter()
        devices = self._sample()
        if not devices:
            return
        power = sum(device["power_watts"] for device in devices)
        self.samples.append(
            {
                "time": sampled_at,
                "utilization_pct": sum(
                    device["utilization_pct"] for device in devices
                ) / len(devices),
                "memory_mib": sum(device["memory_mib"] for device in devices),
                "power_watts": power,
            }
        )
        if self._previous_time is not None and self._previous_power is not None:
            self._energy_joules += (
                (self._previous_power + power) / 2
                * (sampled_at - self._previous_time)
            )
        self._previous_time = sampled_at
        self._previous_power = power

    def _run(self) -> None:
        while not self._stop.wait(self.interval_seconds):
            self._record_sample()

    def __enter__(self) -> NvidiaGpuMonitor:
        self._energy_joules = 0.0
        self._previous_time = None
        self._previous_power = None
        if self.available:
            self._record_sample()
            self._thread = threading.Thread(target=self._run, daemon=True)
            self._thread.start()
        return self

    def __exit__(self, *_: object) -> None:
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=3)
            self._record_sample()

    def metrics(self) -> dict[str, Any]:
        if not self.samples:
            return {
                "gpu_monitor": "nvidia-smi",
                "gpu_metrics_available": False,
                "gpu_samples": 0,
                "gpu_energy_joules_est": None,
                "gpu_memory_peak_mib": None,
                "gpu_utilization_avg_pct": None,
            }
        return {
            "gpu_monitor": "nvidia-smi",
            "gpu_metrics_available": True,
            "gpu_samples": len(self.samples),
            "gpu_energy_joules_est": self._energy_joules,
            "gpu_memory_peak_mib": max(sample["memory_mib"] for sample in self.samples),
            "gpu_utilization_avg_pct": sum(
                sample["utilization_pct"] for sample in self.samples
            ) / len(self.samples),
        }

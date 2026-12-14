"""Plugin-architected package validation runner with install-fidelity suite (KTD2, KTD10)."""
from __future__ import annotations

import subprocess
import sys
import time
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Iterable

from .models import PackageSpec, SuiteResult, ValidationRecord


class Suite(ABC):
    name: str

    @abstractmethod
    def run(self, spec: PackageSpec, python_exe: str, python_version: str) -> SuiteResult:
        ...


class SuiteRegistry:
    def __init__(self) -> None:
        self._suites: dict[str, Suite] = {}

    def register(self, suite: Suite) -> None:
        self._suites[suite.name] = suite

    def get(self, name: str) -> Suite:
        return self._suites[name]

    def list_names(self) -> list[str]:
        return sorted(self._suites)


class InstallFidelitySuite(Suite):
    """Checks package importability or CLI smoke health (KTD10)."""

    name = "install-fidelity"

    def run(self, spec: PackageSpec, python_exe: str, python_version: str) -> SuiteResult:
        t0 = time.perf_counter()
        if spec.install_check == "cli_smoke":
            cmd = [python_exe, *spec.cli_command]
        else:
            cmd = [python_exe, "-c", f"import {spec.import_name}; print('IMPORT_OK')"]
        env_cwd = Path(spec.source_path) if spec.source_path else None
        proc = subprocess.run(
            cmd,
            cwd=str(env_cwd) if env_cwd and env_cwd.is_dir() else None,
            capture_output=True,
            text=True,
            timeout=60,
        )
        dur = round(time.perf_counter() - t0, 4)
        ok = proc.returncode == 0
        return SuiteResult(
            package=spec.name,
            suite=self.name,
            python_version=python_version,
            passed=ok,
            duration_s=dur,
            metrics={"returncode": proc.returncode, "check_mode": spec.install_check},
            error=None if ok else (proc.stderr.strip() or proc.stdout.strip())[:240],
        )


def run_validation(
    specs: Iterable[PackageSpec],
    suites: Iterable[Suite],
    *,
    python_exe: str = sys.executable,
    python_version: str | None = None,
) -> ValidationRecord:
    py_ver = python_version or f"{sys.version_info.major}.{sys.version_info.minor}"
    results: list[SuiteResult] = []
    suite_list = list(suites)
    for spec in specs:
        for suite in suite_list:
            results.append(suite.run(spec, python_exe, py_ver))
    return ValidationRecord.from_results(results)

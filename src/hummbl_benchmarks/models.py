"""Canonical dataclasses and SHA-256 digested records for package validation."""
from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Any, Literal


@dataclass(frozen=True)
class PackageSpec:
    name: str
    import_name: str
    source: Literal["source", "pypi"] = "source"
    source_path: str | None = None
    install_check: Literal["import", "cli_smoke"] = "import"
    cli_command: tuple[str, ...] = ()
    python_versions: tuple[str, ...] = ("3.11", "3.12", "3.13")


@dataclass(frozen=True)
class SuiteResult:
    package: str
    suite: str
    python_version: str
    passed: bool
    duration_s: float
    metrics: dict[str, Any] = field(default_factory=dict)
    error: str | None = None


@dataclass(frozen=True)
class ValidationRecord:
    record_type: str
    observed_utc: str
    results: tuple[SuiteResult, ...]
    content_sha256: str

    @classmethod
    def from_results(cls, results: list[SuiteResult]) -> "ValidationRecord":
        ordered = tuple(sorted(results, key=lambda r: (r.package, r.suite, r.python_version)))
        payload = {
            "record_type": "hummbl:PackageValidationResult",
            "results": [asdict(r) for r in ordered],
        }
        canonical = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
        digest = hashlib.sha256(canonical).hexdigest()
        return cls(
            record_type="hummbl:PackageValidationResult",
            observed_utc=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            results=ordered,
            content_sha256=digest,
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "record_type": self.record_type,
            "observed_utc": self.observed_utc,
            "results": [asdict(r) for r in self.results],
            "content_sha256": self.content_sha256,
        }

"""Tests for plugin-architected package validation suite (FW-AI-BENCH-WHEEL-01)."""
from __future__ import annotations

from hummbl_benchmarks import PackageSpec, SuiteRegistry, run_validation
from hummbl_benchmarks.runner import InstallFidelitySuite


def test_install_fidelity_suite_supports_import_and_cli_smoke_and_hashes_record() -> None:
    reg = SuiteRegistry()
    suite = InstallFidelitySuite()
    reg.register(suite)
    assert reg.list_names() == ["install-fidelity"]

    specs = [
        PackageSpec(name="stdlib-json", import_name="json", install_check="import"),
        PackageSpec(
            name="cli-smoke-demo",
            import_name="",
            install_check="cli_smoke",
            cli_command=("-c", "print('CLI_OK')"),
        ),
        PackageSpec(name="missing-pkg", import_name="definitely_missing_pkg_xyz", install_check="import"),
    ]
    rec = run_validation(specs, [suite])
    by_pkg = {r.package: r for r in rec.results}
    assert by_pkg["stdlib-json"].passed is True
    assert by_pkg["cli-smoke-demo"].passed is True
    assert by_pkg["missing-pkg"].passed is False
    assert len(rec.content_sha256) == 64

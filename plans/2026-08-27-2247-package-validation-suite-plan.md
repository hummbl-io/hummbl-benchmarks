---
artifact_contract: ce-unified-plan/v1
artifact_readiness: implementation-ready
execution: code
product_contract_source: ce-brainstorm
review_lens: [ponytail, goldplate-bespoke]
operator_direction: goldplate-bespoke
title: Package Validation Suite - Plan
date: 2026-08-27T22:47Z
target_repo: hummbl-io/hummbl-benchmarks
---

# Package Validation Suite - Plan

## Goal Capsule

**Objective:** Build a unified package-validation suite in `hummbl-benchmarks` that tests whether the installable HUMMBL Python packages (the 9 packages in `hummbl-io/oss`) actually install, work, perform, and survive bad input — the thing customers `pip install`. The suite is plugin-architected, emits structured evidence records via `hummbl-eval-github` contracts, and publishes results to a dashboard with trend history.

**Product authority:** Reuben Bowlby (operator).

**Review lineage:** Reviewed under ponytail (lazy senior dev) and goldplate-bespoke (enterprise architect). Operator leaned goldplate-bespoke. Ponytail convergences preserved: wheel-install first, per-package suite categories (not universal 6×9), baseline policy specified.

**Product Contract preservation:** Product Contract unchanged. Brainstorm's Goal Capsule, Problem, Solution, Key Decisions, Acceptance Examples, Out of Scope, and Resolved Decisions carried forward verbatim. Planning adds KTDs, Implementation Units, Verification Contract, and Definition of Done.

---

## Problem Frame

Customers install HUMMBL packages from PyPI: `pip install hummbl-governance`, `pip install base120`, `pip install hummbl-bif`, etc. The existing CI in the `oss` monorepo runs `pip install -e ".[test]"` (editable source install) + `pytest` per package in isolation. This catches source-tree bugs but misses:

1. **Broken wheels** — a packaging error (missing file in MANIFEST, broken pyproject, import-time crash from a missing module) that only manifests when installing the built wheel, not the source tree. CI never builds or installs the wheel.
2. **Cross-package integration** — each package tested in isolation. No suite exercises governance + kernel + bus + tuples composed together as a customer would use them.
3. **Performance regression** — `BaseBenchmark` exists in `hummbl-governance` (415 lines, bootstrap CI, KS test, PSI drift) but only governance uses it. `test_kernel_performance.py` has 4 perf tests and a docstring claiming 8 categories but only Performance is implemented. No baseline comparison across releases.
4. **Robustness/adversarial** — the 6 unimplemented categories in `test_kernel_performance.py` (adversarial, edge cases, race conditions, recovery, invariant enforcement, fuzzing). No package-level robustness suite exists.
5. **No structured result contract** — CI pass/fail is binary. There is no canonical, digest-stable record of what was tested, what passed, with what metrics, against what baseline. Without this, dashboards and trend analysis are impossible and failures cannot be adjudicated by the EAL.

**Recon-confirmed gap:** oss `.github/workflows/ci.yml` has no wheel-build or wheel-install step — only `pip install -e ".[test]"` per package. The gap is real.

## Scope Boundaries

### In Scope

- Reviving `hummbl-benchmarks` as the package-validation layer
- A plugin-architected runner with `PackageSpec` config, parallel execution, and a `hummbl-eval-github` Record-based result schema
- Four suite categories: install-fidelity, functional correctness, performance regression, robustness/adversarial
- Cross-package composition scenario matrix (INT-01 through INT-05)
- Per-Python-version (3.11, 3.12, 3.13) git-tracked baselines
- EAL receipt emission on failure
- Results dashboard with trend history
- CI workflow in `hummbl-benchmarks` running the suite against oss packages
- A prerequisite oss PR: export `BaseBenchmark` publicly from `hummbl-governance`

### Out of Scope

- Agent behavior evaluation (covered by `governance-bench`) — but shared infrastructure reuse is in scope
- LLM output rule-adherence (covered by `agent-eval-harness`)
- Execution receipt adjudication logic (covered by `hummbl-assurance`) — the suite *emits* EAL-ingestible receipts but does not implement adjudication
- Evidence contract modeling (covered by `hummbl-eval-github`) — the suite *consumes* Records as a dependency but does not modify the contract kernel
- Governance artifact validation (covered by `hummbl-quality`)
- Reasoning substrate evaluation (covered by `hummbl-reasoning-bench`)
- Framework-claim benchmarks (the old `hummbl-benchmarks` README scope — superseded)
- Modifying the oss packages themselves (this suite *tests* them; fixes belong in oss) — exception: the `BaseBenchmark` public-export prerequisite PR

### Deferred to Follow-Up Work

- Shared-infrastructure reuse with `governance-bench` (Docker environments, leaderboard rendering) — noted as a future opportunity, not built in this plan
- Supply-chain provenance suite (the hypothetical 5th suite category that the plugin architecture enables) — registers via the plugin model when ready

---

## Key Technical Decisions

### KTD1. Home: `hummbl-benchmarks` (revive)

Revive `hummbl-benchmarks` as the package-validation layer. It was scoped for benchmarking, is a placeholder with no code (`src/` is `.gitkeep`), and tests oss packages from outside the monorepo — customer-faithful perspective. The existing README scope (framework-claim benchmarks) is superseded; README must be rewritten. *(session-settled: user-directed — chosen over oss CI job: customer-faithful perspective and dedicated home for a multi-suite framework)*

### KTD2. Plugin architecture from day one

`Suite` interface with `register()`/`run(package_spec, venv, python_version) -> SuiteResult`/`report()`. The 5th suite category registers without refactoring the runner. Costs ~30 lines now, saves a refactor later. *(session-settled: user-directed — chosen over hardcoded 4 suites: goldplate-bespoke direction)*

### KTD3. `hummbl-eval-github` Records as the result schema, Phase 1

Every suite run produces an immutable, canonical-JSON, SHA-256-digested `hummbl-eval` `Record` (record_type `hummbl:PackageValidationResult`). The suite consumes `hummbl-eval` as a dependency — it does not add runners or persistence *to* that repo. **Assumption:** this consumption model is Phase 1-compliant per `hummbl-eval-github` AGENTS.md (which restricts Phase 1 to the contract kernel with no runners/persistence). The suite imports `Record`/`Relation`/`canonicalize_json`/`digest_bytes` from the published API surface — it does not modify the kernel. **Flag for implementation:** confirm Phase 1 compliance before merging the result-schema unit. If non-compliant, fall back to a self-contained result schema (a `hummbl_benchmarks.results` module with its own frozen dataclass + canonical JSON) and record the fallback as a KTD revision. *(session-settled: user-directed — chosen over self-contained schema: reuse existing deterministic contract, avoid retrofit cost)*

### KTD4. EAL receipt emission on failure

Package-validation failures emit EAL-ingestible receipts (using `hummbl-assurance` `aaa_eal` schemas) so they can be adjudicated as governance events. The suite runs independently of the EAL; it only emits evidence in a consumable format. *(session-settled: user-directed — chosen over no EAL integration: goldplate-bespoke direction, reuse existing adjudication infrastructure)*

### KTD5. `PackageSpec` config dataclass

Per-package build configuration (`name`, `source` (pypi|source), `source_path`, `build_extras`, `install_extras`, `build_backend`, `python_versions`) without hardcoded conditionals in the runner. Handles `governed-compression`'s numpy exception and pre-release source builds cleanly. *(session-settled: user-directed — chosen over hardcoded list: goldplate-bespoke direction)*

### KTD6. Parallel execution

`concurrent.futures.ProcessPoolExecutor` with configurable worker count. 9 packages × 4 suites × 3 Python versions = 108 runs; sequential is 30+ min CI, parallel is minutes. Parallel-aware from day one. *(session-settled: user-directed — chosen over sequential: goldplate-bespoke direction)*

### KTD7. Per-Python-version git-tracked baselines

`baselines/<package>/<suite>/<python-version>.json`. Perf on 3.11 vs 3.13 differs; a single baseline per package produces false drift signals. Git-tracked for local comparison and PR review; baseline updates are explicit commits. *(session-settled: user-directed — chosen over CI artifacts: enables local comparison and review)*

### KTD8. `BaseBenchmark` access: export publicly first (prerequisite oss PR)

`BaseBenchmark` exists in `hummbl-governance` at `hummbl_governance/benchmark.py` (415 lines: `BaseBenchmark`, `BenchmarkConfig`, `BenchmarkResult`, `MetricResult`, `compare_benchmarks`) but is NOT exported from `hummbl_governance/__init__.py` — it is internal API. The perf suite (U4) depends on the public API. **Prerequisite:** a separate oss PR adds `BaseBenchmark`, `BenchmarkConfig`, `BenchmarkResult`, `MetricResult`, `compare_benchmarks` to `hummbl_governance/__init__.py` exports. The perf suite then imports from the stable public surface. *(session-settled: user-approved — chosen over internal-path import and vendoring: cleanest, avoids coupling to internals and 415-line duplication; oss change is trivial)*

### KTD9. `hummbl-eval` built from source (not PyPI)

`hummbl-eval` is `0.1.0.dev0` — not published to PyPI. The result-schema dependency is built from the `hummbl-eval-github` repo source, same as `hummbl-kernel` and `hummbl`. `PackageSpec.source = source` handles this. *(planning decision — recon-confirmed)*

### KTD10. `hummbl-bif` install check is CLI smoke, not module import

`hummbl-bif` is a methodology/CLI package — it has no `hummbl_bif/` importable module. Its contents are `bif_cli.py` and `mcp_server.py` (top-level scripts) plus docs/examples. Install-fidelity for `hummbl-bif` means "wheel installs and `bif_cli.py --help` exits 0," not "import hummbl_bif." The install-fidelity suite supports a per-`PackageSpec` install-check type: `import` (default) or `cli_smoke` (for `hummbl-bif`). *(planning decision — recon-confirmed)*

### KTD11. Dashboard technology deferred to implementation

The brainstorm deferred dashboard technology (Gradio Space, static GitHub Pages, other) to planning. Deferring to implementation: the result schema (KTD3) is specified, so the dashboard is a rendering concern. The implementation unit (U7) carries the dashboard with the technology decision left to the implementer, constrained by: stdlib-only runtime (HUMMBL convention), trend history from `results/history.jsonl`, and rendering latest pass/fail + perf trends + drift alerts. *(planning decision — deferred per operator)*

---

## High-Level Technical Design

```mermaid
flowchart TB
    subgraph Runner["hummbl-benchmarks Runner"]
        CLI[CLI entry point<br/>hummbl-benchmarks run]
        Registry[Suite Registry<br/>plugin discovery]
        Executor[Parallel Executor<br/>ProcessPoolExecutor]
        ResultSchema[Result Schema<br/>hummbl-eval Records]
        EALEmit[EAL Emitter<br/>on failure]
    end

    subgraph Suites["Suite Plugins (Suite interface)"]
        S1[Install-Fidelity]
        S2[Functional Correctness]
        S3[Performance Regression]
        S4[Robustness/Adversarial]
    end

    subgraph Packages["PackageSpec configs"]
        P1[hummbl-governance<br/>source: pypi]
        P2[base120<br/>source: pypi]
        P3[hummbl-kernel<br/>source: oss]
        P4[hummbl<br/>source: oss]
        P5[hummbl-bif<br/>source: pypi<br/>check: cli_smoke]
        P6[hummbl-tuples<br/>source: pypi]
        P7[hummbl-bus<br/>source: pypi]
        P8[hummbl-cognition<br/>source: pypi]
        P9[governed-compression<br/>source: pypi<br/>extras: numpy]
    end

    subgraph Deps["Dependencies (built from source)"]
        D1[hummbl-eval<br/>from hummbl-eval-github<br/>0.1.0.dev0]
        D2[hummbl-governance<br/>BaseBenchmark public export<br/>prerequisite oss PR]
    end

    subgraph Output["Output"]
        R[Result Records<br/>hummbl-eval Records]
        B[Baselines<br/>baselines/pkg/suite/pyver.json]
        Dash[Dashboard<br/>trend history]
        CI[CI Workflow<br/>runs on push/PR]
    end

    CLI --> Registry
    Registry --> Executor
    Executor --> Suites
    Suites --> Packages
    Suites --> ResultSchema
    ResultSchema --> R
    ResultSchema --> EALEmit
    Suites --> B
    R --> Dash
    CI --> CLI
    ResultSchema -.depends on.-> D1
    S3 -.depends on.-> D2
```

**Execution flow:** CLI discovers `PackageSpec` configs and `Suite` plugins → for each (package, suite, python_version) triple, the executor builds the wheel (or fetches from PyPI), creates an isolated venv, installs, runs the suite → suite returns a `SuiteResult` → runner wraps it as a `hummbl-eval` `Record` → on failure, emits an EAL-ingestible receipt → results aggregate into `results/history.jsonl` and render on the dashboard. Perf suite compares against `baselines/<package>/<suite>/<python-version>.json` with bootstrap CI + PSI drift.

---

## Implementation Units

### U1. Repo revival, README rewrite, CI fix, project scaffold

**Goal:** Revive `hummbl-benchmarks` with correct scope, fix the broken CI branch trigger, and scaffold the Python package structure.

**Requirements:** KTD1.

**Dependencies:** none.

**Files:**
- `README.md` (rewrite — supersede framework-claim scope with package-validation scope)
- `CLAUDE.md` (update project description to match)
- `AGENTS.md` (create — add contributor guidance per audit finding P3)
- `pyproject.toml` (create — package name `hummbl-benchmarks`, Python 3.11+, stdlib-only runtime, `[test]` extras)
- `src/hummbl_benchmarks/__init__.py` (create)
- `src/hummbl_benchmarks/cli.py` (create — argparse stub, `hummbl-benchmarks` entry point)
- `.github/workflows/ci.yml` (create or migrate from `.gitea/workflows/ci.yml` — fix `master`→`main` trigger per audit P3)
- `.gitea/workflows/ci.yml` (remove if migrating to GitHub Actions)

**Approach:**
1. Rewrite `README.md` to describe the package-validation scope (4 suite categories, runner, result schema, dashboard). Remove the old framework-claim structure.
2. Create `pyproject.toml` with `hummbl-benchmarks` package, `requires-python = ">=3.11"`, `dependencies = []` (stdlib-only runtime), `[test]` extras (`pytest`, `pytest-cov`), `hummbl-benchmarks` CLI entry point.
3. Scaffold `src/hummbl_benchmarks/` with `__init__.py` and a `cli.py` argparse stub that prints "not implemented" for `run` subcommand.
4. Create `.github/workflows/ci.yml` triggering on `main` (not `master`), running `pip install -e ".[test]"` + `pytest` on Python 3.11, 3.12, 3.13.
5. Create `AGENTS.md` with contributor guidance (Python 3.11+, stdlib-only, Conventional Commits).

**Patterns to follow:** `oss` monorepo `pyproject.toml` conventions (setuptools, src-layout, `[test]` extras). `hummbl-quality` AGENTS.md structure.

**Test scenarios:**
- Happy path: `pip install -e ".[test]"` succeeds, `hummbl-benchmarks run --help` exits 0
- Edge case: `hummbl-benchmarks run` with no subcommand prints usage and exits non-zero
- Error path: `pyproject.toml` has `dependencies = []` (stdlib-only) — verify no runtime deps leak

**Verification:** `pip install -e ".[test]"` succeeds; `hummbl-benchmarks --help` works; CI workflow triggers on `main`.

---

### U2. `PackageSpec` config and package discovery

**Goal:** Define the `PackageSpec` dataclass and the package registry that the runner uses to discover and configure the 9 oss packages.

**Requirements:** KTD5, KTD9, KTD10.

**Dependencies:** U1.

**Files:**
- `src/hummbl_benchmarks/package_spec.py` (create — `PackageSpec` frozen dataclass)
- `src/hummbl_benchmarks/registry.py` (create — package discovery + default specs for 9 packages)
- `tests/test_package_spec.py` (create)
- `tests/test_registry.py` (create)

**Approach:**
1. `PackageSpec` frozen dataclass: `name: str`, `source: Literal["pypi", "source"]`, `source_path: str | None` (repo-relative or absolute path for source-built), `build_extras: tuple[str, ...]` (e.g., `("numpy>=1.26",)` for governed-compression), `install_extras: tuple[str, ...]`, `build_backend: Literal["setuptools"] = "setuptools"`, `python_versions: tuple[str, ...] = ("3.11", "3.12", "3.13")`, `install_check: Literal["import", "cli_smoke"] = "import"`, `cli_entry: str | None` (for `cli_smoke`, e.g., `"bif_cli.py"`).
2. `registry.py` provides `default_package_specs()` returning the 9 `PackageSpec` instances (governance, base120, kernel, hummbl, bif, tuples, bus, cognition, governed-compression) and `discover_packages(config_path)` for custom configs.
3. Pre-release packages (`hummbl-kernel`, `hummbl`) have `source = "source"`, `source_path` pointing to oss `packages/python/<name>/`. `hummbl-bif` has `install_check = "cli_smoke"`, `cli_entry = "bif_cli.py"`. `governed-compression` has `build_extras = ("numpy>=1.26",)`.

**Patterns to follow:** `hummbl-governance` frozen dataclass pattern (`@dataclass(frozen=True, slots=True)`).

**Test scenarios:**
- Happy path: `default_package_specs()` returns 9 specs with correct names and source types
- Edge case: `hummbl-bif` spec has `install_check = "cli_smoke"`, all others `import`
- Edge case: `governed-compression` spec has `build_extras` containing numpy, all others empty
- Edge case: `hummbl-kernel` and `hummbl` have `source = "source"`, all published packages `source = "pypi"`
- Error path: `PackageSpec` with `source = "source"` but no `source_path` raises `ValueError` on validation
- Error path: `PackageSpec` with `install_check = "cli_smoke"` but no `cli_entry` raises `ValueError`

**Verification:** `default_package_specs()` returns 9 valid specs; validation rejects malformed specs.

---

### U3. `Suite` plugin interface, runner core, and parallel executor

**Goal:** Build the `Suite` abstract interface, the runner that discovers suites and packages, and the parallel executor that runs (package, suite, python_version) triples in isolated venvs.

**Requirements:** KTD2, KTD6.

**Dependencies:** U1, U2.

**Files:**
- `src/hummbl_benchmarks/suite.py` (create — `Suite` ABC, `SuiteResult` dataclass)
- `src/hummbl_benchmarks/runner.py` (create — orchestrates discovery, venv creation, wheel build/install, suite execution)
- `src/hummbl_benchmarks/executor.py` (create — `ProcessPoolExecutor` wrapper with configurable workers)
- `src/hummbl_benchmarks/venv.py` (create — isolated venv creation and wheel install helpers, stdlib `venv` module)
- `src/hummbl_benchmarks/cli.py` (modify — wire `run` subcommand to runner)
- `tests/test_suite.py` (create)
- `tests/test_runner.py` (create)
- `tests/test_executor.py` (create)

**Approach:**
1. `Suite` ABC: `register(registry) -> None` (self-registers), `run(spec: PackageSpec, venv_path: Path, python_version: str) -> SuiteResult` (abstract), `report() -> str` (optional override). `SuiteResult` frozen dataclass: `suite_id: str`, `package: str`, `python_version: str`, `status: Literal["pass", "fail", "error"]`, `metrics: dict`, `duration_seconds: float`, `details: dict` (failure info).
2. `runner.py`: discovers `PackageSpec`s via `registry`, discovers `Suite`s via entry-point-style registry (or explicit registration), builds the (package, suite, python_version) triple list, dispatches to executor, collects `SuiteResult`s.
3. `executor.py`: `ProcessPoolExecutor` with `--workers N` (default `os.cpu_count()`). Each worker: builds wheel (or `pip install` from PyPI for published packages), creates isolated `venv`, installs wheel into venv, runs the suite, returns `SuiteResult`. Worker isolation: each (package, python_version) gets a fresh venv in a temp dir.
4. `venv.py`: stdlib `venv.create()` wrapper, `pip install` subprocess helper, wheel-build helper (`python -m build --wheel` or `pip wheel .`). Handles both PyPI install and source-build paths via `PackageSpec.source`.
5. CLI `run` subcommand: `--package` (filter, default all), `--suite` (filter, default all), `--python` (filter, default all configured), `--workers` (parallelism), `--baselines-dir` (default `baselines/`), `--results-dir` (default `results/`).

**Patterns to follow:** `hummbl-governance` `BaseBenchmark` lifecycle pattern (init → setup → running → teardown). `concurrent.futures.ProcessPoolExecutor` stdlib pattern.

**Test scenarios:**
- Happy path: runner with a no-op stub `Suite` and a stub `PackageSpec` produces a `SuiteResult` with `status: pass`
- Happy path: runner discovers 9 packages and N suites, builds the correct triple list (9 × N × 3 versions)
- Edge case: `--package hummbl-governance` filter runs only that package across all suites/versions
- Edge case: `--suite install` filter runs only the install-fidelity suite
- Edge case: `--workers 1` runs sequentially (no parallelism)
- Error path: wheel build fails → `SuiteResult` with `status: error`, runner continues other packages
- Error path: venv creation fails → `SuiteResult` with `status: error`, runner continues
- Integration: runner exits non-zero if any `SuiteResult` has `status: fail` or `error`

**Verification:** Runner executes a stub suite against a stub package and returns a `SuiteResult`; parallel execution completes faster than sequential for N>1 workers; runner exits non-zero on any failure.

---

### U4. Result schema (`hummbl-eval` Records) and EAL emission

**Goal:** Wrap each `SuiteResult` as a `hummbl-eval` `Record` with canonical JSON + SHA-256 digest, and emit EAL-ingestible receipts on failure.

**Requirements:** KTD3, KTD4.

**Dependencies:** U1, U3. **External dependency:** `hummbl-eval` built from `hummbl-eval-github` source (KTD9).

**Files:**
- `src/hummbl_benchmarks/results.py` (create — `SuiteResult` → `hummbl-eval` `Record` conversion, `Record`-to-JSONL history append)
- `src/hummbl_benchmarks/eal_emit.py` (create — failure receipt emission using `aaa_eal` schemas)
- `pyproject.toml` (modify — add `hummbl-eval` to dependencies, built from source; add `aaa-eal` or schema reference for EAL emission)
- `tests/test_results.py` (create)
- `tests/test_eal_emit.py` (create)

**Approach:**
1. `results.py`: `to_record(suite_result: SuiteResult) -> Record` builds a `hummbl-eval` `Record` with `record_type = "hummbl:PackageValidationResult"`, deterministic `record_id` (digest of package+suite+python_version+timestamp), fields for package/suite/python_version/status/metrics/duration/timestamp. For perf suites, includes `baseline_digest` and `drift`. Failed runs produce a `Relation` (`hummbl:contains`) linking to a failure-detail `Record` (assertion, expected/actual, traceback). `append_history(record, results_dir)` appends canonical JSON to `results/history.jsonl`.
2. `eal_emit.py`: `emit_failure_receipt(suite_result, record, output_dir)` produces an EAL-ingestible receipt using `hummbl-assurance` `aaa_eal` schemas (`conformance/receipt.schema.json`, `conformance/validation_report.schema.json`). The receipt is written to `results/receipts/<record_id>.json`. The suite does not invoke the EAL — it only emits evidence the EAL can consume.
3. `pyproject.toml`: add `hummbl-eval` dependency. Since `hummbl-eval` is `0.1.0.dev0` and not on PyPI, document the source install in `README.md` and `AGENTS.md` (install from `hummbl-eval-github` repo or a local wheel). For EAL schemas, reference `hummbl-assurance` schema files (copy the schemas into `hummbl-benchmarks/schemas/` to avoid a runtime dependency on `aaa_eal`, which has a `jsonschema` dependency — keep `hummbl-benchmarks` stdlib-only by vendoring the schemas, not the `aaa_eal` code).

**Patterns to follow:** `hummbl-eval-github` `records.py` `Record`/`Relation` construction. `hummbl-assurance` `conformance/verify_conformance.py` receipt emission pattern.

**Test scenarios:**
- Happy path: a passing `SuiteResult` converts to a `Record` with `record_type = "hummbl:PackageValidationResult"`, `status: pass`, and a valid SHA-256 digest
- Happy path: `append_history` writes canonical JSON to `results/history.jsonl`, digest is stable across runs with identical inputs (determinism)
- Edge case: a perf `SuiteResult` with `baseline_digest` and `drift` fields produces a `Record` containing those fields
- Error path: a failing `SuiteResult` produces a `Record` plus a `hummbl:contains` `Relation` to a failure-detail `Record` with the traceback
- Error path: `emit_failure_receipt` writes a JSON receipt to `results/receipts/<record_id>.json` that validates against the vendored EAL receipt schema
- Integration: two runs with identical inputs produce identical `Record` digests (determinism contract)

**Verification:** `Record` digests are deterministic for identical inputs; failure receipts validate against the EAL schema; history JSONL is append-only and canonical.

**Execution note:** Confirm `hummbl-eval-github` Phase 1 compliance (KTD3 assumption) before merging. If the consumption model is non-compliant, fall back to a self-contained result schema in `results.py` (frozen dataclass + canonical JSON) and revise KTD3.

---

### U5. Install-fidelity suite (ships first)

**Goal:** Build the first suite plugin: build wheel, install into clean isolated venv, import every public module (or CLI smoke for `hummbl-bif`). This is the ponytail convergence — prove the gap before building the rest.

**Requirements:** KTD10.

**Dependencies:** U2, U3, U4.

**Files:**
- `src/hummbl_benchmarks/suites/install_fidelity.py` (create — `InstallFidelitySuite(Suite)`)
- `src/hummbl_benchmarks/suites/__init__.py` (create — suite registry)
- `tests/test_install_fidelity.py` (create)

**Approach:**
1. `InstallFidelitySuite`: `register()` self-registers as `"install"`. `run(spec, venv_path, python_version)`:
   - For `install_check = "import"`: iterate the package's public modules (from `PackageSpec` or discovered via `pkgutil.walk_packages`), `importlib.import_module()` each, collect import errors. Pass = all modules import. Fail = any import raises.
   - For `install_check = "cli_smoke"` (hummbl-bif): run `<cli_entry> --help` in the venv, check exit code 0. Pass = exit 0.
   - The wheel is already installed in `venv_path` by the runner (U3) — the suite runs against the installed artifact, not the source tree.
2. `SuiteResult` includes `metrics`: `modules_imported` (count), `import_errors` (list of module + error). For `cli_smoke`: `cli_exit_code`, `cli_stderr` (truncated).
3. Self-registers in `suites/__init__.py` so the runner discovers it.

**Patterns to follow:** `hummbl-governance` `tests/kernel/test_kernel_performance.py` `_make_kernel` helper pattern. `importlib.import_module` stdlib pattern.

**Test scenarios:**
- Happy path: `InstallFidelitySuite` against `hummbl-governance` (installed wheel) imports all public modules (`hummbl_governance`, `hummbl_governance.kernel`, `hummbl_governance.kill_switch`, etc.) → `status: pass`
- Happy path: `InstallFidelitySuite` against `hummbl-bif` runs `bif_cli.py --help` → exit 0 → `status: pass`
- Edge case: a package with zero public modules (empty `__all__`) → `status: pass` with `modules_imported: 0`
- Error path: a broken wheel (missing module) → `status: fail` with `import_errors` naming the broken module and the `ImportError`
- Error path: `bif_cli.py --help` exits non-zero → `status: fail` with `cli_exit_code` and `cli_stderr`
- Integration: the `SuiteResult` flows through U4 `to_record` and produces a valid `hummbl:PackageValidationResult` `Record`

**Verification:** Suite catches a deliberately broken wheel (missing module) as a failure; all 9 packages pass install-fidelity on a clean venv.

**Execution note:** This is the first suite — ship it and run it against all 9 packages before building U6/U7. If it catches a real broken wheel, the gap is proven. If it passes clean for all 9, the gap is latent (still worth building the rest per operator direction).

---

### U6. Functional correctness suite + cross-package scenario matrix

**Goal:** Build the functional correctness suite: exercise each package's public API, plus the cross-package composition scenario matrix (INT-01 through INT-05).

**Requirements:** Brainstorm Acceptance Examples (functional correctness pass, cross-package composition pass).

**Dependencies:** U2, U3, U4, U5.

**Files:**
- `src/hummbl_benchmarks/suites/functional.py` (create — `FunctionalCorrectnessSuite(Suite)`)
- `src/hummbl_benchmarks/suites/scenarios.py` (create — `Scenario` dataclass + INT-01 through INT-05)
- `tests/test_functional.py` (create)
- `tests/test_scenarios.py` (create)

**Approach:**
1. `FunctionalCorrectnessSuite`: `register()` as `"functional"`. `run(spec, venv_path, python_version)`:
   - Per-package API checks: for each package, exercise the documented public API (governance: `Kernel.boot()`, `create_receipt()`, `store_receipt()`; base120: `Engine`; bus: `post_message()`, `read_entries`; tuples: `TypedTuple` validation; cognition: `post_entry()`, `read_entries()`; compression: operations). Checks are defined per-package in a `checks/` dict or method.
   - Cross-package scenarios: run INT-01 through INT-05 from `scenarios.py`.
2. `scenarios.py`: `Scenario` frozen dataclass (`scenario_id`, `packages: tuple[str, ...]`, `run: Callable[[Path], ScenarioResult]`). Five scenarios:
   - INT-01: governance + bus — boot Kernel, write bus message, verify receipt + bus entry integrity
   - INT-02: governance + tuples — create tuple, validate against governance authority, verify tuple receipt
   - INT-03: governance + kernel + bus + tuples — full composition: boot kernel, delegate via tuple, write bus message, validate end-to-end
   - INT-04: governance + cognition — create cognitive ledger entry, verify governance receipt
   - INT-05: bif + governance — ingest document via bif, verify governance receipt
3. `SuiteResult` includes `metrics`: `checks_passed`, `checks_failed`, `scenarios_passed`, `scenarios_failed`, per-check detail.

**Patterns to follow:** `hummbl-governance` `tests/kernel/test_kernel_performance.py` `_make_kernel`/`_tmp` helper pattern. `governance-bench` `tasks/` scenario structure.

**Test scenarios:**
- Happy path: `FunctionalCorrectnessSuite` against `hummbl-bus` exercises `post_message()` + `read_entries()` + corruption detection → `status: pass`
- Happy path: INT-01 scenario boots Kernel, writes bus message, verifies integrity → pass
- Happy path: INT-03 scenario exercises governance + kernel + bus + tuples end-to-end → pass
- Edge case: a package API check where the documented behavior differs from actual → `status: fail` with the specific check
- Error path: a scenario that raises an unexpected exception → `status: fail` with the traceback in details
- Integration: all 5 scenarios produce `SuiteResult`s that flow through U4 `to_record`

**Verification:** All 9 packages pass functional correctness; all 5 cross-package scenarios pass end-to-end.

---

### U7. Performance regression suite

**Goal:** Extend `BaseBenchmark` from governance-only to all packages, with per-Python-version baselines and drift detection.

**Requirements:** KTD7, KTD8. **Prerequisite:** oss PR exporting `BaseBenchmark` publicly (KTD8).

**Dependencies:** U2, U3, U4, U5. **External:** oss `hummbl-governance` public export of `BaseBenchmark`.

**Files:**
- `src/hummbl_benchmarks/suites/performance.py` (create — `PerformanceRegressionSuite(Suite)`)
- `src/hummbl_benchmarks/baselines.py` (create — baseline load/compare/drift using `BaseBenchmark`'s bootstrap CI + PSI)
- `baselines/<package>/performance/<python-version>.json` (create — initial baselines, generated from first run)
- `tests/test_performance.py` (create)
- `tests/test_baselines.py` (create)

**Approach:**
1. `PerformanceRegressionSuite`: `register()` as `"performance"`. `run(spec, venv_path, python_version)`:
   - For each package, define perf checks using `BaseBenchmark` subclassing: latency (e.g., 1000 receipts for governance, 1000 bus messages, 1000 tuple validations), throughput, memory. Each check subclasses `BaseBenchmark` and implements `run_single_iteration()`.
   - Run with `BenchmarkConfig` (iterations, warmup, confidence_level, bootstrap_samples, random_seed for reproducibility).
   - Compare results against `baselines/<package>/performance/<python_version>.json` using `compare_benchmarks()` (bootstrap CI + KS test + PSI drift).
2. `baselines.py`: `load_baseline(package, suite, python_version, baselines_dir)`, `compare_to_baseline(result, baseline) -> drift_report`, `save_baseline(result, baselines_dir)` (for initial baseline generation or explicit updates). Drift report includes PSI value, CI shift, and a `drift_detected: bool` flag.
3. If no baseline exists for a (package, python_version), the first run creates one (with a `baseline_created: true` flag in the result) — this is not a failure.
4. `SuiteResult` includes `metrics`: per-check `mean`, `median`, `std`, `confidence_interval`, plus `baseline_digest`, `drift` (PSI, CI shift, `drift_detected`).

**Patterns to follow:** `hummbl-governance` `hummbl_governance/benchmark.py` `BaseBenchmark` pattern. `hummbl-governance` `tests/kernel/test_kernel_performance.py` perf check pattern (1000 receipts, 10k sequence IDs, 1MB payload).

**Test scenarios:**
- Happy path: `PerformanceRegressionSuite` against `hummbl-governance` runs 1000-receipt latency check, produces a `BenchmarkResult` with bootstrap CI → `status: pass`
- Happy path: first run with no baseline creates `baselines/hummbl-governance/performance/3.13.json` → `status: pass` with `baseline_created: true`
- Happy path: second run against the created baseline → `status: pass` with `drift_detected: false`
- Edge case: a 2x slowdown injected (simulate by comparing against a stale fast baseline) → `drift_detected: true`, PSI flag, CI shift in the result
- Edge case: baseline for 3.11 differs from 3.13 → both load correctly, no cross-version false drift
- Error path: a perf check that raises → `status: error` with the exception, other checks continue
- Integration: drift report flows into the `Record` via U4 `to_record` (`baseline_digest`, `drift` fields)

**Verification:** Perf suite runs against all 9 packages on 3 Python versions; baselines are created on first run; drift is detected when a 2x slowdown is introduced; no false drift across Python versions.

**Execution note:** Blocked until the oss PR exporting `BaseBenchmark` publicly (KTD8) merges. If the oss PR is delayed, U7 can be stubbed with a local `BaseBenchmark` import from the internal module path as a temporary measure — record this as a deferred implementation note, not the final design.

---

### U8. Robustness & adversarial suite (per-package)

**Goal:** Implement the 6 robustness categories from `test_kernel_performance.py` (adversarial, edge cases, race conditions, recovery, invariant enforcement, fuzzing), generalized per-package — full 6 for governance/kernel/bus, smoke test for base120/tuples.

**Requirements:** Brainstorm Solution §4 (robustness/adversarial).

**Dependencies:** U2, U3, U4, U5.

**Files:**
- `src/hummbl_benchmarks/suites/robustness.py` (create — `RobustnessSuite(Suite)`)
- `src/hummbl_benchmarks/suites/robustness_checks.py` (create — per-package check registry)
- `tests/test_robustness.py` (create)

**Approach:**
1. `RobustnessSuite`: `register()` as `"robustness"`. `run(spec, venv_path, python_version)`:
   - For packages with real adversarial surfaces (governance, kernel, bus): run all 6 categories:
     - Adversarial: bypass invariants, forge receipts, escalate privileges
     - Edge cases: empty strings, unicode, max sizes, null bytes, injection
     - Race conditions: concurrent writes, shared state mutation (using `threading`)
     - Recovery: corrupted chains, missing files, truncated JSONL
     - Invariant enforcement: verify every panic triggers on violation
     - Fuzzing: random payloads, random agents, random sequences (seeded `random` for reproducibility)
   - For packages without adversarial surfaces (base120, tuples, bif, hummbl, cognition, compression): a single smoke test (malformed input rejected cleanly, no crash).
2. `robustness_checks.py`: per-package check registry. Each check is a function `(spec, venv_path) -> CheckResult`. Checks are tagged with category for reporting.
3. `SuiteResult` includes `metrics`: per-category `checks_passed`, `checks_failed`, and per-check detail (category, input, expected, actual).

**Patterns to follow:** `hummbl-governance` `tests/kernel/test_kernel_performance.py` docstring categories (the 8-category structure). `governance-bench` adversarial task patterns.

**Test scenarios:**
- Happy path: `RobustnessSuite` against `hummbl-governance` runs all 6 categories → `status: pass`
- Happy path: `RobustnessSuite` against `base120` runs the smoke test (malformed input rejected) → `status: pass`
- Edge case: malformed JSONL input to the bus is rejected cleanly (not crashed) → adversarial check passes
- Edge case: concurrent writes to the bus don't corrupt state → race condition check passes
- Error path: a forged receipt is accepted (invariant not enforced) → invariant enforcement check fails with `status: fail`
- Error path: fuzzing with a seeded random payload crashes the package → fuzzing check fails with the crashing input recorded
- Integration: all check results flow through U4 `to_record`

**Verification:** Governance/kernel/bus pass all 6 robustness categories; other packages pass smoke tests; a deliberately broken invariant is caught.

---

### U9. Dashboard, CI workflow, and oss CI integration

**Goal:** Build the results dashboard with trend history, the `hummbl-benchmarks` CI workflow, and an oss CI integration that runs the suite on oss changes.

**Requirements:** KTD11. Brainstorm Acceptance Examples (dashboard trend, CI integration).

**Dependencies:** U3, U4, U5, U6, U7, U8.

**Files:**
- `src/hummbl_benchmarks/dashboard.py` (create — renders `results/history.jsonl` into a dashboard)
- `src/hummbl_benchmarks/templates/` (create — dashboard templates, stdlib-only rendering)
- `results/history.jsonl` (created at runtime — append-only result history)
- `.github/workflows/ci.yml` (modify — add `validate-packages` job)
- `.github/workflows/dashboard.yml` (create — publishes dashboard on schedule or push)
- `oss` repo: `.github/workflows/ci.yml` (modify — add a job that triggers `hummbl-benchmarks` against changed packages, OR document the cross-repo trigger)

**Approach:**
1. `dashboard.py`: reads `results/history.jsonl`, renders:
   - Latest pass/fail per package per suite per Python version (table)
   - Performance trend over last N releases (latency/throughput with bootstrap CI bands, using `BaseBenchmark`'s `MetricResult` data)
   - Drift alerts (PSI flag when a metric shifts vs baseline)
   - Dashboard technology (static HTML via stdlib `string.Template` + JSON data, or Gradio Space) is the implementer's choice, constrained by stdlib-only runtime. If Gradio, it's a `[dashboard]` extra, not a runtime dep.
2. `ci.yml` `validate-packages` job: runs `hummbl-benchmarks run --package all --suite all --python 3.11,3.12,3.13` on push/PR to `main`. Publishes `results/history.jsonl` and result `Record`s as CI artifacts.
3. `dashboard.yml`: on schedule (e.g., nightly) or push to `main`, regenerates the dashboard from `results/history.jsonl` and publishes to GitHub Pages (or updates a Gradio Space).
4. oss CI integration: add a job to `oss/.github/workflows/ci.yml` that, on push to `main`, triggers the `hummbl-benchmarks` validate-packages workflow via `repository_dispatch` or `workflow_dispatch`. This catches package breakage at the source. (Alternative: document a manual trigger and defer automation — implementer's call based on oss CI complexity.)

**Patterns to follow:** `governance-bench` `leaderboard.py` (Gradio Space pattern, if Gradio chosen). GitHub Actions `workflow_dispatch`/`repository_dispatch` cross-repo trigger pattern.

**Test scenarios:**
- Happy path: `dashboard.py` renders `results/history.jsonl` (with 10 entries) into an HTML page with a pass/fail table and a perf trend chart
- Happy path: dashboard shows a 2x latency regression in red (drift alert from PSI flag)
- Edge case: `results/history.jsonl` with a single entry → dashboard renders without errors
- Edge case: `results/history.jsonl` empty → dashboard renders an empty state
- Integration: `ci.yml` `validate-packages` job runs the full suite and publishes artifacts
- Integration: oss CI `repository_dispatch` triggers the `hummbl-benchmarks` workflow

**Verification:** Dashboard renders trend history from `results/history.jsonl`; CI workflow runs the suite on push/PR; oss CI triggers the cross-repo validation.

**Execution note:** Dashboard technology is deferred to implementation (KTD11). The implementer picks Gradio Space (matches `governance-bench`, but adds a `[dashboard]` extra) or static GitHub Pages (stdlib-only, no extra deps) based on what fits the HUMMBL convention most cleanly.

---

## Verification Contract

The plan is complete when:

1. **U1:** `hummbl-benchmarks` repo revived, `pip install -e ".[test]"` succeeds, CI triggers on `main`
2. **U2:** `default_package_specs()` returns 9 valid `PackageSpec`s; malformed specs rejected
3. **U3:** Runner executes a stub suite against a stub package; parallel execution works; runner exits non-zero on failure
4. **U4:** `SuiteResult` → `hummbl-eval` `Record` conversion is deterministic (identical inputs → identical digests); failure receipts validate against EAL schema; `hummbl-eval-github` Phase 1 compliance confirmed (KTD3 assumption resolved)
5. **U5:** Install-fidelity suite catches a deliberately broken wheel; all 9 packages pass on a clean venv
6. **U6:** All 9 packages pass functional correctness; all 5 cross-package scenarios (INT-01 through INT-05) pass
7. **U7:** Perf suite runs against all 9 packages on 3 Python versions; baselines created on first run; 2x slowdown detected as drift; no false drift across Python versions. **Blocked until oss PR exporting `BaseBenchmark` (KTD8) merges.**
8. **U8:** Governance/kernel/bus pass all 6 robustness categories; other packages pass smoke tests; broken invariant caught
9. **U9:** Dashboard renders trend history; CI workflow runs the suite; oss CI triggers cross-repo validation

**Definition of Done:**
- All 9 units complete and verified
- `hummbl-benchmarks run --package all --suite all --python 3.11,3.12,3.13` exits 0 against the latest oss packages
- Result `Record`s are deterministic and validate against the `hummbl-eval` contract
- Failure receipts validate against the EAL schema
- Dashboard renders with trend history
- CI runs the suite on push/PR to `main`
- oss PR exporting `BaseBenchmark` publicly (KTD8) is merged
- `hummbl-eval-github` Phase 1 compliance (KTD3) is confirmed or the fallback schema is in place

---

## Risks and Mitigations

| Risk | Likelihood | Impact | Mitigation |
|------|-----------|--------|------------|
| `hummbl-eval-github` Phase 1 compliance blocks the result schema (KTD3) | Medium | High — forces fallback schema | KTD3 includes a documented fallback (self-contained `results.py` schema). Flag for confirmation early in U4 implementation. |
| oss PR exporting `BaseBenchmark` (KTD8) is delayed | Medium | Medium — blocks U7 | U7 can temporarily import from internal module path; record as deferred note, not final design. |
| `hummbl-bif` CLI smoke test is flaky (depends on `bif_cli.py` stability) | Low | Low | Pin to `--help` exit code only, not output content. |
| Parallel execution hits venv creation contention on Windows | Medium | Medium | Use unique temp dirs per (package, python_version) worker; `venv.create(clear=True)`. |
| Perf baselines drift across CI runner hardware | Medium | Medium — false drift signals | Document that baselines are runner-specific; regenerate baselines when CI runner changes. PSI threshold tuning may be needed. |
| `hummbl-eval` `0.1.0.dev0` source-build is fragile | Low | Medium | Pin to a specific `hummbl-eval-github` commit or tag; document the source-install step clearly. |

---

## Dependencies / Prerequisites

- **`hummbl-eval` (from `hummbl-eval-github`):** Built from source, `0.1.0.dev0`. Required for U4 (result schema). Not on PyPI.
- **`hummbl-governance` public `BaseBenchmark` export (oss PR):** Prerequisite for U7 (performance suite). The oss PR adds `BaseBenchmark`, `BenchmarkConfig`, `BenchmarkResult`, `MetricResult`, `compare_benchmarks` to `hummbl_governance/__init__.py` exports.
- **`hummbl-assurance` EAL schemas:** Vendored into `hummbl-benchmarks/schemas/` for U4 (failure receipt emission). No runtime dependency on `aaa_eal` (keeps `hummbl-benchmarks` stdlib-only).
- **oss packages (9):** The test targets. Published packages installed from PyPI; pre-release packages (`hummbl-kernel`, `hummbl`) built from oss source.

---

## Open Questions

- **Dashboard technology (KTD11):** Gradio Space (matches `governance-bench`, adds `[dashboard]` extra) vs. static GitHub Pages (stdlib-only). Deferred to U9 implementation.
- **oss CI cross-repo trigger mechanism:** `repository_dispatch` vs. `workflow_dispatch` vs. manual trigger. Deferred to U9 implementation based on oss CI complexity.
- **Baseline regeneration policy:** When CI runner hardware changes, baselines must be regenerated. The policy (manual PR vs. automated detection) is deferred to implementation.

---

## Sources & Research

- `oss/packages/python/hummbl-governance/hummbl_governance/__init__.py` — public API surface (Kernel, ReceiptEngine, etc.); confirmed `BaseBenchmark` is NOT exported (KTD8 basis)
- `oss/packages/python/hummbl-governance/hummbl_governance/benchmark.py` — `BaseBenchmark` 415-line framework (bootstrap CI, KS test, PSI drift, `compare_benchmarks`)
- `oss/packages/python/hummbl-governance/tests/kernel/test_kernel_performance.py` — 4 perf tests, 8-category docstring (6 unimplemented)
- `oss/.github/workflows/ci.yml` — confirmed no wheel-build/wheel-install step (only `pip install -e ".[test]"`)
- `hummbl-eval-github/pyproject.toml` — `hummbl-eval` `0.1.0.dev0`, not published (KTD9 basis)
- `hummbl-eval-github/src/hummbl_eval/__init__.py` — public API: `Record`, `Relation`, `canonicalize_json`, `digest_bytes`, `load_json`, `new_urn_uuid7` (KTD3 basis)
- `hummbl-eval-github/AGENTS.md` — Phase 1 restrictions (no runners/persistence) — KTD3 compliance assumption
- `hummbl-assurance/SPEC.md` — EAL spec, 13 reason codes, golden fixtures (T1-T18)
- `hummbl-assurance/conformance/verify_conformance.py` — 441-line conformance verifier (EAL emission pattern for U4)
- `hummbl-assurance/aaa_eal/core.py` — 728-line deterministic EAL core (receipt schema source for U4)
- `oss/packages/python/hummbl-bif/` — no `hummbl_bif/` module; `bif_cli.py` + `mcp_server.py` scripts (KTD10 basis)
- `hummbl-benchmarks/docs/audits/AUDIT-2026-08-23.md` — placeholder repo audit (P1 README drift, P3 CI `master`→`main`)
- Package `__init__.py` files for base120, hummbl-kernel, hummbl, hummbl-tuples, hummbl-bus, hummbl-cognition, governed-compression — public API surfaces for U6 functional checks

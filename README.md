# hummbl-benchmarks

Standardized evaluation suites for HUMMBL framework claims. Agent governance benchmarks, Base120 coverage tests, ASPI classification accuracy, and trust scoring validation.

## What This Is

Without benchmarks, framework claims are unfalsifiable. This repo provides reproducible evaluation suites that test whether HUMMBL's tools actually work as claimed.

**Extraction status: BUILD NEW** -- No unified benchmark suite exists. Individual tests are scattered across repos. This centralizes evaluation.

## Benchmark Categories

### Governance Benchmarks
- Kill switch response time (DISENGAGED → EMERGENCY)
- Circuit breaker state transitions under failure injection
- Trust score convergence under known behavioral patterns
- Bus message throughput and integrity under concurrent writes

### Intelligence Taxonomy Benchmarks
- ASPI vs ANI vs AGI classification accuracy on model outputs
- Domain expertise depth measurement within ASPI tier
- Cross-domain transfer detection (ASPI → AGI threshold)

### Base120 Benchmarks
- Mental model coverage across problem domains
- Model selection accuracy (which Base120 model fits which problem)
- Inter-rater reliability of Base120 categorization

### Methodology Benchmarks
- MTSMU evidence completeness scoring
- HUAOMP lens coverage on real-world analysis sessions
- CAES pillar coverage in governance deployments

## Structure

```
docs/
  methodology.md       # Benchmark design principles
  scoring.md           # How benchmarks are scored
  reporting.md         # Result reporting format
src/
  governance/          # Kill switch, circuit breaker, trust benchmarks
  taxonomy/            # ANI/ASPI/AGI/ASI classification benchmarks
  base120/             # Mental model benchmarks
  methodology/         # MTSMU, HUAOMP, CAES benchmarks
tests/
examples/
  sample-results/      # Example benchmark runs
```

## License

MIT — see [LICENSE](LICENSE).

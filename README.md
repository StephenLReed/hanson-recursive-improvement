# Economic growth under machine intelligence and recursive improvement

Reproducibility artifact for an AI-assisted preprint on the Hanson + Recursive Improvement (H+RI) model. The model separates research capability, qualified deployment capacity, final spending, and realized output. All experiment inputs are synthetic or illustrative. The outputs are conditional stress tests of an accounting and capacity model.

Read the [full paper (PDF)](hanson-recursive-improvement.pdf).

## Reproduce

Requires Python 3.10 or later and the standard library. The commands use no network, credentials, proprietary data or LLM endpoint.

```sh
python3 model.py --verify --enclose
python3 experiments.py --output results
```

- `model.py` implements quarterly capability and sector delivery, illustrative macro paths, a 720-run factorial sweep and a targeted local sweep. The optional enclosure bisects feedback-by-aggregation rectangles to obtain a numerical bracket over the stated continuous domain.
- `experiments.py` changes digital valuation weights and delivery/spending caps, then runs a 128-seed paired synthetic portfolio simulation with five workflow arms.
- `results/macro_enclosure.txt` contains the scenario and enclosure output. The CSV files preserve accounting outputs, seed-level workflow results paired summaries, direct overloaded-arm contrasts and the analytic digital-weight threshold. The workflow Monte Carlo standard errors describe repeatability inside the simulator.

The **2036 growth rate** is the change between 2035 and 2036 calendar-year average flows. The **2036 level** is measured relative to the 2026 annual average. Sector attribution in the additive specification uses fixed reference weights and proportional utilization if final spending binds. The numerical enclosure uses floating-point arithmetic with a small comparison margin. It holds the sector weights fixed and varies feedback and the aggregation order over the stated domain. Alternative valuation weights are evaluated separately.

## Scope

The model does not identify an empirical national GDP ceiling or assign probabilities to rate or level outcomes. The workflow simulator assumes review-time changes leave the modeled acceptance criterion unchanged. It estimates the implications of that assumption and cannot establish that any particular platform achieves it. No experiments run an autonomous research or deployment process.

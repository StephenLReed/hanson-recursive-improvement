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

## Annual output in the digital-led additive expedition scenario

The table shows the paper’s highest reported 2036 output level scenario (`digital_level_max` in the replay), with 2028 admission and additive aggregation. Each row averages the four quarters and uses total 2026 model output as the unit. The three sector contributions use the model’s fixed reference weights (40%, 45%, and 15%) and share the same proportional adjustment when final spending binds. The weights are scenario assumptions. Display rounding can affect the sum. [Full-precision CSV](results/digital_level_max_annual_output.csv)

| Year | Total output | Digital-intensive | Physical production and delivery | Essential services |
|---:|---:|---:|---:|---:|
| 2026 | 1.000 | 0.400 | 0.450 | 0.150 |
| 2027 | 1.020 | 0.408 | 0.459 | 0.153 |
| 2028 | 1.245 | 0.569 | 0.515 | 0.160 |
| 2029 | 1.963 | 1.107 | 0.679 | 0.178 |
| 2030 | 3.345 | 2.199 | 0.934 | 0.212 |
| 2031 | 5.451 | 4.027 | 1.188 | 0.236 |
| 2032 | 8.618 | 6.951 | 1.421 | 0.247 |
| 2033 | 13.626 | 11.715 | 1.659 | 0.252 |
| 2034 | 21.542 | 19.389 | 1.901 | 0.252 |
| 2035 | 34.059 | 31.659 | 2.150 | 0.250 |
| 2036 | 53.847 | 51.195 | 2.408 | 0.244 |

The 2036 level is 53.847 times the 2026 base and stands 58.10% above 2035. The full-period compound growth rate is 48.98%, and digital-intensive output accounts for 96.12% of the 2026–2036 gain. The table uses each year’s simulated output and realized sector contributions. [All scenario paths](results/growth_paths.csv) · [Scenario and enclosure summary](results/macro_enclosure.txt)

For an illustrative dollar scale, multiply by $24.7 trillion, the rounded Q3 2026 U.S. real GDP annual rate in chained 2017 dollars from the November 25, 2026 release. That gives about $841 trillion in 2035 and $1,330 trillion in 2036 in model output equivalents. The dollar amounts are conditional rescalings. Company market capitalization would require separate assumptions about earnings, the firms that capture them, and valuation. [BEA real GDP series via ALFRED](https://alfred.stlouisfed.org/series?seid=GDPC1)

## Scope

The model does not identify an empirical national GDP ceiling or assign probabilities to rate or level outcomes. The workflow simulator assumes review-time changes leave the modeled acceptance criterion unchanged. It estimates the implications of that assumption and cannot establish that any particular platform achieves it. No experiments run an autonomous research or deployment process.

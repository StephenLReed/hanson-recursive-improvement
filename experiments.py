"""Run digital accounting and agent workflow experiments using synthetic inputs."""
import argparse
import csv
import heapq
import itertools
import random
import statistics
from dataclasses import dataclass
from pathlib import Path

from model import FAST, LOW_DEMAND, WEIGHTS, replay

HORIZON = 365
SEEDS = range(20261128, 20261256)


@dataclass(frozen=True)
class Proposal:
    created: float
    prep: float
    review: float
    digital: bool
    accepted: bool
    demanded: bool
    qualification: float
    recurrence: float


def generate_proposals(seed):
    """Generate common prospective opportunities before selecting a workflow arm."""
    rng = random.Random(seed)
    weeks = []
    for week in range(48):
        proposals = []
        for _ in range(6):
            created = week * 7 + rng.uniform(0, 6)
            digital = rng.random() < 0.7
            proposals.append(Proposal(
                created, rng.uniform(6, 40), rng.uniform(2, 5), digital,
                rng.random() < 0.8, rng.random() < 0.65,
                0 if digital else rng.uniform(14, 55), 30 if digital else 90,
            ))
        weeks.append(proposals)
    return weeks


def portfolio(weeks, breadth=3, prep_factor=1, review_factor=1, lanes=2):
    """Process a fixed-assurance queue by review arrival, with dedicated lanes."""
    inputs = [proposal for week in weeks for proposal in week[:breadth]]
    arrivals = sorted(
        ((proposal.created + prep_factor * proposal.prep, index, proposal)
         for index, proposal in enumerate(inputs)),
    )
    available = [0.0] * lanes
    waits = []
    review_completions = 0
    backlog = 0
    first = 0
    retained = 0
    retained_digital = 0
    for arrival, _, proposal in arrivals:
        start = max(arrival, available[0])
        verdict = start + review_factor * proposal.review
        heapq.heapreplace(available, verdict)
        if arrival <= HORIZON:
            waits.append(start - arrival)
            review_completions += verdict <= HORIZON
            backlog += verdict > HORIZON
        launch = verdict + proposal.qualification
        qualifies = proposal.accepted and launch <= HORIZON
        recurring = qualifies and proposal.demanded and launch + proposal.recurrence <= HORIZON
        first += qualifies
        retained += recurring
        retained_digital += recurring and proposal.digital
    return {
        "proposals": len(inputs), "reviews_by_day_365": review_completions,
        "review_backlog_day_365": backlog, "mean_eventual_wait_days": statistics.mean(waits),
        "first_deployment_proxies": first, "recurring_deployment_proxies": retained,
        "recurring_digital_proxies": retained_digital,
    }


def workflow_results():
    arms = (
        ("reference", {}),
        ("faster_preparation", dict(prep_factor=.35)),
        ("faster_preparation_and_broader_search", dict(prep_factor=.35, breadth=6)),
        ("broader_search_and_reusable_assurance", dict(prep_factor=.35, breadth=6, review_factor=.6)),
        ("broader_search_and_four_review_lanes", dict(prep_factor=.35, breadth=6, lanes=4)),
    )
    rows = []
    for seed in SEEDS:
        weeks = generate_proposals(seed)
        for label, parameters in arms:
            rows.append({"seed": seed, "arm": label, **portfolio(weeks, **parameters)})

    metrics = ("review_backlog_day_365", "mean_eventual_wait_days",
               "first_deployment_proxies", "recurring_deployment_proxies", "recurring_digital_proxies")
    summary = []
    reference = [row for row in rows if row["arm"] == "reference"]
    for label, _ in arms:
        sample = [row for row in rows if row["arm"] == label]
        record = {"arm": label}
        for metric in metrics:
            differences = [row[metric] - control[metric]
                           for row, control in zip(sample, reference, strict=True)]
            record[metric] = statistics.mean(row[metric] for row in sample)
            record[f"{metric}_difference"] = statistics.mean(differences)
            record[f"{metric}_mcse"] = statistics.stdev(differences) / len(differences) ** .5
        summary.append(record)
    contrasts = []
    overloaded = [row for row in rows
                  if row["arm"] == "faster_preparation_and_broader_search"]
    for label, _ in arms[-2:]:
        sample = [row for row in rows if row["arm"] == label]
        for metric in metrics:
            differences = [row[metric] - control[metric]
                           for row, control in zip(sample, overloaded, strict=True)]
            contrasts.append({
                "arm": label,
                "comparison": "faster_preparation_and_broader_search",
                "metric": metric,
                "mean_paired_difference": statistics.mean(differences),
                "paired_mcse": statistics.stdev(differences) / len(differences) ** .5,
            })
    return rows, summary, contrasts


def digital_results():
    rows = []
    caps = {
        "expedition": FAST,
        "slower_digital": (1.45, *FAST[1:]),
        "slower_physical_and_essential": (FAST[0], 1.12, 1.05, FAST[3]),
        "slower_spending": LOW_DEMAND,
    }
    for digital_weight, (label, bounds) in itertools.product(
            (.10, .25, WEIGHTS[0], .60), caps.items()):
        weights = (digital_weight, .75 * (1 - digital_weight), .25 * (1 - digital_weight))
        level, growth, *other = replay(rho=1, bounds=bounds, weights=weights)
        components = other[-1]
        assert abs(sum(components) - level) < 1e-10
        counterfactual = replay(start=2037)[0]
        rows.append({
            "reference_weight": digital_weight, "cap_family": label,
            "annual_output_index": level, "annual_growth_fraction": growth,
            "digital_share_gain_since_2026": (components[0] - digital_weight) / (level - 1),
            "digital_share_vs_2036_background": (
                (components[0] - counterfactual * digital_weight) / (level - counterfactual)
            ),
        })
    return rows


def digital_weight_threshold():
    """Analytic threshold for additive accounting when its spending cap is slack."""
    bounds = (1.45, *FAST[1:])
    assert max(bounds[:3]) < bounds[3]
    digital = replay(rho=1, bounds=bounds, weights=(1, 0, 0))[0]
    other = replay(rho=1, bounds=bounds, weights=(0, .75, .25))[0]
    threshold = (other - 1) / (digital + other - 2)
    weights = (threshold, .75 * (1 - threshold), .25 * (1 - threshold))
    outcome = replay(rho=1, bounds=bounds, weights=weights)
    assert abs((outcome[-1][0] - threshold) / (outcome[0] - 1) - .5) < 1e-10
    return [{
        "cap_family": "slower_digital", "digital_only_2036_index": digital,
        "other_only_2036_index": other,
        "digital_weight_for_half_of_2026_to_2036_gain": threshold,
    }]


def growth_paths(digital_level_sectors=None):
    scenarios = (
        ("background", dict(start=2037)),
        ("complementary_expedition", {}),
        ("digital_level_max", dict(rho=1)),
        ("digital_growth_witness", dict(rho=1, feedback=.01809768)),
        ("digital_tight_spending", dict(rho=1, bounds=LOW_DEMAND)),
    )
    rows = []
    for label, parameters in scenarios:
        path = {}
        sector_path = digital_level_sectors if label == "digital_level_max" else None
        replay(**parameters, annual_path=path, annual_sector_path=sector_path)
        rows.extend({"scenario": label, "year": year, "annual_output_index": index}
                    for year, index in path.items())
    return rows


def save_csv(path, rows):
    with path.open("w", newline="", encoding="utf-8") as target:
        writer = csv.DictWriter(target, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("results"))
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    digital_level_sectors = {}
    annual_paths = growth_paths(digital_level_sectors)
    digital_level_output = []
    for row in annual_paths:
        if row["scenario"] == "digital_level_max":
            year = row["year"]
            digital, physical, essential = digital_level_sectors[year]
            digital_level_output.append({
                "year": year,
                "annual_output_index": row["annual_output_index"],
                "digital_intensive_contribution": digital,
                "physical_production_delivery_contribution": physical,
                "essential_services_contribution": essential,
            })
    outputs = {
        "digital_accounting.csv": digital_results(),
        "growth_paths.csv": annual_paths,
        "digital_level_max_annual_output.csv": digital_level_output,
        "digital_weight_threshold.csv": digital_weight_threshold(),
    }
    trials, summary, contrasts = workflow_results()
    outputs["workflow_paired_trials.csv"] = trials
    outputs["workflow_summary.csv"] = summary
    outputs["workflow_bottleneck_contrasts.csv"] = contrasts
    for name, rows in outputs.items():
        save_csv(args.output / name, rows)
        print(f"{name}: {len(rows)} rows")


if __name__ == "__main__":
    main()

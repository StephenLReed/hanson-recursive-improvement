"""Reproduce the H+RI scenarios with Python 3 standard library."""
import argparse
import functools
import itertools
import math


WEIGHTS = (0.40, 0.45, 0.15)
RHO = -0.55
BASELINE = 1.02
EXOGENOUS = 1.25
NORMALIZER = sum(BASELINE ** (-index / 4) for index in range(4)) / 4
FAST = (1.95, 1.35, 1.18, 1.55)
STAGED = (1.45, 1.12, 1.05, 1.20)
TIGHT = (1.20, 1.05, 1.02, 1.08)
LOW_DEMAND = (*FAST[:3], 1.20)
FEEDBACK_SATURATION = math.log(2.4) / math.expm1(math.log(EXOGENOUS) / 4)


def ces(values, rho=RHO, weights=WEIGHTS):
    if rho == 0:
        return math.exp(sum(weight * math.log(value)
                            for weight, value in zip(weights, values)))
    if abs(rho) < 1e-5:
        offset = sum(weight * math.expm1(rho * math.log(value))
                     for weight, value in zip(weights, values))
        return math.exp(math.log1p(offset) / rho)
    return sum(weight * value ** rho
               for weight, value in zip(weights, values)) ** (1 / rho)


def replay(start=2028, bounds=FAST, feedback=0.65, rho=RHO, use_bounds=False,
           weights=WEIGHTS, annual_path=None, annual_sector_path=None):
    """Replay quarterly caps, optionally recording annual totals and additive contributions."""
    if annual_sector_path is not None:
        if rho != 1:
            raise ValueError("Annual sector contributions require additive aggregation (rho=1)")
        annual_sector_path[2026] = tuple(weights)
    log_q = 0.0
    research = 0.0
    delivered = [1.0, 1.0, 1.0]
    spending = 1.0
    annual = {2026: 1.0}
    quarter_end = 1.0
    for year in range(2027, 2037):
        quarterly = []
        sector_flows = [0.0, 0.0, 0.0]
        for quarter in range(4):
            prior_q = log_q
            if year >= start:
                # Verified log gain above exogenous change, with a resource ceiling.
                verified = min(math.log(2.4), feedback * math.expm1(min(prior_q, 4))) / 4
                log_q += math.log(EXOGENOUS) / 4 + verified
                research += min(0.55, 0.13 * math.expm1(min(prior_q, 4))) / 4
                log_potential = (1.8 * log_q + 0.20 * research,
                                 0.55 * log_q + 0.65 * research,
                                 0.15 * log_q + 0.25 * research)
                for index in range(3):
                    available = delivered[index] * bounds[index] ** 0.25
                    delivered[index] = (available if use_bounds else
                                        min(available, math.exp(log_potential[index])))
                spending *= bounds[3] ** 0.25
            elapsed = year - 2027 + (quarter + 1) / 4
            baseline = BASELINE ** elapsed / NORMALIZER
            potential = ces(delivered, rho, weights)
            utilization = min(1, spending / potential)
            quarter_end = baseline * potential * utilization
            if rho == 1 and (year == 2036 or annual_sector_path is not None):
                for index, (weight, capacity) in enumerate(zip(weights, delivered)):
                    sector_flows[index] += baseline * utilization * weight * capacity / 4
            quarterly.append(quarter_end)
        annual[year] = sum(quarterly) / 4
        if annual_sector_path is not None:
            annual_sector_path[year] = tuple(sector_flows)
    if annual_path is not None:
        annual_path.update(annual)
    final = annual[2036]
    return (final, annual[2036] / annual[2035] - 1, final ** 0.1 - 1,
            math.exp(log_q), *delivered, spending, quarter_end, tuple(sector_flows))


def verify():
    assert math.isclose(ces((4, 4, 4)), 4)
    assert math.isclose(ces((1, 1, 1), 0), 1)
    assert math.isclose(ces((2, 3, 5), 1e-10), ces((2, 3, 5), 0))
    upper = replay(use_bounds=True)
    for start, bounds, feedback in itertools.product(
            (2028, 2031, 2034), (TIGHT, STAGED, FAST), (0, 0.18, 0.65, 2)):
        assert replay(start, bounds, feedback)[0] <= upper[0] + 1e-10
    quarters = (8.25, 8.5, 8.75, 9.0)
    direct = sum(BASELINE ** (duration + 1) * min(
        ces([value ** duration for value in FAST[:3]]), FAST[3] ** duration
    ) for duration in quarters) / (4 * NORMALIZER)
    assert math.isclose(upper[0], direct)
    assert math.isclose(replay(feedback=FEEDBACK_SATURATION)[0], replay(feedback=100)[0])
    totals = {}
    sectors = {}
    digital_case = replay(rho=1, annual_path=totals, annual_sector_path=sectors)
    assert sectors[2026] == WEIGHTS
    assert sectors[2036] == digital_case[-1]
    assert all(math.isclose(sum(sectors[year]), total) for year, total in totals.items())
    assert math.isclose(replay(start=2037)[0], BASELINE ** 10)
    assert upper[1] < BASELINE * max(FAST) - 1
    assert math.isclose(replay(rho=1, feedback=0.01809768)[1], 0.90355293, abs_tol=1e-7)
    assert math.isclose(replay(rho=0, feedback=FEEDBACK_SATURATION)[0], 46.39532473)
    assert math.isclose(replay(rho=0)[1], BASELINE * ces(FAST[:3], 0) - 1)
    assert math.isclose(replay(start=2037)[1], 0.02)
    # A 45% annual 2036 endpoint growth has a 1.45 ratio, not a 0.45 log rate.
    assert math.isclose(math.log(1.45), 0.371563556432483)


def enclose_growth():
    """Numerically bound the continuous feedback and CES domain by monotonicity."""
    feedback_nodes = (0, .001, .005, .01, .02, .035, .05, .08, .12,
                      .2, .4, .7, 1, 2, 4, 8, FEEDBACK_SATURATION)
    rho_nodes = (-1.5, -.5, 0, .3, .6, .8, .9, 1)
    witness = replay(rho=1, feedback=0.01809768)[1]
    tolerance = 0.0005  # Growth fraction, or 0.05 percentage point.
    splits = 0

    for start, bounds in itertools.product(
            range(2028, 2037), (TIGHT, STAGED, FAST, LOW_DEMAND)):
        @functools.lru_cache(maxsize=None)
        def annual_levels(feedback, rho):
            level, growth, *_ = replay(start, bounds, feedback, rho)
            return level / (1 + growth), level

        rectangles = [
            (left, right, lower, upper, 0)
            for (left, right), (lower, upper) in itertools.product(
                itertools.pairwise(feedback_nodes), itertools.pairwise(rho_nodes)
            )
        ]
        while rectangles:
            left, right, lower, upper, depth = rectangles.pop()
            old_low = annual_levels(left, lower)[0]
            new_high = annual_levels(right, upper)[1]
            if new_high / old_low - 1 + 1e-10 <= witness + tolerance:
                continue

            splits += 1
            if splits > 100_000:
                raise RuntimeError("The numerical enclosure did not converge")
            if depth % 2 == 0:
                middle = (lower + upper) / 2
                rectangles.append((left, right, lower, middle, depth + 1))
                rectangles.append((left, right, middle, upper, depth + 1))
            else:
                middle = (left + right) / 2
                rectangles.append((left, middle, lower, upper, depth + 1))
                rectangles.append((middle, right, lower, upper, depth + 1))

    return witness, witness + tolerance, splits


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify", action="store_true")
    parser.add_argument("--enclose", action="store_true",
                        help="numerically enclose the continuous 2036 growth maximum")
    args = parser.parse_args()
    if args.verify:
        verify()
    cases = [
        ("Baseline", dict(start=2037)),
        ("Exogenous AI progress", dict(feedback=0)),
        ("Early / tight", dict(bounds=TIGHT)),
        ("Early / staged", dict(bounds=STAGED)),
        ("Early / expedition", {}),
        ("Delayed / expedition", dict(start=2031)),
        ("Late / expedition", dict(start=2034)),
        ("Early / more feedback", dict(feedback=2)),
        ("Early / hard complement", dict(rho=-1.5)),
        ("Early / geometric aggregate", dict(rho=0)),
        ("Early / tighter demand", dict(bounds=LOW_DEMAND)),
        ("Early / saturated feedback", dict(feedback=FEEDBACK_SATURATION)),
        ("Early / digital led", dict(rho=1)),
        ("Refined digital growth witness", dict(rho=1, feedback=0.01809768)),
        ("Digital led / slower digital", dict(rho=1, bounds=(1.45, *FAST[1:]))),
        ("Digital led / slower physical", dict(rho=1, bounds=(1.95, 1.12, 1.05, 1.55))),
        ("Digital led / tighter demand", dict(rho=1, bounds=LOW_DEMAND)),
        ("Expedition level envelope", dict(use_bounds=True)),
    ]
    print("Scenario                      Index      YoY     CAGR        Q        D      P      E       S      Q4")
    for name, values in cases:
        level, terminal, cagr, capability, digital, physical, essential, demand, end, contributions = replay(**values)
        print(f"{name:28} {level:6.3f} {terminal:8.2%} {cagr:8.2%} "
              f"{capability:8.2f} {digital:8.2f} {physical:6.2f} "
              f"{essential:6.2f} {demand:7.2f} {end:7.2f}")
        if sum(contributions):
            share = (contributions[0] - WEIGHTS[0]) / (level - 1)
            print(f"  Digital share of the 2026–2036 output gain: {share:.2%}")
    grid = {
        (start, bounds, feedback, rho): replay(start, bounds, feedback, rho)
        for start, bounds, feedback, rho in itertools.product(
            range(2028, 2037), (TIGHT, STAGED, FAST, LOW_DEMAND),
            (0, 0.18, 0.65, 2, FEEDBACK_SATURATION), (-1.5, RHO, 0, 1)
        )
    }
    print(f"Finite grid: {len(grid)} paths")
    for label, metric in (("annual level", 0), ("annual growth", 1)):
        parameters = max(grid, key=lambda parameter: grid[parameter][metric])
        result = grid[parameters]
        print(f"Max {label}: {parameters}, level {result[0]:.6f}, growth {result[1]:.4%}")
    feedback, result = max(
        ((point / 100_000_000, replay(feedback=point / 100_000_000, rho=1))
         for point in range(1_808_000, 1_812_001)),
        key=lambda entry: entry[1][1],
    )
    print(f"Local additive sweep: beta {feedback:.8f}, level {result[0]:.6f}, "
          f"growth {result[1]:.4%}")
    if args.enclose:
        lower, upper, splits = enclose_growth()
        print(f"Numerical continuous enclosure: [{lower:.6%}, {upper:.6%}] "
              f"with {splits} midpoint splits")


if __name__ == "__main__":
    main()

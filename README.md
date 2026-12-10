# EMTAD — how many assets you need, and where each one goes

Given a set of users on the ground with known demand, decides two things at once: the smallest
number of aerial assets that can serve all of them, and the 3D position of each. Built for aerial
networks, but the shape is general — a covering problem where coverage depends on geometry,
obstacles and a quality threshold rather than on simple distance.

## The problem

Deploying too many assets wastes money; too few leaves users unserved. The usual approach fixes the
count first and then optimizes positions, which means the count is a guess. And coverage is not a
circle on a map: whether a user is actually served depends on line of sight through buildings and on
the signal quality their service level needs.

## Approach

Two stages, run in sequence.

**Stage 1 — coverage geometry and minimum cover** (`dynamicps.py`). Each user gets a sphere whose
radius is the furthest an asset can sit and still deliver the signal quality that user's service
level requires, derived from transmit power, noise and carrier frequency. The search then finds
groups of users whose spheres intersect, working down from the full set to pairs, and picks the
smallest number of intersection regions that covers everyone. Each region becomes a candidate asset,
and the points inside it are its candidate positions.

**Stage 2 — position search** (`pso.py`). Within each region, 30 particles explore the candidate
points over 100 iterations. A point is kept when the urban line-of-sight probability exceeds 0.9 for
the required number of users. If nothing qualifies, the requirement relaxes one user at a time, up to
three without line of sight. Surviving points are ranked by line-of-sight count, then by mean
distance to users.

## Results

Evaluated across three scenario families: increasing service-quality requirements, increasing venue
size from 100 m to 500 m, and increasing user count from 20 to 60. Each deployment is then measured
for delivered throughput in ns-3.38, averaged over 30 runs per scenario.

Stage 1 is deterministic for a given scenario. Its runtime grows with the number of user groups it
tests, up to 2^N, so dense scenarios with tight coverage spheres can take hours. Stage 2 draws
particles without a fixed seed, so chosen positions vary between runs.

## Repository structure

| Folder / file | What it is |
|---|---|
| `dynamicps.py` | Stage 1 — coverage spheres, intersection regions, minimum cover |
| `pso.py` | Stage 2 — position search within each region |
| `run_all.sh` | Runs both stages across the scenario files, writing to `output/` |
| `scenarios/` | Scenario definitions: user positions, quality thresholds, radio and simulation settings |
| `figures/` | Scripts that draw the reported figures |
| `variants/` | Two alternative stage-1 implementations from development: a compact minimum-cover search and a vectorised, multiprocessing version |
| `ns-3_Evaluation/` | Throughput evaluation program, shared with [VTOPA](https://github.com/kamranshafafi/VTOPA) |

## Scenarios

| File | What it varies |
|---|---|
| `InputA0.json` | Small worked example, 4 users |
| `InputA1`–`InputA6` | Service-quality threshold, from 11 dB to 27 dB, 20 users in 100 m × 100 m |
| `InputB1`–`InputB4` | Venue size, 200 m to 500 m per side |
| `InputC1`–`InputC4` | User count, 30 to 60 in 100 m × 100 m |

## Running it

Requires Python 3.8+ with `numpy` and `matplotlib`, and ns-3.38 for the throughput evaluation.

```bash
bash run_all.sh InputA0     # one scenario, a few seconds
bash run_all.sh             # all scenarios
```

Either stage can be run on its own from the folder holding the scenario file:

```bash
python dynamicps.py InputA1.json                 # writes pso_InputA1.json and a plot
python pso.py InputA1.json pso_InputA1.json      # writes pso_results_InputA1.json and a plot
```

Throughput evaluation: copy `ns-3_Evaluation/` into `ns-3-dev/scratch/uav-dynamicandvision-positioning/`,
then build and run. Each call repeats the simulation 30 times. A deployment with K assets is run once
per asset, using the positions from `pso_results_<scenario>.json`.

## Stack

Python, NumPy, matplotlib, ns-3.38, C++.

## Reference

The method is published, peer-reviewed, in the *2025 IEEE Virtual Conference on Communications*
([DOI](https://doi.org/10.1109/VCC67261.2025.11351234)).

## License

MIT — see [LICENSE](LICENSE).

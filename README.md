# EMTAD: Efficient Multi-UAV Traffic-Aware Deployment

Code, scenario files, and figure scripts for the paper

> K. Shafafi, A. A. Abdellatif, M. Ricardo, and R. Campos, "Joint Optimization of Multi-UAV Deployment
> and 3D Positioning in Traffic-Aware Aerial Networks," in *2025 IEEE Virtual Conference on
> Communications (VCC)*, 2025, pp. 1–6, doi: [10.1109/VCC67261.2025.11351234](https://doi.org/10.1109/VCC67261.2025.11351234).

It is also Chapter 5 of the Ph.D. thesis of K. Shafafi (University of Porto). Release `v1.0` is the version cited in the thesis.

EMTAD decides how many UAVs are needed to serve a set of ground UEs and where to place each UAV in 3D.
It works in two stages:

1. **Coverage-sphere intersection** (`dynamicps.py`). Each UE gets a sphere whose radius is the largest
   UAV–UE distance that still gives the SNR its MCS needs (free-space model, Tx power, noise power,
   and carrier frequency from the scenario file). The script searches the groups of UEs whose spheres
   intersect, from the full set down to pairs, and picks the smallest number of intersection areas that
   covers every UE. Each area is a candidate UAV, and its points are the candidate UAV positions.
2. **Particle search for the UAV positions** (`pso.py`). Within each area, 30 particles visit the
   candidate points for 100 iterations. A point is kept when the urban LoS probability
   (c1 = 9.6, c2 = 0.28) exceeds 0.9 for the required number of UEs. If no point qualifies, the
   requirement is relaxed one UE at a time, up to three NLoS UEs. The kept points are ranked by LoS
   count, then by mean distance to the UEs.

## Contents

| Folder / file | What it is |
|---|---|
| `dynamicps.py` | Stage 1: coverage spheres, intersection areas, smallest set of areas that covers all UEs |
| `pso.py` | Stage 2: UAV position within each area |
| `run_all.sh` | Runs both stages on the scenario files, writes to `output/` |
| `scenarios/` | Scenario files (UE positions, SNR threshold, Wi-Fi and ns-3 settings) |
| `figures/` | Scripts that draw the paper figures from the values reported in the paper, and the figures |
| `variants/` | Two other versions of stage 1 from development: `dynamicps1.py` (compact minimum-cover search), `dynamicps2.py` (vectorized, multiprocessing) |
| `ns-3_Evaluation/` | ns-3 program for the throughput evaluation (shared with [VTOPA](https://github.com/kamranshafafi/VTOPA)) |

## Scenarios

| File | Paper scenario |
|---|---|
| `InputA0.json` | Small example: 4 UEs |
| `InputA1.json` … `InputA6.json` | Scenario A: 20 UEs in 100 m × 100 m, MCS 0 to 5 (SNR thresholds 11, 14, 18, 20, 24, 27 dB) |
| `InputB4.json`, `InputB3.json`, `InputB2.json`, `InputB1.json` | Scenario B: 20 UEs, MCS 0, venues of 200, 300, 400, 500 m side (100 m is `InputA1.json`) |
| `InputC1.json` … `InputC4.json` | Scenario C: 30, 40, 50, 60 UEs, MCS 0, 100 m × 100 m (20 UEs is `InputA1.json`) |

The positioning uses the `SNR` field of each UE. The `DataRate`, `channelBW`, and other `configSim`
fields configure the ns-3 run.

## Requirements

- Python 3.8+, `numpy`, `matplotlib` (`pip install -r requirements.txt`)
- ns-3.38 for the throughput evaluation (see `ns-3_Evaluation/`)

## Running

```bash
bash run_all.sh InputA0            # one scenario (a few seconds)
bash run_all.sh                    # all scenarios
```

`dynamicps.py` and `pso.py` can also be run by hand from the folder that holds the scenario file:

```bash
python dynamicps.py InputA1.json                    # writes pso_InputA1.json, plot_InputA1.png
python pso.py InputA1.json pso_InputA1.json         # writes pso_results_InputA1.json and a plot
```

Stage 1 is deterministic. Its run time grows with the number of UE groups it tests (up to 2^N),
so scenarios with many UEs or small spheres can take hours. Stage 2 draws particles with Python's
`random` module, which is not seeded, so the chosen positions can differ between runs.

## Figures

```bash
cd figures
python fig2.py; python fig2.1.py    # Scenario A: number of UAVs; average throughput
python fig3.py; python fig3.1.py    # Scenario B
python fig4.py; python fig4.1.py    # Scenario C
```

The scripts hold the values reported in the paper. The throughput values are means over 30 ns-3 runs
per scenario.

## ns-3 evaluation

`ns-3_Evaluation/` holds the ns-3.38 program (`newsim.cc`, `simconf.cc/.h`, `simlogs.cc/.h`) and an
example `input.json`. The program simulates one UAV and its UEs per run, so a deployment with K UAVs
is run once per UAV, with the UAV position from `pso_results_<scenario>.json` and the UEs of its area.
Copy the folder to `ns-3-dev/scratch/uav-dynamicandvision-positioning/` (the program reads
`input.json` from there), then from `ns-3-dev/`:

```bash
./ns3 configure --build-profile=optimized
./ns3 build
./ns3 run uav-dynamicandvision-positioning
```

Each call repeats the simulation 30 times (runs 1 to 30, seed 10 + run).

## Citation

```bibtex
@inproceedings{shafafi2025emtad,
  author    = {Shafafi, Kamran and Abdellatif, Alaa Awad and Ricardo, Manuel and Campos, Rui},
  booktitle = {2025 IEEE Virtual Conference on Communications (VCC)},
  title     = {Joint Optimization of Multi-UAV Deployment and 3D Positioning in Traffic-Aware Aerial Networks},
  year      = {2025},
  pages     = {1-6},
  doi       = {10.1109/VCC67261.2025.11351234}
}
```

## License

MIT, see [LICENSE](LICENSE).

## Contact

Kamran Shafafi, kamran.shafafi@inesctec.pt

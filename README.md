# Alejandría WINDING REPAIR v0.4
**Fast, mask-safe winding repair for the Vesuvius surface workflow**

José Castillejo / Proyecto Alejandría · 31 December 2026

This contribution accelerates [Connor's LayerSlip](https://github.com/cwklurks/layerslip) (MIT, commit `6f5949a5840dc40dff095297d4aafdab38037bed`), a tool for repairing traces that jump onto adjacent sheets (see [Villa issue #3076](https://github.com/ScrollPrize/villa/issues/3076)). It is not a new winding-identification algorithm.

## Implementation
- [Exact sampler patch](0001-exact-sampler.patch), 14 added source lines, preserves original trilinear arithmetic, boundaries, missing-chunk and cache semantics; default.
- [Optional solver patch](0002-opt-in-solver.patch), preconditioned sparse iterative solve with strict residual check and direct LU fallback. Opt-in via `--experimental-solver`; original sparse solver remains default.
- [Review instructions](PATCHES.md), [offline tests](test_patch.py), [test results](patch-test-results.json).
- Separate Villa TIFXYZ interchange adapter preserves explicit validity masks and exports standard coordinates/maps for the unmodified official VC3D renderer. Code, original notices, raw-data acquisition manifests and reproduction scripts included in the [complete reproducibility archive](Winding-Repair-v0.4-reproducibility.zip).

## Full local workflow on three large selected meshes
Both patches enabled for the comparison, versus untouched LayerSlip. From TIFXYZ input through repair, disk write, and entire selected-grid rendering with official VC3D 583a11a. Fixed input selections from v0.3, ABBA paired runs, warmed compiler, fresh per-process data cache, CPU only, excludes acquisition. Raw CT L2, nine planes, linear rendering.

| Scan | Measured nodes | Baseline s | Patched s | Time reduction | Changed pixels |
|---|---:|---:|---:|---:|---:|
| PHerc0800 | 64,493 | 31.148 | 15.565 | 50.03% | 0 / 2,677,140 |
| PHerc0500P2 | 101,108 | 37.345 | 35.082 | 6.06% | 1 / 2,985,984 |
| PHerc0814 | 123,142 | 58.213 | 52.144 | 10.42% | 7 / 2,985,984 |
| Total (sum of medians) | 288,743 | 126.706 | 102.791 | 18.87% | 8 / 8,649,108 |

Maximum grayscale difference: 1/255. All validity, known and warning masks unchanged and maximum mesh/residual-map differences below 0.01 native voxel (predeclared gate). Geometry area 8.815 cm²; not a claim of legible area. Full selected grid is not a full scroll. PHerc0800 is a full resampled segment; the other two are fixed geometry crops. Earlier v0.3 native L0 and L2 renderer comparisons in PHerc0211 and PHerc0500P2 matched all 5,959,629 *pairwise* values; those are not unique physical pixels. Controlled synthetic mask test preserved all 49 exclusions. 62,590 exact-query tests, five induced CG failures with direct fallback, four real CLI runs on a synthetic fixture passed. The exact default has not been claimed to achieve the optional solver's aggregate speedup.

[Full measured results](benchmark-results.json) · [Frozen validation plan](validation-plan.md) · [Environment](environment.txt)

![PHerc0800 comparison](PHerc0800-comparison.png)
![PHerc0500P2 comparison](PHerc0500P2-comparison.png)
![PHerc0814 comparison](PHerc0814-comparison.png)

## Reproduce / integrate
Apply the two separate diffs against the pinned LayerSlip checkout; patch 2 is optional. Example:
```bash
git apply --check /path/0001-exact-sampler.patch
git apply /path/0001-exact-sampler.patch
git apply --check /path/0002-opt-in-solver.patch
git apply /path/0002-opt-in-solver.patch
python fix_surface.py SURFACE NEW_OUTPUT --prediction PREDICTION
python fix_surface.py SURFACE NEW_EXPERIMENTAL_OUTPUT --prediction PREDICTION --experimental-solver
```
For the full data acquisition and rendering experiments, unpack [Winding-Repair-v0.4-reproducibility.zip](Winding-Repair-v0.4-reproducibility.zip) and follow its README. Source scans and predictions are downloaded separately from the authorized Vesuvius data bucket; source paths and SHA-256 manifests included. No raw volumes, meshes, binary or prediction maps redistributed. Original local paths in evidence text logs are redacted; numerical results unchanged. Code and patches retain original MIT notices.

## Limitations and credits
Speed/equivalence evidence only, not verified physical winding identity, new letters or improved ink detection. Two repeats per mode; no universal speedup, no external adoption or upstream merge claimed. The 3 samples were previously used for v0.3 validation, not new independent scan-level validation. V0.4 is a new end-to-end CLI/official-render measurement on the same frozen inputs. Credit Connor (LayerSlip), original MIT contributors to Villa/VC3D, and Vesuvius Challenge CT Scans of Herculaneum Papyri. Figures are derived from public raw CT, CC BY-NC 4.0; no generative imagery. New code [MIT](LICENSE); [upstream MIT](UPSTREAM-LICENSE.txt) and [data license](DATA-LICENSE.txt). José Castillejo directed objectives and decisions; AI assisted code, testing and documentation. No claim of manual programming by José.

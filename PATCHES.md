# WINDING REPAIR: small upstream review patches

Prepared by José Castillejo / Proyecto Alejandría, with AI-assisted implementation and verification. Published review patches; not an upstream pull request. The existing independent LayerSlip repair algorithm and code belong to Connor; unchanged upstream copyright and MIT license are provided. No new geometric repair algorithm is claimed.

**Target:** [Connor's LayerSlip](https://github.com/cwklurks/layerslip), pinned commit `6f5949a5840dc40dff095297d4aafdab38037bed` (see [Villa issue 3076](https://github.com/ScrollPrize/villa/issues/3076)). It is not a patch to the official Villa repository. The separate v0.3 official Villa TIFXYZ import/export adapter and VC3D renderer-validation artifacts remain separate from this small code review.

## Two independently reviewable changes

1. `0001-exact-sampler.patch` — only 14 added source lines to `layerslip/volume.py`. If all eight trilinear corners lie in one already loaded real chunk, reuse the chunk's slot and local coordinates. Preserve the baseline corner traversal, arithmetic, clamping fallback, missing-request order and LRU semantics. No new flags or dependency.
2. `0002-opt-in-solver.patch` — an optional experiment, **not enabled by default**. Separate solver module reuses a strictly converged preconditioned CG solve, with direct sparse LU fallback on iterative failure or residual threshold, preserving the previous v0.2 experimental arithmetic. Passes solver callable through `measure` and `follow`, rather than changing globals. The report marks the experimental solver only when chosen. This variant is numerical approximation and not claimed bit-exact for arbitrary real surfaces.

The first patch is recommended as a minimal review. The second remains an explicitly optional follow-up.

## Apply and use

In an independent fresh checkout of the pinned LayerSlip commit, with its documented dependencies:

```bash
git apply --check /path/0001-exact-sampler.patch
git apply /path/0001-exact-sampler.patch
git apply --check /path/0002-opt-in-solver.patch
git apply /path/0002-opt-in-solver.patch    # optional

python fix_surface.py SURFACE NEW_OUTPUT --prediction PREDICTION
python fix_surface.py SURFACE NEW_EXPERIMENTAL_OUTPUT --prediction PREDICTION --experimental-solver
```

The optional flag is available only if patch 2 is applied. As with original upstream, input/output/prediction must match geometry, scale, and coordinate system. Never reuse output paths. For Villa's optional masks/annotations, use and evaluate the separate TIFXYZ adapter; patch 1/2 intentionally do not alter file interoperability semantics.

## Reproduce the offline tests

Use a fresh directory with this package; install upstream's dependencies or the exact environment captured in the v0.3 lab requirements, plus standard patch tooling. Copy the pinned original source as `pristine/`, plus two fresh copies `exact/` and `applied/`. Verify `pristine-source.sha256`. Apply patch 1 in exact and both patches in applied. The source checkout is not distributed in this small patch archive, just the upstream MIT license, diffs, and checksums.

```bash
(cd exact && patch -p1 < ../0001-exact-sampler.patch)
(cd applied && patch -p1 < ../0001-exact-sampler.patch && patch -p1 < ../0002-opt-in-solver.patch)
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
export NUMBA_CACHE_DIR="$PWD/cache-kernel"
python test_patch.py > patch-test-results.json
```

Use a fresh test directory on each run. Separate Numba cache directories avoid module aliasing between direct-import unit checks and the actual CLI (initial test encountered a module-import cache conflict, resolved by independent cache directories). Timings are not a benchmark because each CLI compiles/caches its own Numba kernels.

## Verified results

- GNU patch dry-run/application and git apply --check succeed against untouched pinned base; resulting applied tree matches the intended source.
- 62,590 exact-kernel queries across loaded, missing, clamped, tiny and partial-edge chunks: exact values, missing requests, slot state and LRU state all match upstream. Cache-exhaustion control preserves identical error message.
- Synthetic weighted 40-node graph: experimental solver maximum error vs reference 4.6574e-14. Forced five iterative failures to exercise LU fallback: exact baseline equality in both solver output arrays.
- Real `fix_surface.py` entry point invoked four ways on a generated local synthetic Zarr and TIFXYZ fixture: untouched upstream, exact patch only, both patches default, both patches with experimental flag. Each has 144 measured nodes, share_known=1.0, share_slipped=0.5209, share_not_brought_back=0.5061. All nine TIFF coordinate/diagnostic arrays match baseline bit-for-bit in all three candidate modes. Opt-in report marks solver; default report retains original field semantics.
- Synthetic fixture demonstrates deterministic arithmetic/entrypoint integration, not evidence that real papyri are repaired or read correctly. New large-surface tests and native CT rendering from the distinct v0.3/v0.4 experiment packages must be evaluated separately. No speed or prize claim from the synthetic tests. No publication or upstream acceptance.

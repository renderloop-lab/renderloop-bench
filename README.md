# renderloop-bench

Benchmark specifications and deterministic trace evaluator for long-horizon autonomous 3D synthesis, rendering, and closed-loop visual repair.

Part of [RenderLoop Lab](https://renderloop-lab.github.io/).

## Included Benchmark Tasks

| Task ID | Category | Focus |
| :--- | :--- | :--- |
| `rlb_001_camera_frustum_framing` | `spatial_continuity` | Repair subject framing while preserving cross-shot camera invariance |
| `rlb_002_cut_boundary_frame_lock` | `temporal_integrity` | Enforce integer-frame timeline lock and eliminate boundary flash frames |
| `rlb_003_overlay_collision_resolution` | `layout_convergence` | Resolve competing safe-area & HUD overlap bounds across aspect ratios |
| `rlb_004_cyclic_lighting_regression` | `long_horizon_repair` | Converge multi-pass shader/matte lighting without cyclic oscillation |

## Usage

```bash
# List tasks
python -m renderloop_bench.runner --list

# Validate task specification schemas
python -m renderloop_bench.runner --validate

# Run test suite
python -m unittest discover -s tests -v
```

## License

MIT

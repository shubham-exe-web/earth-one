# Independent Multi-Epoch Reference Masks (Pending Annotation)

Place independently interpreted, prediction-blind reference masks here before running `scripts/evaluate_track_accuracy.py`:

- Expected raster coding on the exact `EPSG:32642` `1536 x 1536` (`10.0 m`) grid defined in `../grid.json`:
  - `1` = Flood
  - `0` = Non-flood
  - `255` = Unobservable / NoData (cloud, shadow, radar layover, missing imagery, unanalysed)
- Two independent annotators must prepare masks without seeing:
  1. Earth One predicted flood masks (`prediction.npz` / `tri_state`),
  2. Earth One track polygons or lineage (`prediction_tracks.geojson` / `track_lineage.json`),
  3. CEMS delineation vectors (`EMSR629` shapefiles), or
  4. Each other's annotations.
- Annotators receive only the original imagery, permitted terrain/context layers, the `grid.json` study boundary, and a shared interpretation guide.
- Adjudication and inter-annotator agreement (`inter_annotator_kappa`) may begin **only after both independent annotations are frozen**.
- Do **not** use Roth et al. (2023) or DLR ZKI Sentinel-1 prediction products as ground truth.
- **Parameter Calibration Governance:** Tracking association weights (`w_iou`, `w_dist`, `w_area`, `iou_threshold`, `max_centroid_distance_m`) must be calibrated on a separate development flood event and frozen prior to evaluating Pakistan 2022 if Pakistan 2022 is reported as held-out tracking validation.

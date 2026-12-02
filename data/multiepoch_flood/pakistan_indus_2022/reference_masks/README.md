# Independent Multi-Epoch Reference Masks (Pending Annotation)

Place independently interpreted, prediction-blind reference masks here before running `scripts/evaluate_track_accuracy.py`:

- Expected raster coding on the exact `EPSG:32642` `1536 x 1536` (`10.0 m`) grid defined in `../grid.json`:
  - `1` = Flood
  - `0` = Non-flood
  - `255` = Unobservable / NoData (cloud, shadow, radar layover, missing imagery, unanalysed)
- Two independent annotators must prepare masks without seeing Earth One predictions, with adjudication and inter-annotator agreement recorded.
- Do **not** use Roth et al. (2023) or DLR ZKI Sentinel-1 prediction products as ground truth.
- **Parameter Calibration Governance:** Tracking association weights (`w_iou`, `w_dist`, `w_area`, `iou_threshold`, `max_centroid_distance_m`) must be calibrated on a separate development flood event and frozen prior to evaluating Pakistan 2022 if Pakistan 2022 is reported as held-out tracking validation.

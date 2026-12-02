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
- **Pre-Adjudication Agreement Protocol:**
  1. Annotator 1 and Annotator 2 independently complete and freeze their masks (`annotator_1_mask`, `annotator_2_mask`).
  2. Calculate and record `inter_annotator_kappa` (Cohen's kappa over pixels where both annotators label `{0, 1}`, excluding `255`) **before** any adjudication.
  3. Preserve both original frozen masks unchanged.
  4. Conduct adjudication on disagreements and save the separate final `reference_mask.npz` (`adjudicated_mask`).
- Do **not** use Roth et al. (2023) or DLR ZKI Sentinel-1 prediction products as ground truth.
- **Parameter Calibration Governance:** Tracking association weights (`w_iou`, `w_dist`, `w_area`, `iou_threshold`, `max_centroid_distance_m`) must be calibrated on a separate development flood event and frozen prior to evaluating Pakistan 2022 if Pakistan 2022 is reported as held-out tracking validation.

## Inventory Data Dictionary (`reference_inventory.csv`)
- `provider_product_id`: Official provider scene/product identifier (e.g., STAC item ID, Airbus SPOT ID, JAXA frame ID `44530/0450`).
- `local_image_filename`: Local path/filename of the downloaded source image file used for annotation.
- `image_sha256`: Cryptographic SHA-256 digest of `local_image_filename`.
- `processing_level`: Sensor processing level (`L2A`, `L2SP`, `L2.1`, `L4`, etc.).
- `data_license`: Upstream data license and permitted research use.
- `TBD`: Required metadata/artifact not yet obtained or verified.
- `NA`: Not applicable for this row/status (e.g., rejected or external-benchmark-only rows).

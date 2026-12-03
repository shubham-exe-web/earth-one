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
- **Temporal Alignment Safeguard:** Record each source image's exact UTC acquisition timestamp (`acq_datetime_utc`) and its signed offset in hours from the corresponding Sentinel-1 epoch (`s1_offset_hours`) in `reference_inventory.csv`. Never treat an image acquired on a different date as same-day evidence.
- **Pre-Adjudication Agreement Protocol:**
  1. Annotator 1 and Annotator 2 independently complete and freeze their masks (`annotator_1_mask`, `annotator_2_mask`).
  2. Calculate and record `inter_annotator_kappa` (Cohen's kappa over pixels where both annotators label `{0, 1}`, excluding `255` NoData) **before** any adjudication, together with the full `2 × 2` inter-annotator confusion matrix `(a, b; c, d)` (Annotator 1 as rows, Annotator 2 as columns, ordered `[Flood, Non-flood]`) and symmetric class-specific agreement: `P_flood = 2a / (2a + b + c)` and `P_non-flood = 2d / (2d + b + c)` (where `a` = both flood, `b` = A1 flood / A2 non-flood, `c` = A1 non-flood / A2 flood, `d` = both non-flood), reporting either metric as `NA` whenever its denominator is zero.
  3. Preserve both original frozen masks unchanged.
  4. Conduct adjudication on disagreements and save the separate final `reference_mask.npz` (`adjudicated_mask`).
  5. Keep the CEMS `EMSR629` vector strictly outside the reference-label workflow (external comparison only).

## Independent Object Delineation and Cross-Epoch Reference Lineage
Pixel-level `reference_mask.npz` alone only supports pixel accuracy and per-epoch object-detection counts. Evaluating temporal track identity (`track_precision`, `track_recall`, `IDF1`, `id_switches`, `fragmentation_rate`, `merge_rate`) requires two additional independently prepared files:
1. **`<date>/reference_objects.geojson` (for every epoch):**
   - Must declare explicit `EPSG:32642` CRS matching `../grid.json`.
   - Annotators delineate and assign unique `object_id` values to hydrologically distinct floodwater bodies directly from the original imagery (without seeing Earth One predictions or `prediction_tracks.geojson`).
2. **`reference_lineage.json`:**
   - Annotators independently link `object_id`s across epochs into named reference tracks (`tracks: {REF_ID: {history: [{date, polygon_id}]}}`) and record true hydrological splits/merges (`lineage_edges: [{date, type, parent, child}]`) based on visual continuity and basin connectivity, without consulting `track_lineage.json`.
   - **Required ID contract:** Every `history[].polygon_id` in `reference_lineage.json` **must equal** the exact `properties.object_id` of the corresponding feature in `<date>/reference_objects.geojson` on that `date`.
   - **`reappear` gap observability:** A `reappear` edge (`parent == child`) represents re-detection after a temporal gap and **must** record `gap_status` in `{"observable_absence", "unobservable", "unknown"}`. Only `observable_absence` (where intervening imagery confirms the water body was absent rather than cloud-covered or unobservable) supports a claim of physical disappearance and subsequent reappearance.
   - **Structural vs. hydrological validation:** `scripts/evaluate_track_accuracy.py` verifies structural and chronological lineage consistency (1-to-1 completeness, valid edge types, non-self-referential `split`/`merge` with `>= 2` branches/sources at adjacent epochs, and `reappear` gap semantics); whether a water body genuinely split or merged remains an independent hydrological interpretation by the annotators.

## Two-Annotator-to-Final Directory Handoff
- `annotator_1/<date>/{reference_mask.npz, reference_objects.geojson}` and `annotator_1/reference_lineage.json` (frozen unchanged before agreement/adjudication)
- `annotator_2/<date>/{reference_mask.npz, reference_objects.geojson}` and `annotator_2/reference_lineage.json` (frozen unchanged before agreement/adjudication)
- **Final adjudicated evaluator inputs:** `<date>/reference_mask.npz`, `<date>/reference_objects.geojson`, and `reference_lineage.json` (directly under `reference_masks/`).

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

## Staged Reference Imagery Resolution & Resampling Notes
- **Sentinel-2 L2A (`reference_imagery/2022-08-30/`, `2022-09-11/`, `2022-09-23/`):** `B04`, `B03`, `B08` are native `10 m` and `B11` is native `20 m` (all continuous reflectance bands resampled bilinearly onto the `10 m` `EPSG:32642` grid); `SCL` is native `20 m` (resampled via nearest-neighbor), with clear fraction computed over `SCL ∈ {4, 5, 6}`.
- **Landsat-8 C2 L2SP (`reference_imagery/2022-09-23/LC08_...tif`):** Native `30 m` surface reflectance (`SR_B4`, `SR_B3`, `SR_B5`, `SR_B6`) resampled bilinearly onto the `10 m` analysis grid (not native `10 m` imagery); `QA_PIXEL` (`30 m`, resampled via nearest-neighbor) checks bits `0–5` (`fill`, `dilated cloud`, `cirrus`, `cloud`, `cloud shadow`, `snow`) == `0`. Both E4 scenes (`-43.48 h`, `+52.51 h`) remain `supplementary_outside_43h_window`.

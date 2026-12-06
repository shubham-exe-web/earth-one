from __future__ import annotations

"""Forest Disturbance Module 4: Spatio-Temporal Event Tracking & Lifecycle State Machine.

Tracks spatial forest disturbance objects across time steps, linking overlapping events,
monitoring spatial expansion or stabilization, and managing lifecycle state transitions.
"""

from dataclasses import dataclass, field
import numpy as np

from .ontology import DisturbanceLifecycleState
from .events import ForestEventRecord, ForestSegmentationResult


@dataclass
class TrackedForestEvent:
    """Continuously tracked forest disturbance event across multiple timesteps."""
    track_id: str
    current_state: str
    first_detected_epoch: str
    last_updated_epoch: str
    timesteps_active: int
    history: list[ForestEventRecord] = field(default_factory=list)

    @property
    def latest_record(self) -> ForestEventRecord:
        return self.history[-1]

    @property
    def total_area_ha(self) -> float:
        return self.latest_record.area_expected_ha


class ForestEventTracker:
    """Tracks spatio-temporal forest disturbance objects over sequential observation cycles."""

    def __init__(self, iou_match_threshold: float = 0.15):
        self.iou_match_threshold = iou_match_threshold
        self.active_tracks: dict[str, TrackedForestEvent] = {}
        self.closed_tracks: dict[str, TrackedForestEvent] = {}
        self._next_track_num = 1

    def update(
        self,
        segmentation: ForestSegmentationResult,
        epoch_timestamp: str,
    ) -> list[TrackedForestEvent]:
        """Ingest a new segmentation timestep and update tracking trajectories."""
        matched_track_ids = set()
        current_events = segmentation.events
        updated_tracks: list[TrackedForestEvent] = []

        for event in current_events:
            best_track = None
            best_iou = 0.0

            # Match with existing active tracks
            for track_id, track in self.active_tracks.items():
                prev_event = track.latest_record
                # Compute bounding box IoU
                iou = self._compute_bbox_iou(event.bounding_box, prev_event.bounding_box)
                if iou > self.iou_match_threshold and iou > best_iou:
                    best_iou = iou
                    best_track = track

            if best_track is not None:
                # Existing track updated
                track_id = best_track.track_id
                matched_track_ids.add(track_id)
                prev_area = best_track.latest_record.area_expected_ha
                curr_area = event.area_expected_ha

                # Lifecycle state progression
                if curr_area > prev_area * 1.15:
                    new_state = DisturbanceLifecycleState.EXPANDING.value
                else:
                    new_state = DisturbanceLifecycleState.STABILIZED.value

                best_track.current_state = new_state
                best_track.last_updated_epoch = epoch_timestamp
                best_track.timesteps_active += 1
                best_track.history.append(event)
                updated_tracks.append(best_track)
            else:
                # New track initiated
                track_id = f"TRACK-FO-{self._next_track_num:04d}"
                self._next_track_num += 1
                new_track = TrackedForestEvent(
                    track_id=track_id,
                    current_state=DisturbanceLifecycleState.EMERGING.value,
                    first_detected_epoch=epoch_timestamp,
                    last_updated_epoch=epoch_timestamp,
                    timesteps_active=1,
                    history=[event],
                )
                self.active_tracks[track_id] = new_track
                matched_track_ids.add(track_id)
                updated_tracks.append(new_track)

        # Transition unmatched active tracks towards CLOSED
        for track_id, track in list(self.active_tracks.items()):
            if track_id not in matched_track_ids:
                track.current_state = DisturbanceLifecycleState.CLOSED.value
                self.closed_tracks[track_id] = track
                del self.active_tracks[track_id]

        return updated_tracks

    @staticmethod
    def _compute_bbox_iou(
        box1: tuple[int, int, int, int],
        box2: tuple[int, int, int, int],
    ) -> float:
        """Compute Intersection over Union between two (min_r, min_c, max_r, max_c) bounding boxes."""
        r1_min, c1_min, r1_max, c1_max = box1
        r2_min, c2_min, r2_max, c2_max = box2

        inter_r_min = max(r1_min, r2_min)
        inter_c_min = max(c1_min, c2_min)
        inter_r_max = min(r1_max, r2_max)
        inter_c_max = min(c1_max, c2_max)

        if inter_r_max < inter_r_min or inter_c_max < inter_c_min:
            return 0.0

        inter_area = (inter_r_max - inter_r_min + 1) * (inter_c_max - inter_c_min + 1)
        area1 = (r1_max - r1_min + 1) * (c1_max - c1_min + 1)
        area2 = (r2_max - r2_min + 1) * (c2_max - c2_min + 1)

        union_area = area1 + area2 - inter_area
        return float(inter_area / union_area) if union_area > 0 else 0.0

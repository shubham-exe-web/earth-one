"""Earth One Forest: Autonomous Multimodal Forest Disturbance and Deforestation Intelligence (Module 4)."""

from .ontology import (
    ForestDisturbanceClass,
    TriStateForestLabel,
    DisturbanceLifecycleState,
    DisturbanceAttributionTag,
    ForestRegimeType,
)
from .config import (
    ForestConfig,
    ForestModalityWeights,
    ObservabilityWeights,
    DEFAULT_FOREST_CONFIG,
)
from .observability import (
    ForestObservabilityResult,
    evaluate_forest_observability,
)
from .baseline import (
    ForestBaselineResult,
    build_forest_baseline,
    fit_harmonic_phenology,
    predict_harmonic_baseline,
    verify_target_period_exclusion,
)
from .features import (
    ForestFeatureStack,
    extract_forest_features,
)
from .fusion import (
    ForestFusionResult,
    TriStateForestDecision,
    fuse_forest_evidence,
    bounded_sigmoid_evidence,
)
from .persistence import (
    ForestPersistenceResult,
    evaluate_temporal_persistence,
)
from .attribution import (
    DisturbanceAttributionResult,
    attribute_forest_disturbance,
)
from .events import (
    ForestEventRecord,
    ForestSegmentationResult,
    extract_forest_events,
)
from .tracking import (
    TrackedForestEvent,
    ForestEventTracker,
)
from .alerting import (
    AlertSeverity,
    AlertAction,
    ForestAlertPayload,
    ForestAlertDispatcher,
)
from .validation_hierarchy import (
    TierAResult,
    TierBResult,
    TierCResult,
    ValidationHierarchyReport,
    evaluate_tier_a_structural,
    evaluate_tier_b_operational,
    evaluate_tier_c_impacts,
)
from .pipeline import (
    ForestPipeline,
    ForestPipelineResult,
)
from .fault_injection import (
    FaultType,
    FaultInjectionResult,
    run_fault_scenario,
)
from .replay import (
    OperationalReplaySummary,
    ReplayStepResult,
    run_operational_replay,
)
from .pilots import (
    ForestPilotActivation,
    generate_pilot_activation,
    PILOT_REGISTRY,
)
from .ablation import (
    ForestAblationMode,
    AblationRunResult,
    evaluate_ablation_mode,
    run_full_ablation_suite,
)
from .cross_module import (
    CrossModuleLedgerEntry,
    CrossModuleSynthesisReport,
    compute_cross_module_synthesis,
)
from .benchmark_runner import (
    run_paper4_1_experiments,
)
from .reference_governance import (
    ForestReferenceRole,
    ForestReferenceTarget,
    ReferenceGovernanceAudit,
    OFFICIAL_FOREST_REFERENCES,
    audit_reference_governance,
)
from .real_data_spec import (
    ForestAOISpec,
    REAL_FOREST_AOIS,
    build_stac_search_payload,
)
from .real_reference_ingest import (
    IngestedReferencePackage,
    rasterize_reference_geometries,
    ingest_external_reference,
)
from .real_evaluation import (
    LayerBRealEvaluationResult,
    evaluate_layer_b_concordance,
)
from .global_ecozones import (
    FAOForestEcozone,
    ContinentalRegion,
    GLOBAL_ECOZONE_PROFILES,
    GLOBAL_HOTSPOT_LANDSCAPES,
)
from .global_assessment import (
    ContinentalForestLedger,
    EcozoneForestLedger,
    GlobalForestAssessmentResult,
    execute_planetary_forest_assessment,
)
from .global_runner import (
    run_global_assessment_pipeline,
)

__version__ = "0.2.0-global-alpha"

"""Versioned browser payloads: Python authority, validation and generated TS types.

These are presentation projections, not replacements for scientific record schemas.
Additional source fields survive projection; only declared browser fields are required.
"""

from __future__ import annotations

import argparse
import json
import types
from pathlib import Path
from typing import (
    Literal,
    NotRequired,
    TypedDict,
    cast,
    get_args,
    get_origin,
    get_type_hints,
    is_typeddict,
)

from ..errors import MedicalError
from ..types import Document

VisualRole = Literal["input", "helpers", "answer"]
TaskTab = Literal["overview", "requirements", "examples", "sources"]
BrowseView = Literal["capability", "repository"]
ResearchLane = Literal["tasks", "supporting", "all"]
BriefField = Literal[
    "goal",
    "value",
    "raw",
    "helpers",
    "output",
    "challenge",
    "spec",
    "tools",
    "score",
    "reference",
    "families",
    "gap",
    "case_note",
]


class StoryBeat(TypedDict):
    id: str
    duration: float
    caption: str
    narration: str
    visual: str
    context: tuple[float, float]
    route: tuple[float, float]
    ribbon: tuple[float, float]
    cursor: tuple[float, float]
    unfold: tuple[float, float]
    output: tuple[float, float]
    startFrame: int
    endFrame: int


class RouteStoryPlan(TypedDict):
    schema: Literal[1]
    id: str
    title: str
    locale: Literal["en"]
    purpose: str
    recipe: Literal["route-unfold-v1"]
    asset_pack: Literal["tb3-route-kit-v1"]
    fps: int
    reference_policy: Literal["no-reference-assets"]
    source_class: Literal["procedural-teaching"]
    durationFrames: int
    source_sha256: str
    asset_manifest_sha256: str
    dependencies: dict[str, str]
    scope: str
    beats: list[StoryBeat]


class ExplainerNotice(TypedDict):
    label: str
    text: str
    url: str
    link_label: str


class NativeTraceBeat(TypedDict):
    id: str
    scene: Literal[
        "input",
        "search",
        "bounds",
        "coarse",
        "threshold",
        "contacts",
        "output",
        "reference",
        "projection",
        "levels",
        "centres",
        "focus",
        "measurement",
        "route",
        "cpr",
    ]
    frames: int
    caption: str
    narration: str
    visual: str
    state: str | None
    trace_steps: list[int]
    reference: bool
    startFrame: int
    endFrame: int


class NativeTracePlan(TypedDict):
    schema: Literal[2]
    id: str
    title: str
    locale: Literal["en"]
    purpose: str
    scope: str
    recipe: Literal["native-trace-v1"]
    asset_pack: str
    manifest: str
    fps: int
    reference_policy: Literal["reader-reference-reveal"]
    source_class: Literal["source-derived-teaching"]
    source_locators: list[str]
    durationFrames: int
    source_sha256: str
    asset_manifest_sha256: str
    dependencies: dict[str, str]
    beats: list[NativeTraceBeat]


class NativeTraceAction(TypedDict):
    step: int
    timestamp: str | None
    calls: list[str]
    output: str


class NativeDeliveredImage(TypedDict):
    sha256: str
    step: int
    path: str
    src: str


class CtTraceInput(TypedDict):
    shape: list[int]
    affine: list[list[int | float]]
    spacing_mm: int | float
    preview_size: int
    preview_window_hu: list[int | float]
    preview_base64_gzip: str
    target: str
    target_silhouette: str
    slice_previews: list[str]


class CtTraceState(TypedDict):
    id: str
    trace_step: int
    pose: list[list[int | float]]
    image: str
    silhouette: str
    difference: str
    role: str


class CtTraceObserved(TypedDict):
    states: list[CtTraceState]
    trace: list[NativeTraceAction]
    elapsed_seconds: int | float
    steps_in_trace: int


class CtTraceReference(TypedDict):
    pose: list[list[int | float]]
    frozen_metrics: dict[str, int | float]
    state_diagnostics: dict[str, dict[str, int | float]]


class CtTracePayload(TypedDict):
    input: CtTraceInput
    observed: CtTraceObserved
    reference: CtTraceReference
    delivered_images: list[NativeDeliveredImage]
    licenses: list[str]


class MraTraceInput(TypedDict):
    shape: list[int]
    affine: list[list[int | float]]
    spacing: list[int | float]
    volume: str
    mask: str
    editable: str
    surface: str
    surface_vertices: int
    mip: str
    source_voxels: int
    global_components: int


class MraTraceState(TypedDict):
    threshold: int | float
    count: int
    indices: list[int]
    contacts: list[list[int]]


class MraTraceObserved(TypedDict):
    states: list[MraTraceState]
    seed: list[int]
    roi: list[list[int]]
    added: list[int]
    trace: list[NativeTraceAction]


class MraTraceBranch(TypedDict):
    label: int
    local_connection: bool
    centerline_length_mm: int | float
    centerline_coverage: int | float
    branch_recall: int | float


class MraTraceMetrics(TypedDict):
    outside_edit_changed_voxels: int
    collateral_deleted_mm3: int | float
    collateral_added_mm3: int | float
    far_added_mm3: int | float
    local_dice: int | float
    local_recall: int | float
    branches: list[MraTraceBranch]
    absent_branches: list[int]
    whole_mask_dice_diagnostic: int | float
    checks: dict[str, bool]
    reward: int


class MraTraceReference(TypedDict):
    residual: list[int]
    frozen: MraTraceMetrics
    initial: MraTraceMetrics


class MraTracePayload(TypedDict):
    input: MraTraceInput
    observed: MraTraceObserved
    reference: MraTraceReference
    delivered_images: list[NativeDeliveredImage]
    licenses: list[str]


class LandmarkTraceName(TypedDict):
    name: str
    definition: str


class LandmarkTracePoint(TypedDict):
    name: str
    status: Literal["observed", "out_of_fov", "absent", "uncertain"]
    ijk: list[int | float] | None


class LandmarkTraceInput(TypedDict):
    shape: list[int]
    affine: list[list[int | float]]
    spacing: list[int | float]
    preview_shape: list[int]
    preview_indices: list[list[int]]
    preview_window_hu: list[int | float]
    volume: str
    names: list[LandmarkTraceName]
    poster: str


class LandmarkTraceState(TypedDict):
    id: str
    trace_step: int
    label: str
    kind: Literal["region", "plane", "slab", "levels", "points", "saved"]
    bounds: list[list[int | float]] | None
    center_ijk: list[int | float] | None
    radius_mm: int | float | None
    axis: int | None
    levels: list[int]
    points: list[LandmarkTracePoint]
    delivered_step: int | None
    description: str


class LandmarkTraceObserved(TypedDict):
    states: list[LandmarkTraceState]
    points: list[LandmarkTracePoint]
    trace: list[NativeTraceAction]
    elapsed_seconds: int | float
    steps_in_trace: int
    evidence: str


class LandmarkTraceMetrics(TypedDict):
    contract_valid: bool
    reward: int | float
    counts: dict[str, int]
    hallucinated: dict[str, int]
    correct_rejections: dict[str, int]
    success_counts_mm: dict[str, int]
    errors_mm: dict[str, int | float]


class LandmarkTraceWrongLevel(TypedDict):
    claimed_name: str
    matched_name: str
    claimed_ijk: list[int | float]
    matched_ijk: list[int | float]
    separation_mm: int | float
    outside_name: str
    outside_ijk: list[int | float]


class LandmarkTraceReference(TypedDict):
    points: list[LandmarkTracePoint]
    frozen: LandmarkTraceMetrics
    wrong_level: LandmarkTraceWrongLevel


class LandmarkTracePayload(TypedDict):
    input: LandmarkTraceInput
    observed: LandmarkTraceObserved
    reference: LandmarkTraceReference
    delivered_images: list[NativeDeliveredImage]
    licenses: list[str]


class MriTraceInventory(TypedDict):
    visit: str
    id: str
    description: str
    shape: list[int]
    affine: list[list[int | float]]
    phase_count: int


class MriTraceSeries(TypedDict):
    id: str
    ordinal: int
    volume: str


class MriTraceVisit(TypedDict):
    id: str
    day: int
    shape: list[int]
    affine: list[list[int | float]]
    spacing: list[int | float]
    preview_shape: list[int]
    preview_indices: list[list[int]]
    preview_window: list[int | float]
    series: list[MriTraceSeries]
    poster: str


class MriTraceInput(TypedDict):
    visits: list[MriTraceVisit]
    inventory: list[MriTraceInventory]
    registered: Literal[False]


class MriTraceInspection(TypedDict):
    visit: str
    series_id: str
    axis: int | None
    levels: list[int]
    bounds: list[list[int | float]] | None
    center_ijk: list[int | float] | None


class MriTraceState(TypedDict):
    id: str
    trace_step: int
    label: str
    kind: Literal["inventory", "planes", "slab", "focus", "measurement", "saved"]
    views: list[MriTraceInspection]
    delivered_step: int | None
    description: str


class MriTraceMeasurement(TypedDict):
    visit: str
    series_id: str
    phase: int
    fraction: int | float
    bbox_min: list[int]
    bbox_max: list[int]
    spans_mm: list[int | float]
    diameter_mm: int | float
    reported_mm: int | float
    method: str


class MriTraceCitation(TypedDict):
    visit: str
    series_id: str
    phase: int
    ijk: list[int | float]
    description: str


class MriTraceForecast(TypedDict):
    direction: str
    confidence: int | float
    basis: str


class MriTraceObserved(TypedDict):
    states: list[MriTraceState]
    measurements: list[MriTraceMeasurement]
    citations: list[MriTraceCitation]
    summary: str
    impression: str
    forecast: MriTraceForecast
    evidence: str
    trace: list[NativeTraceAction]
    elapsed_seconds: int | float
    steps_in_trace: int


class MriTraceReference(TypedDict):
    contract_pass: bool
    reward: int | float
    clinical_accuracy: str
    ftv_cc: list[int | float]
    diameter_raw: list[int | float]
    diameter_unit: str
    pcr: int
    audit_diameters_mm: list[int | float]
    audit_change_percent: int | float
    forecast_baseline: str


class MriTracePayload(TypedDict):
    input: MriTraceInput
    observed: MriTraceObserved
    reference: MriTraceReference
    delivered_images: list[NativeDeliveredImage]
    licenses: list[str]


class CoronaryTraceInput(TypedDict):
    shape: list[int]
    affine: list[list[int | float]]
    spacing: list[int | float]
    preview_shape: list[int]
    preview_indices: list[list[int]]
    preview_window: list[int | float]
    volume: str
    detail_origin: list[int]
    detail_shape: list[int]
    detail_volume: str
    poster: str
    mask_indices: list[int]
    editable_indices: list[int]
    start_ras: list[int | float]
    end_ras: list[int | float]
    review_ras: list[int | float]


class CoronaryTraceState(TypedDict):
    id: str
    label: str
    kind: Literal["input", "planes", "alternatives", "route", "cpr", "mesh", "saved"]
    trace_step: int
    axis: int | None
    levels: list[int]
    bounds: list[list[int | float]] | None
    center_ijk: list[int | float] | None
    description: str
    delivered_step: int | None


class CoronaryTraceCpr(TypedDict):
    shape: list[int]
    angles_deg: list[int | float]
    offsets_mm: list[int | float]
    arc_mm: list[int | float]
    hu: str
    source_ras_mm: str


class CoronaryTraceMesh(TypedDict):
    vertex_count: int
    face_count: int
    vertices: str
    faces: str


class CoronaryTraceObserved(TypedDict):
    states: list[CoronaryTraceState]
    bridge_ijk: list[list[int | float]]
    added_indices: list[int]
    removed_indices: list[int]
    centerline_ras: list[list[int | float]]
    cpr: CoronaryTraceCpr
    mesh: CoronaryTraceMesh
    trace: list[NativeTraceAction]
    elapsed_seconds: int | float
    steps_in_trace: int
    evidence: str


class CoronaryTraceReference(TypedDict):
    reward: int | float
    stages: dict[str, bool]
    metrics: dict[str, int | float]
    corrected_arc_mm: list[int | float]
    correction_stages: dict[str, bool]
    correction_only_arc: bool
    limits: str


class CoronaryTracePayload(TypedDict):
    input: CoronaryTraceInput
    observed: CoronaryTraceObserved
    reference: CoronaryTraceReference
    delivered_images: list[NativeDeliveredImage]
    licenses: list[str]


class WsiTraceLevel(TypedDict):
    level: int
    size: list[int]
    downsample: float


class WsiTraceInput(TypedDict):
    size_level0: list[int]
    spacing_um: list[float]
    overview: str
    overview_size: list[int]
    overview_downsample: float
    pyramid: list[WsiTraceLevel]


class WsiTracePanel(TypedDict):
    id: str
    label: str
    delivery_sha256: str
    raster_bounds: list[float]
    bounds_level0: list[float]
    level: int
    read_step: int
    description: str


class WsiTraceState(TypedDict):
    id: str
    label: str
    trace_step: int
    delivered_step: int | None
    panel_ids: list[str]
    description: str


class WsiTracePoint(TypedDict):
    x: float
    y: float
    confidence: float


class WsiTraceRead(TypedDict):
    id: str
    step: int
    bounds_level0: list[float]
    level: int
    method: Literal["helper", "pyramid"]


class WsiTraceDelivery(TypedDict):
    sha256: str
    size: list[int]


class WsiTraceObserved(TypedDict):
    deliveries: list[WsiTraceDelivery]
    states: list[WsiTraceState]
    panels: list[WsiTracePanel]
    reads: list[WsiTraceRead]
    points: list[WsiTracePoint]
    answer_text: str
    trace: list[NativeTraceAction]
    elapsed_seconds: float
    steps_in_trace: int
    evidence: str


class WsiTracePolygon(TypedDict):
    id: str
    kind: Literal["tumor", "exclusion"]
    points: list[list[float]]


class WsiTraceReference(TypedDict):
    source_slide: str
    polygons: list[WsiTracePolygon]
    artifact_reward: float
    polygon_count: int
    group_count: int
    hit_groups: int
    submitted_points: int
    grouping_um: float
    limits: str


class WsiTracePayload(TypedDict):
    input: WsiTraceInput
    observed: WsiTraceObserved
    reference: WsiTraceReference
    delivered_images: list[NativeDeliveredImage]
    licenses: list[str]


class NativeTraceAsset(TypedDict):
    path: str
    sha256: str
    bytes: int
    role: str
    step: int | None


class NativeTraceBundle(TypedDict):
    id: str
    assets: list[NativeTraceAsset]


class NativeTraceSource(TypedDict):
    notice: ExplainerNotice


class NativeTraceViewBase(TypedDict):
    family: Literal["native-trace"]
    version: Literal[1]
    label: str
    source: NativeTraceSource
    availability: Literal["available", "missing-local-assets"]
    missing: list[str]
    coordinates: Literal["LPS-mm", "RAS-mm", "level0-px"]
    attempt: str
    saved_state: str
    bundle: NativeTraceBundle
    dependencies: dict[str, str]
    reference_boundary: str


class CtTraceView(NativeTraceViewBase):
    adapter: Literal["ct-pose"]
    payload: CtTracePayload | None


class MraTraceView(NativeTraceViewBase):
    adapter: Literal["mra-repair"]
    payload: MraTracePayload | None


class LandmarkTraceView(NativeTraceViewBase):
    adapter: Literal["ct-landmarks"]
    payload: LandmarkTracePayload | None


class MriTraceView(NativeTraceViewBase):
    adapter: Literal["longitudinal-mri"]
    payload: MriTracePayload | None


class CoronaryTraceView(NativeTraceViewBase):
    adapter: Literal["coronary-cpr"]
    payload: CoronaryTracePayload | None


class WsiTraceView(NativeTraceViewBase):
    adapter: Literal["whole-slide-search"]
    payload: WsiTracePayload | None


NativeTraceView = (
    CtTraceView | MraTraceView | LandmarkTraceView | MriTraceView | CoronaryTraceView | WsiTraceView
)
ExplainerView = NativeTraceView


class ExpansionPlan(TypedDict):
    schema: Literal[2]
    id: str
    title: str
    locale: Literal["en"]
    purpose: str
    scope: str
    asset_pack: str
    source_class: Literal["procedural-teaching", "source-derived-teaching", "symbolic-protocol"]
    reference_policy: Literal["no-reference-assets", "reader-reference-reveal"]
    fps: int
    source_locators: list[str]
    durationFrames: int
    source_sha256: str
    asset_manifest_sha256: str
    dependencies: dict[str, str]


class ExpansionBeat(TypedDict):
    id: str
    frames: int
    caption: str
    narration: str
    visual: str
    cut: Literal["continuous", "intentional-cut"]
    startFrame: int
    endFrame: int


class TopologyChannels(TypedDict):
    focus: tuple[float, float]
    trace: tuple[float, float]
    inventory: tuple[float, float]


class TopologyBeat(ExpansionBeat):
    channels: TopologyChannels


class TopologyPlan(ExpansionPlan):
    recipe: Literal["topology-v1"]
    operation: Literal["ordered-path", "edge-inventory"]
    beats: list[TopologyBeat]


class CorrespondenceChannels(TypedDict):
    transform: tuple[float, float]
    query: tuple[float, float]
    residual: tuple[float, float]


class CorrespondenceBeat(ExpansionBeat):
    show_deformed_target: bool
    channels: CorrespondenceChannels


class CorrespondencePlan(ExpansionPlan):
    recipe: Literal["correspondence-v1"]
    beats: list[CorrespondenceBeat]


class MaterialChannels(TypedDict):
    phase: tuple[float, float]
    markers: tuple[float, float]
    alternative: tuple[float, float]


class MaterialBeat(ExpansionBeat):
    channels: MaterialChannels


class MaterialPlan(ExpansionPlan):
    recipe: Literal["shape-material-v1"]
    beats: list[MaterialBeat]


class LongitudinalChannels(TypedDict):
    visits: tuple[float, float]
    links: tuple[float, float]
    coverage: tuple[float, float]


class LongitudinalBeat(ExpansionBeat):
    channels: LongitudinalChannels


class LongitudinalPlan(ExpansionPlan):
    recipe: Literal["longitudinal-v1"]
    beats: list[LongitudinalBeat]


class MultiscaleChannels(TypedDict):
    viewport: tuple[float, float]
    selections: tuple[float, float]
    coverage: tuple[float, float]
    outputs: tuple[float, float]


class MultiscaleBeat(ExpansionBeat):
    channels: MultiscaleChannels


class MultiscalePlan(ExpansionPlan):
    recipe: Literal["multiscale-v1"]
    operation: Literal["coordinate-navigation", "supplied-patches", "annotation-coverage"]
    beats: list[MultiscaleBeat]


class EditChannels(TypedDict):
    domain: tuple[float, float]
    correction: tuple[float, float]
    control: tuple[float, float]


class EditBeat(ExpansionBeat):
    channels: EditChannels


class EditPlan(ExpansionPlan):
    recipe: Literal["local-edit-v1"]
    beats: list[EditBeat]


class AnatomyChannels(TypedDict):
    focus: tuple[float, float]
    evidence: tuple[float, float]
    output: tuple[float, float]


class AnatomyBeat(ExpansionBeat):
    channels: AnatomyChannels


class AnatomyPlan(ExpansionPlan):
    recipe: Literal["anatomy-audit-v1"]
    beats: list[AnatomyBeat]


class IdentityChannels(TypedDict):
    focus: tuple[float, float]
    inventory: tuple[float, float]
    reveal: tuple[float, float]


class IdentityBeat(ExpansionBeat):
    channels: IdentityChannels


class IdentityPlan(ExpansionPlan):
    recipe: Literal["anatomy-identity-v1"]
    beats: list[IdentityBeat]


class PrototypeIdentityPlan(ExpansionPlan):
    recipe: Literal["prototype-identity-v1"]
    beats: list[IdentityBeat]


class AirwayRepairChannels(TypedDict):
    view: tuple[float, float]
    reference: tuple[float, float]
    output: tuple[float, float]


class AirwayRepairBeat(ExpansionBeat):
    channels: AirwayRepairChannels
    scene: Literal[
        "inputs",
        "inspect",
        "repair",
        "route",
        "cpr",
        "reference",
        "controls",
        "comparison",
        "limits",
    ]


class AirwayRepairPlan(ExpansionPlan):
    recipe: Literal["airway-repair-v1"]
    beats: list[AirwayRepairBeat]


class LongitudinalCtRevisedChannels(TypedDict):
    view: tuple[float, float]
    output: tuple[float, float]
    reference: tuple[float, float]


class LongitudinalCtRevisedBeat(ExpansionBeat):
    channels: LongitudinalCtRevisedChannels
    scene: Literal[
        "inputs",
        "rules",
        "partition",
        "inventory",
        "size",
        "context",
        "decisions",
        "newfocus",
        "events",
        "comparison",
        "output",
        "limits",
    ]


class LongitudinalCtRevisedPlan(ExpansionPlan):
    recipe: Literal["longitudinal-ct-revised-v1"]
    beats: list[LongitudinalCtRevisedBeat]


class LongitudinalCtOriginalChannels(TypedDict):
    view: tuple[float, float]
    output: tuple[float, float]
    reference: tuple[float, float]


class LongitudinalCtOriginalBeat(ExpansionBeat):
    channels: LongitudinalCtOriginalChannels
    scene: Literal[
        "inputs",
        "instances",
        "partition",
        "focus",
        "matching",
        "links",
        "events",
        "results",
        "output",
        "limits",
    ]


class LongitudinalCtOriginalPlan(ExpansionPlan):
    recipe: Literal["longitudinal-ct-original-v1"]
    beats: list[LongitudinalCtOriginalBeat]


class LongitudinalMriChannels(TypedDict):
    view: tuple[float, float]
    output: tuple[float, float]
    reference: tuple[float, float]


class LongitudinalMriBeat(ExpansionBeat):
    channels: LongitudinalMriChannels
    scene: Literal[
        "inputs",
        "locate",
        "phases",
        "sequences",
        "measure",
        "change",
        "reference",
        "output",
        "forecast",
        "limits",
    ]


class LongitudinalMriPlan(ExpansionPlan):
    recipe: Literal["longitudinal-mri-v1"]
    beats: list[LongitudinalMriBeat]


class TigerContextChannels(TypedDict):
    view: tuple[float, float]
    reference: tuple[float, float]


class HubmapInventoryChannels(TypedDict):
    view: tuple[float, float]
    reference: tuple[float, float]


class TigerContextBeat(ExpansionBeat):
    channels: TigerContextChannels
    scene: Literal[
        "inputs",
        "conditions",
        "tissue",
        "cells",
        "assign",
        "coordinates",
        "area",
        "density",
        "output",
        "limits",
    ]


class TigerContextPlan(ExpansionPlan):
    recipe: Literal["tiger-context-v1"]
    beats: list[TigerContextBeat]


class HubmapInventoryBeat(ExpansionBeat):
    channels: HubmapInventoryChannels
    scene: Literal[
        "inputs",
        "helpers",
        "detail",
        "outline",
        "coordinates",
        "duplicate",
        "area",
        "inventory",
        "conditions",
        "limits",
    ]


class HubmapInventoryPlan(ExpansionPlan):
    recipe: Literal["hubmap-inventory-v1"]
    beats: list[HubmapInventoryBeat]


class TopbrainScreenChannels(TypedDict):
    view: tuple[float, float]
    output: tuple[float, float]
    reference: tuple[float, float]


class TopbrainScreenBeat(ExpansionBeat):
    channels: TopbrainScreenChannels
    scene: Literal[
        "inputs",
        "cohort",
        "variants",
        "contacts",
        "parent",
        "calibration",
        "cpr",
        "admission",
        "limits",
    ]


class TopbrainScreenPlan(ExpansionPlan):
    recipe: Literal["topbrain-screen-v1"]
    beats: list[TopbrainScreenBeat]


class VesselSourceChannels(TypedDict):
    scan: tuple[float, float]
    reference: tuple[float, float]
    output: tuple[float, float]


class VesselSourceBeat(ExpansionBeat):
    channels: VesselSourceChannels
    scene: Literal[
        "sources", "states", "inspect", "contacts", "nodes", "contract", "admission", "limits"
    ]


class VesselSourcePlan(ExpansionPlan):
    recipe: Literal["vessel-source-v1"]
    beats: list[VesselSourceBeat]


class ResectPilotChannels(TypedDict):
    view: tuple[float, float]
    output: tuple[float, float]
    reference: tuple[float, float]


class ResectPilotBeat(ExpansionBeat):
    channels: ResectPilotChannels
    scene: Literal[
        "inputs", "cue", "inspect", "search", "output", "reference", "controls", "limits"
    ]


class ResectPilotPlan(ExpansionPlan):
    recipe: Literal["resect-pilot-v1"]
    beats: list[ResectPilotBeat]


class ResectChannels(TypedDict):
    reference: tuple[float, float]
    scan: tuple[float, float]
    helper: tuple[float, float]
    output: tuple[float, float]


class ResectBeat(ExpansionBeat):
    channels: ResectChannels
    scene: Literal[
        "inputs", "frame", "inspect", "helpers", "output", "reference", "cases", "limits"
    ]


class ResectPlan(ExpansionPlan):
    recipe: Literal["resect-correspondence-v1"]
    beats: list[ResectBeat]


class RegistrationAnalysisChannels(TypedDict):
    reference: tuple[float, float]
    bounds: tuple[float, float]
    curve: tuple[float, float]


class RegistrationAnalysisBeat(ExpansionBeat):
    channels: RegistrationAnalysisChannels
    scene: Literal[
        "input", "replay", "composition", "support", "objective", "context", "repeats", "limits"
    ]


class RegistrationAnalysisPlan(ExpansionPlan):
    recipe: Literal["registration-analysis-v1"]
    beats: list[RegistrationAnalysisBeat]


class CtContextChannels(TypedDict):
    view: tuple[float, float]
    output: tuple[float, float]
    reference: tuple[float, float]


class CtContextBeat(ExpansionBeat):
    channels: CtContextChannels
    scene: Literal[
        "inputs", "headers", "liver", "surgery", "fields", "reference", "validator", "limits"
    ]


class CtContextPlan(ExpansionPlan):
    recipe: Literal["ct-context-v1"]
    beats: list[CtContextBeat]


class HistorySourcingChannels(TypedDict):
    view: tuple[float, float]
    output: tuple[float, float]
    reference: tuple[float, float]


class HistorySourcingBeat(ExpansionBeat):
    channels: HistorySourcingChannels
    scene: Literal[
        "retrieval",
        "excerpts",
        "classification",
        "candidates",
        "lineage",
        "controls",
        "reference",
        "gap",
        "limits",
    ]


class HistorySourcingPlan(ExpansionPlan):
    recipe: Literal["history-sourcing-v1"]
    beats: list[HistorySourcingBeat]


class MriImporterChannels(TypedDict):
    view: tuple[float, float]
    output: tuple[float, float]
    reference: tuple[float, float]


class MriImporterBeat(ExpansionBeat):
    channels: MriImporterChannels
    scene: Literal[
        "inputs",
        "ordinals",
        "association",
        "geometry",
        "placement",
        "outputs",
        "reference",
        "controls",
        "trace",
        "limits",
    ]


class MriImporterPlan(ExpansionPlan):
    recipe: Literal["mri-importer-v1"]
    beats: list[MriImporterBeat]


class LocalizedCtChannels(TypedDict):
    view: tuple[float, float]
    output: tuple[float, float]
    reference: tuple[float, float]


class LocalizedCtBeat(ExpansionBeat):
    channels: LocalizedCtChannels
    scene: Literal[
        "inputs",
        "rules",
        "axial",
        "orthogonal",
        "serial",
        "judgments",
        "outputs",
        "reference",
        "scoring",
        "context",
        "limits",
    ]


class LocalizedCtPlan(ExpansionPlan):
    recipe: Literal["localized-ct-v1"]
    beats: list[LocalizedCtBeat]


class AneurysmChannels(TypedDict):
    view: tuple[float, float]
    output: tuple[float, float]
    reference: tuple[float, float]


class AneurysmBeat(ExpansionBeat):
    channels: AneurysmChannels
    scene: Literal[
        "inputs",
        "projections",
        "slabs",
        "candidate",
        "depth",
        "outputs",
        "reference",
        "miss",
        "coverage",
        "negative",
        "matching",
        "limits",
    ]


class AneurysmPlan(ExpansionPlan):
    recipe: Literal["aneurysm-localization-v1"]
    beats: list[AneurysmBeat]


class SegmentationCalibrationChannels(TypedDict):
    view: tuple[float, float]
    condition: tuple[float, float]
    box: tuple[float, float]
    output: tuple[float, float]
    reference: tuple[float, float]


class SegmentationCalibrationBeat(ExpansionBeat):
    channels: SegmentationCalibrationChannels
    scene: Literal[
        "inputs",
        "sampling",
        "boxes",
        "preprocess",
        "outputs",
        "reference",
        "sensitivity",
        "duodenum",
        "controls",
        "metrics",
        "latency",
        "backend",
        "limits",
    ]


class SegmentationCalibrationPlan(ExpansionPlan):
    recipe: Literal["segmentation-calibration-v1"]
    beats: list[SegmentationCalibrationBeat]


class DentalV3Channels(TypedDict):
    view: tuple[float, float]
    helper: tuple[float, float]
    transfer: tuple[float, float]
    output: tuple[float, float]
    reference: tuple[float, float]
    stage: tuple[float, float]


class DentalV3Beat(ExpansionBeat):
    channels: DentalV3Channels
    scene: Literal[
        "inputs",
        "contract",
        "example",
        "transfer",
        "outputs",
        "shape",
        "metrics",
        "pulp-gain",
        "pulp-loss",
        "pulp-reach",
        "canal-crop",
        "canal-extent",
        "limits",
    ]


class DentalV3Plan(ExpansionPlan):
    recipe: Literal["dental-v3-v1"]
    beats: list[DentalV3Beat]


class DentalV2Channels(TypedDict):
    view: tuple[float, float]
    helper: tuple[float, float]
    transfer: tuple[float, float]
    output: tuple[float, float]
    reference: tuple[float, float]
    stage: tuple[float, float]


class DentalV2Beat(ExpansionBeat):
    channels: DentalV2Channels
    scene: Literal[
        "inputs",
        "contract",
        "example",
        "transfer",
        "outputs",
        "identity",
        "metrics",
        "pulp-rule",
        "pulp-contents",
        "pulp-clip",
        "canals",
        "small-canals",
        "limits",
    ]


class DentalV2Plan(ExpansionPlan):
    recipe: Literal["dental-v2-v1"]
    beats: list[DentalV2Beat]


class DentalOriginalChannels(TypedDict):
    diagnostic: tuple[float, float]
    gate: tuple[float, float]
    view: tuple[float, float]
    output: tuple[float, float]
    reference: tuple[float, float]


class DentalOriginalBeat(ExpansionBeat):
    channels: DentalOriginalChannels
    scene: Literal[
        "inputs",
        "contract",
        "method",
        "output",
        "reference",
        "diagnostic",
        "metrics",
        "canals",
        "restorations",
        "pulp",
        "omissions",
        "limits",
    ]


class DentalOriginalPlan(ExpansionPlan):
    recipe: Literal["dental-original-v1"]
    beats: list[DentalOriginalBeat]


class CtOrganChannels(TypedDict):
    view: tuple[float, float]
    output: tuple[float, float]
    reference: tuple[float, float]


class CtOrganBeat(ExpansionBeat):
    channels: CtOrganChannels
    scene: Literal[
        "inputs",
        "contract",
        "polygon",
        "tool",
        "output",
        "reference",
        "regressions",
        "inventory",
        "comparison",
        "slices",
        "limits",
    ]


class CtOrganPlan(ExpansionPlan):
    recipe: Literal["ct-organ-v1"]
    beats: list[CtOrganBeat]


class NamedLandmarksChannels(TypedDict):
    view: tuple[float, float]
    output: tuple[float, float]
    reference: tuple[float, float]


class NamedLandmarksBeat(ExpansionBeat):
    channels: NamedLandmarksChannels
    scene: Literal[
        "inputs",
        "coordinates",
        "search",
        "output",
        "reference",
        "availability",
        "condyle",
        "mri",
        "counterexample",
        "comparison",
        "conditions",
        "limits",
    ]


class NamedLandmarksPlan(ExpansionPlan):
    recipe: Literal["named-landmarks-v1"]
    beats: list[NamedLandmarksBeat]


class CardiacContourChannels(TypedDict):
    phase: tuple[float, float]
    helper: tuple[float, float]
    output: tuple[float, float]
    reference: tuple[float, float]


class CardiacContourBeat(ExpansionBeat):
    channels: CardiacContourChannels
    scene: Literal["inputs", "views", "reconstruct", "withheld", "curves", "depth", "limits"]


class CardiacContourPlan(ExpansionPlan):
    recipe: Literal["cardiac-contour-v1"]
    beats: list[CardiacContourBeat]


class CardiacRealEchoChannels(TypedDict):
    phase: tuple[float, float]
    planes: tuple[float, float]
    output: tuple[float, float]
    alternative: tuple[float, float]
    review: tuple[float, float]
    control: tuple[float, float]


class CardiacRealEchoBeat(ExpansionBeat):
    channels: CardiacRealEchoChannels
    scene: Literal[
        "inputs",
        "geometry",
        "interpretation",
        "reconstruction",
        "alternatives",
        "review",
        "controls",
        "limits",
    ]


class CardiacRealEchoPlan(ExpansionPlan):
    recipe: Literal["cardiac-real-echo-v1"]
    beats: list[CardiacRealEchoBeat]


class MaskMechanicsChannels(TypedDict):
    phase: tuple[float, float]
    condition: tuple[float, float]
    output: tuple[float, float]
    reference: tuple[float, float]
    clinical: tuple[float, float]


class MaskMechanicsBeat(ExpansionBeat):
    channels: MaskMechanicsChannels
    scene: Literal[
        "input-masks",
        "input-images",
        "mesh-construction",
        "fixed-connectivity",
        "deformation-gradient",
        "occupancy",
        "material-ambiguity",
        "reference-probes",
        "clinical-transfer",
        "limits",
    ]


class MaskMechanicsPlan(ExpansionPlan):
    recipe: Literal["cardiac-mask-mechanics-v1"]
    beats: list[MaskMechanicsBeat]


class ReportReadingChannels(TypedDict):
    phase: tuple[float, float]
    helper: tuple[float, float]
    output: tuple[float, float]
    reference: tuple[float, float]


class ReportReadingBeat(ExpansionBeat):
    channels: ReportReadingChannels
    scene: Literal["availability", "input", "viewer", "answer", "reference", "comparison", "limits"]


class ReportReadingPlan(ExpansionPlan):
    recipe: Literal["report-reading-v1"]
    beats: list[ReportReadingBeat]


AutomedSegBHepaticvesselChannels = TypedDict(
    "AutomedSegBHepaticvesselChannels",
    {
        "view": tuple[float, float],
        "class": tuple[float, float],
        "reference": tuple[float, float],
    },
)


AutomedSegBKidneyChannels = TypedDict(
    "AutomedSegBKidneyChannels",
    {
        "view": tuple[float, float],
        "class": tuple[float, float],
        "reference": tuple[float, float],
    },
)


AutomedSegBLiverChannels = TypedDict(
    "AutomedSegBLiverChannels",
    {
        "view": tuple[float, float],
        "class": tuple[float, float],
        "reference": tuple[float, float],
    },
)


AutomedSegBPancreasOarChannels = TypedDict(
    "AutomedSegBPancreasOarChannels",
    {
        "view": tuple[float, float],
        "class": tuple[float, float],
        "reference": tuple[float, float],
    },
)


class CardiacMaterialChannels(TypedDict):
    phase: tuple[float, float]
    helper: tuple[float, float]
    output: tuple[float, float]
    reference: tuple[float, float]


class CardiacMaterialBeat(ExpansionBeat):
    channels: CardiacMaterialChannels
    scene: Literal[
        "inputs", "initial", "tracking", "tetra", "strain", "comparison", "controls", "limits"
    ]


class CardiacMaterialPlan(ExpansionPlan):
    recipe: Literal["cardiac-material-v1"]
    beats: list[CardiacMaterialBeat]


class CardiacAnchorChannels(TypedDict):
    phase: tuple[float, float]
    helper: tuple[float, float]
    output: tuple[float, float]
    reference: tuple[float, float]


class CardiacAnchorBeat(ExpansionBeat):
    channels: CardiacAnchorChannels
    scene: Literal[
        "inputs",
        "anchors",
        "tracking-one",
        "tracking-two",
        "surface",
        "reference",
        "comparison",
        "limits",
    ]


class CardiacAnchorPlan(ExpansionPlan):
    recipe: Literal["cardiac-anchor-v1"]
    beats: list[CardiacAnchorBeat]


class ClinicalCavityChannels(TypedDict):
    phase: tuple[float, float]
    helper: tuple[float, float]
    output: tuple[float, float]
    reference: tuple[float, float]


class ClinicalCavityBeat(ExpansionBeat):
    channels: ClinicalCavityChannels
    scene: Literal[
        "inputs",
        "initial",
        "tracking",
        "reference",
        "patient",
        "preserved",
        "static",
        "shift",
        "judgment",
        "output",
    ]


class ClinicalCavityPlan(ExpansionPlan):
    recipe: Literal["clinical-cavity-v1"]
    beats: list[ClinicalCavityBeat]


class RespiratoryChannels(TypedDict):
    depth: tuple[float, float]
    output: tuple[float, float]
    reference: tuple[float, float]


class RespiratoryBeat(ExpansionBeat):
    channels: RespiratoryChannels
    scene: Literal[
        "inputs", "frame", "depth", "output", "reference", "judgment", "conditions", "limits"
    ]


class RespiratoryPlan(ExpansionPlan):
    recipe: Literal["respiratory-v1"]
    beats: list[RespiratoryBeat]


class CurationChannels(TypedDict):
    reference: tuple[float, float]
    focus: tuple[float, float]


class CurationBeat(ExpansionBeat):
    channels: CurationChannels
    scene: Literal[
        "pair", "preservation", "overlap", "calibration", "reserve", "ambiguity", "admission"
    ]


class CurationPlan(ExpansionPlan):
    recipe: Literal["anatomy-curation-v1"]
    beats: list[CurationBeat]


class MaskScreenChannels(TypedDict):
    measure: tuple[float, float]
    prediction: tuple[float, float]
    reference: tuple[float, float]
    focus: tuple[float, float]


class MaskScreenBeat(ExpansionBeat):
    channels: MaskScreenChannels
    scene: Literal["context", "ribs-32", "ribs-74", "organs-32", "admission"]


class MaskScreenPlan(ExpansionPlan):
    recipe: Literal["mask-screen-v1"]
    beats: list[MaskScreenBeat]


class MixedTissueChannels(TypedDict):
    conditions: list[float]
    plane: list[float]
    overlay: list[float]
    reference: list[float]
    witness: list[float]


class MixedTissueBeat(ExpansionBeat):
    channels: MixedTissueChannels


class MixedTissuePlan(ExpansionPlan):
    recipe: Literal["mixed-tissue-v1"]
    beats: list[MixedTissueBeat]


StoryPlan = (
    RouteStoryPlan
    | NativeTracePlan
    | TopologyPlan
    | CorrespondencePlan
    | MaterialPlan
    | LongitudinalPlan
    | MultiscalePlan
    | EditPlan
    | AnatomyPlan
    | IdentityPlan
    | PrototypeIdentityPlan
    | LongitudinalCtRevisedPlan
    | LongitudinalCtOriginalPlan
    | LongitudinalMriPlan
    | TigerContextPlan
    | HubmapInventoryPlan
    | TopbrainScreenPlan
    | AirwayRepairPlan
    | VesselSourcePlan
    | ResectPilotPlan
    | ResectPlan
    | RegistrationAnalysisPlan
    | CtContextPlan
    | HistorySourcingPlan
    | MriImporterPlan
    | LocalizedCtPlan
    | AneurysmPlan
    | SegmentationCalibrationPlan
    | DentalV3Plan
    | DentalV2Plan
    | DentalOriginalPlan
    | CtOrganPlan
    | NamedLandmarksPlan
    | CardiacContourPlan
    | CardiacRealEchoPlan
    | MaskMechanicsPlan
    | ReportReadingPlan
    | CardiacMaterialPlan
    | CardiacAnchorPlan
    | ClinicalCavityPlan
    | RespiratoryPlan
    | CurationPlan
    | MaskScreenPlan
    | MixedTissuePlan
)


class Illustration(TypedDict):
    story_id: NotRequired[str]
    kind: str
    input: str
    output: str
    caption: str
    subject: NotRequired[str]
    target: NotRequired[str]
    scene_variant: NotRequired[str]
    mask_mode: NotRequired[str]
    input_form: NotRequired[str]
    initial_candidate: NotRequired[bool]
    labels: NotRequired[list[str]]


class Study(TypedDict):
    id: str
    title: str
    scope: str
    tasks: list[str]
    protocol: str
    record_path: str


class Condition(TypedDict):
    name: str
    helper: str
    remaining: str


class Visuals(TypedDict):
    input: str
    helpers: str
    answer: str


class LocalizedBrief(TypedDict):
    title: str
    goal: str
    value: str
    raw: str
    helpers: str
    output: str
    challenge: str
    spec: str
    tools: str
    score: str
    reference: str
    families: str
    gap: str
    case_note: str
    variants: list[Condition]
    sources: list[tuple[str, str]]
    visuals: Visuals
    html: dict[BriefField, str]
    stages: list[str]
    missing_media: list[str]


class TaskEntry(TypedDict):
    id: str
    title: str
    repo: str
    repository_id: NotRequired[str]
    category: str
    role: NotRequired[str]
    agent_work: str
    modalities: list[str]
    owner_group: NotRequired[str]
    operations: NotRequired[list[str]]
    task_family: NotRequired[str]
    nav_group: NotRequired[str]
    nav_label: NotRequired[str]
    proposed: NotRequired[bool]
    goal: str
    value: str
    raw: str
    helpers: str
    output: str
    challenge: str
    spec: str
    tools: str
    score: str
    reference: str
    families: str
    gap: str
    case_note: str
    variants: list[Condition]
    sources: list[tuple[str, str]]
    visuals: Visuals
    html: NotRequired[dict[BriefField, str]]
    illustration: NotRequired[Illustration]
    missing_media: NotRequired[list[str]]
    example_case_id: NotRequired[str]
    studies: NotRequired[list[Study]]
    stages: NotRequired[list[str]]
    locales: NotRequired[dict[str, LocalizedBrief]]


class CaseFact(TypedDict):
    value: str | int | float
    label: str


class CaseContext(TypedDict):
    label: NotRequired[str]
    facts: NotRequired[list[CaseFact]]
    source: NotRequired[str]


class InventoryItem(TypedDict):
    id: str
    title: str
    brief_id: NotRequired[str]
    kind: str
    definition: str
    condition: str
    condition_index: NotRequired[int]
    family: NotRequired[str]
    url: str
    brief_scope_note: NotRequired[str]
    case_context: NotRequired[CaseContext]


class RepositoryInventory(TypedDict):
    id: str
    items: list[InventoryItem]
    coverage: str
    observed_on: str
    commit: str


class LocalSource(TypedDict, total=False):
    sha256: str
    bytes: int
    base64: str
    content: str
    unavailable: str


class SourceDigest(TypedDict):
    path: str
    sha256: str


class SnapshotPanel(TypedDict):
    role: Literal["input", "reference", "metadata"]
    caption: str
    image_url: NotRequired[str]
    text: NotRequired[str]
    path: NotRequired[str]


class DatasetSnapshot(TypedDict):
    sample_id: str
    status: Literal["paired", "input-only", "reference-only", "unavailable"]
    summary: str
    panels: list[SnapshotPanel]
    reference_note: str
    sources: list[SourceDigest]


class SampleReceipt(SourceDigest):
    pointer: NotRequired[str]


class SampleSet(TypedDict):
    label: str
    role: str
    sample_ids: list[str]
    note: str
    receipt: SampleReceipt


class DatasetExperiment(TypedDict):
    id: str
    title: str


class SourceLink(TypedDict):
    path: str
    label: str


class DatasetLocalized(TypedDict):
    title: str
    summary: str
    modality: str
    sample_unit: str
    image_description: str
    annotation_description: str
    reference_note: str
    version_note: str
    terms_note: str
    access_note: str
    documentation_gaps: list[str]
    sample_set_notes: list[str]
    sample_set_labels: NotRequired[list[str]]
    snapshot_summary: str
    snapshot_reference_note: str
    snapshot_captions: list[str]


class DatasetRecord(TypedDict):
    id: str
    title: str
    modality: str
    summary: str
    image_description: str
    annotation_description: str
    sample_unit: str
    reference_note: str
    sample_sets: list[SampleSet]
    task_ids: list[str]
    experiments: list[DatasetExperiment]
    links: NotRequired[list[SourceLink]]
    version_note: str
    terms_note: str
    access_note: NotRequired[str]
    documentation_gaps: NotRequired[list[str]]
    record_path: str
    locales: NotRequired[dict[str, DatasetLocalized]]


class CategoryInfo(TypedDict):
    title: str
    description: str


class Taxonomy(TypedDict, total=False):
    categories: dict[str, CategoryInfo]
    roles: dict[str, str]
    agent_work: dict[str, str]
    modalities: dict[str, str]


class TaskFamily(TypedDict):
    title: str
    selector: str


class PresentationContext(TypedDict, total=False):
    home_url: str
    home_label: str
    story_urls: dict[str, str]
    source_base_url: str


class DatasetCoverage(TypedDict, total=False):
    experiments: int
    scope: str


class DatasetCollection(TypedDict):
    records: list[DatasetRecord]
    previews: NotRequired[dict[str, DatasetSnapshot]]
    coverage: DatasetCoverage


class Inventory(TypedDict, total=False):
    repositories: list[RepositoryInventory]


class ExplorerData(TypedDict):
    explanation_stories: NotRequired[dict[str, StoryPlan]]
    explainer_views: NotRequired[dict[str, ExplainerView]]
    explainer_resources: NotRequired[dict[str, str]]
    schema_version: Literal[1]
    title: NotRequired[str]
    entries: list[TaskEntry]
    inventory: Inventory
    taxonomy: Taxonomy
    task_families: NotRequired[dict[str, TaskFamily]]
    repository_contexts: NotRequired[dict[str, str]]
    local_sources: dict[str, LocalSource]
    presentation_context: NotRequired[PresentationContext]
    datasets: NotRequired[DatasetCollection]


class VocabularyTerm(TypedDict):
    label: str
    definition: str


class VocabularyAxis(TypedDict):
    values: dict[str, VocabularyTerm]


class OverviewVocabulary(TypedDict):
    axes: dict[str, VocabularyAxis]
    context_badges: dict[str, VocabularyTerm]
    display_rules: dict[str, str | list[str]]


class ReviewFlag(TypedDict):
    experiment_id: str
    assessment: str
    reason: str


class RecordCurrent(TypedDict, total=False):
    review_flags: list[ReviewFlag]


class PortableLink(TypedDict):
    label: str
    url: NotRequired[str | None]


class ResearchRecord(TypedDict):
    id: str
    kind: str
    current: RecordCurrent
    portable_links: NotRequired[list[PortableLink]]
    experiment_ids: NotRequired[list[str]]


class OverviewData(TypedDict):
    schema_version: Literal[1]
    records: list[ResearchRecord]
    vocabulary: OverviewVocabulary
    task_explorer_url: NotRequired[str | None]
    include_record_browser: NotRequired[bool]
    local_media: bool


class BilingualText(TypedDict):
    en: str
    zh: str


ShowcaseVerdict = Literal["solved", "boosted", "partial", "breaks"]
ShowcaseStepStatus = Literal["orient", "on_track", "pivot", "drift", "break", "pass", "gt"]


class ShowcaseHero(TypedDict):
    eyebrow: BilingualText
    title: BilingualText
    lede: BilingualText
    featured_task: str
    feature_caption: BilingualText
    reading_note: BilingualText


class ShowcaseFrontierCell(TypedDict):
    task_id: str
    label: BilingualText
    metric: BilingualText
    verdict: ShowcaseVerdict


class ShowcaseFrontierRow(TypedDict):
    ladder_id: str
    number: str
    domain: BilingualText
    solved: ShowcaseFrontierCell
    harder: ShowcaseFrontierCell
    breaks: ShowcaseFrontierCell


class ShowcaseTakeaway(TypedDict):
    id: str
    label: BilingualText
    title: BilingualText
    summary: BilingualText
    ladder_ids: list[str]


class ShowcaseLink(TypedDict):
    label: BilingualText
    path: str
    url: str


class ShowcaseTrace(TypedDict):
    id: str
    story_id: str
    ladder_id: str
    task_id: str
    modalities: list[str]
    verdict: ShowcaseVerdict
    model: str
    title: BilingualText
    strategy: BilingualText
    summary: BilingualText
    notes: dict[str, BilingualText]
    poster_url: str
    replay: ShowcaseTrajectory
    resource_url: NotRequired[str]
    beats_count: int
    provenance: list[ShowcaseLink]


class ShowcaseTable(TypedDict):
    caption: BilingualText
    headers: list[BilingualText]
    rows: list[list[BilingualText]]


class ShowcaseStoryboardFrame(TypedDict):
    step: str
    phase: BilingualText
    status: ShowcaseStepStatus
    image_url: NotRequired[str]
    alt: BilingualText
    action: BilingualText
    observation: BilingualText
    signal: BilingualText


class ShowcaseTrajectory(TypedDict):
    id: str
    label: BilingualText
    model: str
    verdict: ShowcaseVerdict
    outcome_badge: BilingualText
    strategy: BilingualText
    frames: list[ShowcaseStoryboardFrame]


class ShowcaseFigure(TypedDict):
    image_url: str
    caption: BilingualText


class ShowcaseTask(TypedDict):
    context: list[ShowcaseFigure]
    id: str
    code: str
    verdict: ShowcaseVerdict
    title: BilingualText
    hypothesis: BilingualText
    input_brief: BilingualText
    gt_brief: BilingualText
    input_image_url: str
    input_caption: BilingualText
    gt_image_url: str
    gt_caption: BilingualText
    metrics: ShowcaseTable
    trace_ids: list[str]
    trajectories: list[ShowcaseTrajectory]
    takeaway: BilingualText


class ShowcaseLadder(TypedDict):
    id: str
    number: str
    modalities: list[str]
    title: BilingualText
    short_title: BilingualText
    hypothesis: BilingualText
    summary: BilingualText
    hero_image_url: str
    trace_ids: list[str]
    tasks: list[ShowcaseTask]
    limits: list[BilingualText]
    dataset_ids: list[str]
    provenance: list[ShowcaseLink]


class ShowcaseDatasetPanel(TypedDict):
    role: Literal["input", "reference", "metadata"]
    caption: BilingualText
    image_url: NotRequired[str]
    text: NotRequired[str]


class ShowcaseDataset(TypedDict):
    id: str
    title: BilingualText
    modality: BilingualText
    summary: BilingualText
    sample_unit: BilingualText
    image_description: BilingualText
    annotation_description: BilingualText
    reference_note: BilingualText
    terms_note: BilingualText
    ladder_ids: list[str]
    preview_url: NotRequired[str]
    panels: list[ShowcaseDatasetPanel]
    links: list[ShowcaseLink]


class ShowcaseData(TypedDict):
    schema_version: Literal[2]
    source_base_url: str
    hero: ShowcaseHero
    frontier: list[ShowcaseFrontierRow]
    takeaways: list[ShowcaseTakeaway]
    traces: list[ShowcaseTrace]
    ladders: list[ShowcaseLadder]
    datasets: list[ShowcaseDataset]


ALIASES = {
    name: globals()[name]
    for name in (
        "VisualRole",
        "TaskTab",
        "BrowseView",
        "ResearchLane",
        "BriefField",
        "StoryPlan",
        "NativeTraceView",
        "ExplainerView",
        "ShowcaseVerdict",
        "ShowcaseStepStatus",
    )
}
MODELS = {name: model for name, model in list(globals().items()) if is_typeddict(model)}
EXTENSIBLE = {"ResearchRecord", "RecordCurrent", "DatasetRecord"}
GENERATED = Path("presentation/frontend/contracts.generated.ts")


def _fields(model: object) -> list[tuple[str, object, bool]]:
    fields = []
    for name, kind in get_type_hints(model, include_extras=True).items():
        optional = get_origin(kind) is NotRequired or not getattr(model, "__total__", True)
        fields.append(
            (name, get_args(kind)[0] if get_origin(kind) is NotRequired else kind, optional)
        )
    return fields


def _validate(value: object, kind: object, path: str) -> None:
    origin, args = get_origin(kind), get_args(kind)
    if is_typeddict(kind):
        if not isinstance(value, dict):
            raise MedicalError(f"{path}: expected object")
        for name, field_type, optional in _fields(kind):
            if name not in value:
                if optional:
                    continue
                raise MedicalError(f"{path}.{name}: required field is missing")
            _validate(value[name], field_type, path + "." + name)
    elif origin is Literal:
        if not any(type(value) is type(item) and value == item for item in args):
            raise MedicalError(f"{path}: unsupported value {value!r}")
    elif origin is types.UnionType:
        for candidate in args:
            try:
                _validate(value, candidate, path)
                return
            except MedicalError:
                pass
        raise MedicalError(f"{path}: incompatible value type")
    elif origin in (list, tuple):
        if not isinstance(value, (list, tuple)) or (origin is tuple and len(value) != len(args)):
            raise MedicalError(f"{path}: expected {'array' if origin is list else 'fixed tuple'}")
        for index, item in enumerate(value):
            _validate(item, args[0] if origin is list else args[index], f"{path}[{index}]")
    elif origin is dict:
        if not isinstance(value, dict):
            raise MedicalError(f"{path}: expected mapping")
        for key, item in value.items():
            _validate(key, args[0], path + ".<key>")
            _validate(item, args[1], path + "." + str(key))
    elif kind is not object and type(value) is not kind:
        raise MedicalError(f"{path}: expected {getattr(kind, '__name__', kind)}")


def validate_native_trace_view(data: Document) -> NativeTraceView:
    _validate(data, NativeTraceView, "native_trace_view")
    return cast(NativeTraceView, data)


def validate_payload(
    data: Document, surface: Literal["explorer", "overview", "showcase"]
) -> Document:
    """Validate the emitted boundary, retaining additional scientific source fields."""
    model = {"explorer": ExplorerData, "overview": OverviewData, "showcase": ShowcaseData}[surface]
    _validate(data, model, surface)
    return data


def _ts(kind: object) -> str:
    origin, args = get_origin(kind), get_args(kind)
    if is_typeddict(kind):
        return cast(type, kind).__name__
    if origin is Literal:
        return " | ".join(json.dumps(item) for item in args)
    if origin is types.UnionType:
        return " | ".join(dict.fromkeys(_ts(item) for item in args))
    if origin is list:
        return f"Array<{_ts(args[0])}>"
    if origin is tuple:
        return "[" + ", ".join(_ts(item) for item in args) + "]"
    if origin is dict:
        key = _ts(args[0])
        # Authored HTML fields may be absent and fall back to escaped text.
        mapping = f"Record<{key}, {_ts(args[1])}>"
        return f"Partial<{mapping}>" if args[0] == BriefField else mapping
    return {
        str: "string",
        int: "number",
        float: "number",
        bool: "boolean",
        type(None): "null",
        object: "unknown",
    }[cast(type, kind)]


def typescript() -> str:
    lines = ["// Generated by python -m tb3_medical.presentation.contracts. Do not edit."]
    for name, kind in ALIASES.items():
        lines.append(f"export type {name} = {_ts(kind)};")
    for name, model in MODELS.items():
        lines.append(f"export interface {name} {{")
        for field, kind, optional in _fields(model):
            lines.append(f"  {field}{'?' if optional else ''}: {_ts(kind)};")
        if name in EXTENSIBLE:
            lines.append("  [key: string]: unknown;")
        lines.append("}")
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    target = Path.cwd() / GENERATED
    expected = typescript()
    if args.check:
        if not target.is_file() or target.read_text() != expected:
            print("Frontend types are stale; run python -m tb3_medical.presentation.contracts")
            return 1
        print("Python and TypeScript presentation contracts match")
    else:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(expected)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

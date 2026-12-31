export {
  contextInputs,
  contextOutput,
  contextReference,
  contextFields,
  contextSelection,
  contextPixel,
} from '../presentation/frontend/task-visuals/ct-context';
export {
  mriInputs,
  mriOutput,
  mriReference,
  mriSelection,
  mriSlot,
  mriPoint,
  mriCorners,
  mriGray,
} from '../presentation/frontend/task-visuals/mri-importer';
export {
  localizedVisits,
  localizedReference,
  localizedOutput,
  localizedSelection,
  localizedPixel,
  localizedIndex,
} from '../presentation/frontend/task-visuals/localized-ct';
export {
  revisedSource,
  revisedViews,
  revisedRef,
  revisedIndex,
  revisedReference,
  revisedOutput,
  ctNativePoint,
  recoveredIdentities,
  sizeSummary,
} from '../presentation/frontend/task-visuals/longitudinal-ct-revised';

export {
  mriSource,
  mriP02,
  mriP03,
  mriRef,
  mriPhaseIndex,
  mriShowReference,
  mriShowOutput,
  percentChange,
  projectedMethodBox,
} from '../presentation/frontend/task-visuals/longitudinal-mri';

export { Group } from 'three';
export { sampleStory } from '../presentation/frontend/task-visuals/story-timeline.ts';

export {
  supportRows,
  objectiveSamples,
  analysisRevealed,
} from '../presentation/frontend/task-visuals/registration-analysis.ts';
export { identityRows } from '../presentation/frontend/task-visuals/identity.ts';

export {
  mixedTissueView,
  mixedTissue,
} from '../presentation/frontend/task-visuals/mixed-tissue.ts';
export {
  nativeFactory,
  isPlanarStory,
  storyPresentation,
} from '../presentation/frontend/task-visuals/story-recipes.ts';
export {
  traceEdges,
  graph,
  rigid,
  transformedPoint,
  residualM,
  level0Point,
} from '../presentation/frontend/task-visuals/operation-fixtures.ts';

export {
  respiratory,
  respiratoryRows,
  respiratoryReference,
  respiratoryOutput,
  q06Error,
  planePoint,
  planePixels,
} from '../presentation/frontend/task-visuals/respiratory.ts';

export {
  resectCase,
  resectReference,
  resectProjection,
  resectReveal,
  resectSweepIndex,
  resectTeachingOutput,
} from '../presentation/frontend/task-visuals/resect.ts';

export {
  airwayCases,
  airwayOutput,
  airwayReference,
  airwayReveal,
  airwayReturned,
  airwayCaseIndex,
  airwaySliceIndex,
  airwayAngleIndex,
  airwayRouteIndex,
  airwayDisplay,
  airwayBounds,
  airwayCPRRowEdges,
} from '../presentation/frontend/task-visuals/airway-repair';

export * from '../presentation/frontend/task-visuals/named-landmarks';

export * from '../presentation/frontend/task-visuals/ct-organ';

export * from '../presentation/frontend/task-visuals/dental-v2';

export * from '../presentation/frontend/task-visuals/dental-v3';

export * from '../presentation/frontend/task-visuals/segmentation-calibration';

export * from '../presentation/frontend/task-visuals/aneurysm';

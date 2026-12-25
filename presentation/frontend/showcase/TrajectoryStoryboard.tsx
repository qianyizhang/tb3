import { useState, type KeyboardEvent } from 'react';
import type { ShowcaseTrajectory } from '../contracts.generated';
import {
  formatModelLabel,
  pickText,
  STEP_STATUS_META,
  stepStatusLabel,
  VERDICT_META,
  type ShortLocale,
} from './status';

export interface TrajectoryStoryboardProps {
  trajectories: ShowcaseTrajectory[];
  locale: ShortLocale;
  onOpenImage: (url: string, alt: string, caption: string) => void;
}

export function TrajectoryStoryboard({
  trajectories,
  locale,
  onOpenImage,
}: TrajectoryStoryboardProps) {
  const isZh = locale === 'zh';
  const ui = (en: string, zh: string) => (isZh ? zh : en);
  const pick = (text: { en: string; zh: string }) => pickText(text, locale);
  const [trajIndex, setTrajIndex] = useState(0);
  const [frameIndex, setFrameIndex] = useState(0);

  const safeTrajIndex = trajIndex < trajectories.length ? trajIndex : 0;
  const traj = trajectories[safeTrajIndex];

  if (!traj) return null;

  const frames = traj.frames;
  const safeFrameIndex = frameIndex < frames.length ? frameIndex : 0;
  const frame = frames[safeFrameIndex];

  const selectTrajectory = (index: number) => {
    setTrajIndex(index);
    setFrameIndex(0);
  };

  const stepBy = (delta: number) => {
    if (!frames.length) return;
    setFrameIndex((current) => Math.max(0, Math.min(frames.length - 1, current + delta)));
  };

  const handleStageKeyDown = (event: KeyboardEvent<HTMLDivElement>) => {
    if (event.key === 'ArrowLeft') {
      event.preventDefault();
      stepBy(-1);
    } else if (event.key === 'ArrowRight') {
      event.preventDefault();
      stepBy(1);
    } else if (event.key === 'Home') {
      event.preventDefault();
      setFrameIndex(0);
    } else if (event.key === 'End') {
      event.preventDefault();
      setFrameIndex(Math.max(0, frames.length - 1));
    }
  };

  const step = (label: string) =>
    isZh ? label.replace(/^Step (\d+)$/, '第 $1 步').replace('Review', '复核') : label;
  const imageUrl = frame?.image_url;
  return (
    <div className="sc-storyboard" data-storyboard={traj.id}>
      {trajectories.length > 1 && (
        <div
          className="sc-traj-switcher"
          role="group"
          aria-label={ui('Compare agent trajectories', '对比智能体求解轨迹')}
        >
          {trajectories.map((item, idx) => {
            const selected = idx === safeTrajIndex;
            const verdictMeta = VERDICT_META[item.verdict];
            return (
              <button
                key={item.id}

                type="button"

                className="sc-traj-tab"
                aria-pressed={selected}
                onClick={() => selectTrajectory(idx)}
              >
                <span className="sc-traj-tab-top">
                  <span className="sc-traj-tab-label">{pick(item.label)}</span>
                  <span className={`sc-verdict sc-verdict-${item.verdict}`}>
                    <span aria-hidden="true">{verdictMeta.symbol}</span>
                    {pick(item.outcome_badge)}
                  </span>
                </span>
                <span className="sc-traj-tab-meta">
                  <span className="sc-model-pill">{formatModelLabel(item.model, locale)}</span>
                  <span>
                    {item.frames.length} {ui('steps', '步')}
                  </span>
                </span>
              </button>
            );
          })}
        </div>
      )}

      <div className="sc-storyboard-panel">
        <div className="sc-strategy-strip">
          <div className="sc-strategy-head">
            <div className="sc-strategy-badges">
              <span className="sc-model-pill">{formatModelLabel(traj.model, locale)}</span>
              <span className={`sc-verdict sc-verdict-${traj.verdict}`}>
                <span aria-hidden="true">{VERDICT_META[traj.verdict].symbol}</span>
                {pick(traj.outcome_badge)}
              </span>
              {trajectories.length === 1 && (
                <strong className="sc-strategy-title">{pick(traj.label)}</strong>
              )}
            </div>
            <p className="sc-strategy-sentence">
              <span className="sc-strategy-kicker">{ui('Strategy', '求解策略')}</span>{' '}
              {pick(traj.strategy)}
            </p>
          </div>
        </div>

        {frames.length > 0 && (
          <div className="sc-rail-section">
            <div className="sc-rail-head">
              <span className="sc-rail-label">{ui('Follow the run', '查看运行过程')}</span>
              <span className="sc-rail-count">
                {safeFrameIndex + 1} / {frames.length}
              </span>
            </div>
            <div
              className="sc-timeline-rail"
              role="group"
              aria-label={ui('Trajectory checkpoints', '轨迹关键步骤')}
            >
              {frames.map((item, idx) => {
                const active = idx === safeFrameIndex;
                const statusMeta = STEP_STATUS_META[item.status];
                return (
                  <button
                    key={`${traj.id}-${step(item.step)}-${idx}`}
                    type="button"
                    className={`sc-rail-node sc-status-${item.status}`}
                    aria-pressed={active}
                    onClick={() => setFrameIndex(idx)}
                  >
                    <span className="sc-rail-node-top">
                      <span className={`sc-status-dot sc-status-${item.status}`} aria-hidden="true">
                        {statusMeta.symbol}
                      </span>
                      <span className="sc-rail-step">{step(item.step)}</span>
                      <span className={`sc-status-mini sc-status-${item.status}`}>
                        {stepStatusLabel(item.status, locale)}
                      </span>
                    </span>
                    <span className="sc-rail-phase">{pick(item.phase)}</span>
                  </button>
                );
              })}
            </div>
          </div>
        )}

        {frame && (
          <div
            className={imageUrl ? 'sc-stage-grid' : 'sc-stage-text'}
            tabIndex={0}
            onKeyDown={handleStageKeyDown}
            aria-label={ui(
              'Trajectory visual stage. Use Left and Right arrow keys to step between frames.',
              '轨迹展示区。可使用左右方向键切换步骤。',
            )}
          >
            {imageUrl && (
              <div className="sc-stage-visual">
                <div className="sc-stage-bar">
                  <div className="sc-stage-bar-meta">
                    <span className="sc-stage-step-code">{step(frame.step)}</span>
                    <span className="sc-stage-phase-name">{pick(frame.phase)}</span>
                  </div>
                  <button
                    type="button"
                    className="sc-stage-zoom-btn"
                    onClick={() =>
                      onOpenImage(
                        imageUrl,
                        pick(frame.alt),
                        `${step(frame.step)} · ${pick(frame.phase)} — ${pick(frame.signal)}`,
                      )
                    }
                  >
                    {ui('Enlarge ↗', '放大 ↗')}
                  </button>
                </div>

                <button
                  type="button"
                  className="sc-stage-media"
                  onClick={() =>
                    onOpenImage(
                      imageUrl,
                      pick(frame.alt),
                      `${step(frame.step)} · ${pick(frame.phase)} — ${pick(frame.signal)}`,
                    )
                  }
                  aria-label={ui('Enlarge frame: ', '放大查看该帧：') + pick(frame.alt)}
                >
                  <img loading="lazy" src={imageUrl} alt={pick(frame.alt)} />
                </button>

                <div className="sc-stage-controls">
                  <button
                    type="button"
                    className="sc-step-btn"
                    disabled={safeFrameIndex === 0}
                    onClick={() => stepBy(-1)}
                  >
                    ← {ui('Prev step', '上一步')}
                  </button>
                  <span className="sc-stage-hint">
                    {safeFrameIndex + 1} / {frames.length} · {ui('← / → keys', '← / → 切换')}
                  </span>
                  <button
                    type="button"
                    className="sc-step-btn"
                    disabled={safeFrameIndex >= frames.length - 1}
                    onClick={() => stepBy(1)}
                  >
                    {ui('Next step', '下一步')} →
                  </button>
                </div>
              </div>
            )}

            <aside className="sc-commentary" aria-live="polite">
              <div className="sc-commentary-head">
                <span className={`sc-status-badge sc-status-${frame.status}`}>
                  <span aria-hidden="true">{STEP_STATUS_META[frame.status].symbol}</span>
                  {stepStatusLabel(frame.status, locale)}
                </span>
                <span className="sc-commentary-step">
                  {step(frame.step)} · {pick(frame.phase)}
                </span>
              </div>

              <div className="sc-commentary-block">
                <h4>{ui('What the agent did', '智能体做了什么')}</h4>
                <p>{pick(frame.action)}</p>
              </div>

              <div className="sc-commentary-block">
                <h4>
                  {imageUrl
                    ? ui('In the image', '图中可见')
                    : ui('Recorded view · image local only', '轨迹记录 · 图像仅限本地')}
                </h4>
                <p>{pick(frame.observation)}</p>
              </div>

              <div className={`sc-signal-callout sc-status-${frame.status}`}>
                <h4>{ui('What to notice', '观察要点')}</h4>
                <p>{pick(frame.signal)}</p>
              </div>
            </aside>
          </div>
        )}
      </div>
    </div>
  );
}

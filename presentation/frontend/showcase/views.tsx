import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import type {
  BilingualText,
  ShowcaseData,
  ShowcaseDataset,
  ShowcaseFrontierCell,
  ShowcaseLadder,
  ShowcaseTask,
  ShowcaseTrace,
} from '../contracts.generated';
import { useLocale } from '../locale';
import { TraceHost } from './TraceHost';
import { TrajectoryStoryboard } from './TrajectoryStoryboard';
import {
  formatModelLabel,
  modalityLabel,
  VERDICT_META,
  verdictLabel,
  type ShortLocale,
} from './status';

interface LightboxImage {
  url: string;
  alt: string;
  caption: string;
}

function useText() {
  const { locale } = useLocale();
  const isZh = locale === 'zh-CN';
  const shortLocale: ShortLocale = isZh ? 'zh' : 'en';
  const pick = (text: BilingualText) => (isZh ? text.zh : text.en);
  const ui = (en: string, zh: string) => (isZh ? zh : en);
  return { isZh, shortLocale, pick, ui };
}

function LightboxDialog({ image, onClose }: { image: LightboxImage | null; onClose: () => void }) {
  const { ui } = useText();
  const dialogRef = useRef<HTMLDialogElement>(null);

  useEffect(() => {
    const dialog = dialogRef.current;
    if (!dialog) return;
    if (image && !dialog.open) {
      dialog.showModal();
    } else if (!image && dialog.open) {
      dialog.close();
    }
  }, [image]);

  useEffect(() => {
    const dialog = dialogRef.current;
    if (!dialog) return;
    // Fallback for browsers without native <dialog closedby="any"> support (e.g., Safari).
    if ('closedBy' in HTMLDialogElement.prototype) return;
    const handleBackdropClick = (event: MouseEvent) => {
      if (event.target !== dialog) return;
      const rect = dialog.getBoundingClientRect();
      const inside =
        rect.top <= event.clientY &&
        event.clientY <= rect.top + rect.height &&
        rect.left <= event.clientX &&
        event.clientX <= rect.left + rect.width;
      if (!inside) dialog.close();
    };
    dialog.addEventListener('click', handleBackdropClick);
    return () => dialog.removeEventListener('click', handleBackdropClick);
  }, []);

  return (
    <dialog
      ref={dialogRef}
      className="sc-lightbox"
      aria-label={ui('Enlarged figure', '放大图像')}
      onClose={onClose}
      {...({ closedby: 'any' } as Record<string, string>)}
    >
      <div className="sc-lightbox-head">
        <span>{image?.alt ?? ''}</span>
        <button type="button" onClick={() => dialogRef.current?.close()}>
          {ui('Close', '关闭')}
        </button>
      </div>
      {image && (
        <div className="sc-lightbox-body">
          <img src={image.url} alt={image.alt} />
          {image.caption && <p>{image.caption}</p>}
        </div>
      )}
    </dialog>
  );
}

function FrontierCellLink({ ladderId, cell }: { ladderId: string; cell: ShowcaseFrontierCell }) {
  const { pick, shortLocale } = useText();
  const meta = VERDICT_META[cell.verdict];
  return (
    <a
      className={`sc-frontier-cell sc-verdict-tint-${cell.verdict}`}
      href={`#/ladders/${ladderId}?task=${encodeURIComponent(cell.task_id)}`}
    >
      <span className="sc-frontier-cell-top">
        <span className={`sc-verdict-dot sc-verdict-${cell.verdict}`} aria-hidden="true">
          {meta.symbol}
        </span>
        <span className={`sc-verdict-text sc-verdict-${cell.verdict}`}>
          {verdictLabel(cell.verdict, shortLocale)}
        </span>
      </span>
      <strong className="sc-frontier-label">{pick(cell.label)}</strong>
      <span className="sc-frontier-metric">{pick(cell.metric)}</span>
    </a>
  );
}

function LadderCard({ ladder }: { ladder: ShowcaseLadder }) {
  const { pick, ui, shortLocale } = useText();
  return (
    <a className="sc-ladder-card" href={`#/ladders/${ladder.id}`} data-ladder-card={ladder.id}>
      <div className="sc-ladder-media">
        <img loading="lazy" src={ladder.hero_image_url} alt={pick(ladder.title)} />
      </div>
      <div className="sc-ladder-body">
        <div className="sc-ladder-top">
          <span className="sc-ladder-num">
            {ui('Ladder', '阶梯')} {ladder.number}
          </span>
          <div className="sc-pills">
            {ladder.modalities.map((mod) => (
              <span className="sc-pill" key={mod}>
                {modalityLabel(mod, shortLocale)}
              </span>
            ))}
          </div>
        </div>
        <h3>{pick(ladder.title)}</h3>
        <p className="sc-ladder-hypothesis">{pick(ladder.hypothesis)}</p>

        {ladder.tasks.length > 0 && (
          <div className="sc-escalation-strip" aria-label={ui('Task escalation', '任务难度递进')}>
            {ladder.tasks.map((task, idx) => (
              <span className="sc-escalation-item" key={task.id}>
                <span className={`sc-verdict sc-verdict-${task.verdict}`}>
                  <span aria-hidden="true">{VERDICT_META[task.verdict].symbol}</span>
                  <span className="sc-task-code-inline">{task.code}</span>{' '}
                  {verdictLabel(task.verdict, shortLocale)}
                </span>
                {idx < ladder.tasks.length - 1 && (
                  <span className="sc-escalation-arrow" aria-hidden="true">
                    →
                  </span>
                )}
              </span>
            ))}
          </div>
        )}

        <div className="sc-ladder-cta">
          <span>
            {ui('Inspect ladder', '进入能力阶梯')} <span aria-hidden="true">→</span>
          </span>
          {ladder.trace_ids.length > 0 && (
            <span className="sc-trace-badge">{ui('Interactive trace', '含交互轨迹')}</span>
          )}
        </div>
      </div>
    </a>
  );
}

export function OverviewView({ data }: { data: ShowcaseData }) {
  const { pick, ui, shortLocale } = useText();
  const ladderMap = useMemo(
    () => new Map(data.ladders.map((ladder) => [ladder.id, ladder])),
    [data.ladders],
  );

  const featured = data.ladders
    .flatMap((ladder) => ladder.tasks)
    .find((t) => t.id === data.hero.featured_task)!;
  const owner = data.ladders.find((ladder) => ladder.tasks.includes(featured))!;
  return (
    <>
      <section className="sc-hero" aria-labelledby="hero-title">
        <div>
          <p className="sc-eyebrow">{pick(data.hero.eyebrow)}</p>
          <h1 id="hero-title">{pick(data.hero.title)}</h1>
          <p className="sc-lede">{pick(data.hero.lede)}</p>
          <div className="sc-actions">
            <a className="sc-btn sc-btn-primary" href="#/ladders">
              {ui('Explore 5 capability ladders', '浏览 5 条能力阶梯')}{' '}
              <span aria-hidden="true">→</span>
            </a>
            <a className="sc-btn" href="#/traces">
              {ui('Inspect 5 interactive traces', '查看 5 条交互轨迹')}
            </a>
          </div>
        </div>
        <a className="sc-feature" href={`#/ladders/${owner.id}?task=${featured.id}`}>
          <img src={featured.input_image_url} alt={pick(featured.input_caption)} />
          <span>{pick(featured.input_caption)}</span>
          <strong>{pick(data.hero.feature_caption)} →</strong>
        </a>
      </section>
      <aside className="sc-reading-note">{pick(data.hero.reading_note)}</aside>
      <section className="sc-section sc-frontier-section" aria-labelledby="frontier-title">
        <div className="sc-section-head">
          <h2 id="frontier-title">
            {ui('What changed as tasks got harder', '提高难度后发生了什么')}
          </h2>
          <p>
            {ui(
              'Choose a result to compare the input, reference and recorded steps.',
              '选择任一结果，对照输入、参考真值与运行步骤。',
            )}
          </p>
        </div>

        <div
          className="sc-frontier-wrap"
          tabIndex={0}
          role="region"
          aria-labelledby="frontier-title"
        >
          <table className="sc-frontier-table">
            <thead>
              <tr>
                <th scope="col">{ui('Capability Ladder', '能力阶梯')}</th>
                <th scope="col">{ui('What worked', '已可胜任')}</th>
                <th scope="col">{ui('Next challenge', '进阶挑战')}</th>
                <th scope="col">{ui('What fell short', '仍有差距')}</th>
              </tr>
            </thead>
            <tbody>
              {data.frontier.map((row) => (
                <tr key={row.ladder_id}>
                  <th scope="row" className="sc-frontier-rowhead">
                    <a href={`#/ladders/${row.ladder_id}`}>
                      <span className="sc-frontier-num">{row.number}</span>
                      <span className="sc-frontier-domain">{pick(row.domain)}</span>
                      <span className="sc-frontier-go" aria-hidden="true">
                        →
                      </span>
                    </a>
                  </th>
                  <td data-col={ui('What worked', '已可胜任')}>
                    <FrontierCellLink ladderId={row.ladder_id} cell={row.solved} />
                  </td>
                  <td data-col={ui('Next challenge', '进阶挑战')}>
                    <FrontierCellLink ladderId={row.ladder_id} cell={row.harder} />
                  </td>
                  <td data-col={ui('What fell short', '仍有差距')}>
                    <FrontierCellLink ladderId={row.ladder_id} cell={row.breaks} />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      <section className="sc-section" aria-labelledby="takeaways-title">
        <div className="sc-section-head">
          <h2 id="takeaways-title">{ui('What the runs revealed', '实验发现了什么')}</h2>
          <p>
            {ui(
              'What the retained trajectories reveal across modalities.',
              '综合跨模态运行结果，总结智能体能做什么、会在哪里失手。',
            )}
          </p>
        </div>
        <div className="sc-takeaways">
          {data.takeaways.map((item) => (
            <article className="sc-takeaway" key={item.id}>
              <span className="sc-takeaway-label">{pick(item.label)}</span>
              <h3>{pick(item.title)}</h3>
              <p>{pick(item.summary)}</p>
              <div className="sc-takeaway-links">
                {item.ladder_ids.map((id) => {
                  const ladder = ladderMap.get(id);
                  return ladder ? (
                    <a key={id} href={`#/ladders/${ladder.id}`}>
                      {ladder.number} · {pick(ladder.short_title)} →
                    </a>
                  ) : null;
                })}
              </div>
            </article>
          ))}
        </div>
      </section>

      <section className="sc-section" aria-labelledby="traces-strip-title">
        <div className="sc-section-head">
          <h2 id="traces-strip-title">{ui('Interactive traces', '交互轨迹')}</h2>
          <p>
            {ui(
              'Inspect the method and compare the result in each task.',
              '逐步查看求解过程，在对应任务中对照结果。',
            )}
          </p>
        </div>
        <div className="sc-trace-grid">
          {data.traces.map((trace) => (
            <a
              className="sc-trace-card"
              href={`#/traces/${trace.id}`}
              key={trace.id}
              data-trace-card={trace.id}
            >
              <div className="sc-trace-media">
                <img loading="lazy" src={trace.poster_url} alt={pick(trace.title)} />
              </div>
              <div className="sc-trace-body">
                <div className="sc-trace-badges">
                  <span className={`sc-verdict sc-verdict-${trace.verdict}`}>
                    <span aria-hidden="true">{VERDICT_META[trace.verdict].symbol}</span>
                    {verdictLabel(trace.verdict, shortLocale)}
                  </span>
                  <span className="sc-model-pill sc-model-pill-dark">
                    {formatModelLabel(trace.model, shortLocale)}
                  </span>
                </div>
                <h3>{pick(trace.title)}</h3>
                <p className="sc-trace-strategy">{pick(trace.strategy)}</p>
                <span className="sc-trace-meta">
                  {trace.modalities.map((mod) => modalityLabel(mod, shortLocale)).join(' · ')} ·{' '}
                  {trace.beats_count}{' '}
                  {trace.resource_url ? ui('chapters →', '章 →') : ui('steps →', '步 →')}
                </span>
              </div>
            </a>
          ))}
        </div>
      </section>
    </>
  );
}

export function LaddersIndexView({ data }: { data: ShowcaseData }) {
  const { ui } = useText();
  return (
    <div className="sc-traces-page">
      <div className="sc-page-intro">
        <p className="sc-eyebrow">{ui('Capability Ladders', '能力阶梯')}</p>
        <h1>{ui('Five medical imaging capability ladders', '5 条医学影像能力阶梯')}</h1>
        <p>
          {ui(
            'Choose a question to compare inputs, reference evidence and recorded steps.',
            '按阶梯深入每类影像任务，对比原始输入、参考真值、定量指标与智能体分步求解轨迹。',
          )}
        </p>
      </div>
      <div className="sc-ladder-grid">
        {data.ladders.map((ladder) => (
          <LadderCard key={ladder.id} ladder={ladder} />
        ))}
      </div>
    </div>
  );
}

function TaskArticle({
  task,
  traces,
  onOpenImage,
}: {
  task: ShowcaseTask;
  traces: ShowcaseTrace[];
  onOpenImage: (url: string, alt: string, caption: string) => void;
}) {
  const { pick, ui, shortLocale } = useText();
  const [selectedTraceId, setSelectedTraceId] = useState<string>(traces[0]?.id ?? '');
  const activeTrace = traces.find((t) => t.id === selectedTraceId) ?? traces[0];
  const hasTrajectorySection = traces.length > 0 || task.trajectories.length > 0;

  return (
    <article className="sc-task-card" id={`task-${task.id}`} data-task={task.id} tabIndex={-1}>
      <header className="sc-task-header">
        <div className="sc-task-badges">
          <span className="sc-task-code">{task.code}</span>

          <span className={`sc-verdict sc-verdict-${task.verdict}`}>
            <span aria-hidden="true">{VERDICT_META[task.verdict].symbol}</span>
            {verdictLabel(task.verdict, shortLocale)}
          </span>
        </div>
        <h2>{pick(task.title)}</h2>
        <p className="sc-task-hypothesis">{pick(task.hypothesis)}</p>
      </header>

      <div
        className="sc-brief-grid"
        aria-label={ui('Input and ground truth brief', '输入与参考真值对照')}
      >
        <figure className="sc-brief-card">
          <div className="sc-brief-head">
            <span className="sc-brief-kicker">{ui('Task & Input', '任务与输入')}</span>
            <span className="sc-brief-tag">{ui('Available during run', '运行时可见')}</span>
          </div>
          <p className="sc-brief-text">{pick(task.input_brief)}</p>
          <button
            type="button"
            className="sc-brief-media"
            onClick={() =>
              onOpenImage(
                task.input_image_url,
                `${task.code} · ${ui('Task & Input', '任务与输入')}`,
                pick(task.input_caption),
              )
            }
            aria-label={
              ui('Enlarge input visual: ', '放大查看输入图像：') + pick(task.input_caption)
            }
          >
            <img loading="lazy" src={task.input_image_url} alt={pick(task.input_caption)} />
            <span className="sc-figure-zoom">{ui('Enlarge ↗', '放大 ↗')}</span>
          </button>
          <figcaption>{pick(task.input_caption)}</figcaption>
        </figure>

        <figure className="sc-brief-card sc-brief-card-gt">
          <div className="sc-brief-head">
            <span className="sc-brief-kicker sc-brief-kicker-gt">
              {ui('Reference & scoring', '参考真值与评分')}
            </span>
            <span className="sc-gt-pill">
              <span aria-hidden="true">◆</span> {ui('Post-run review', '事后复核')}
            </span>
          </div>
          <p className="sc-brief-text">{pick(task.gt_brief)}</p>
          <details className="sc-reveal">
            <summary>{ui('Reveal comparison', '展开对照图')}</summary>
            <button
              type="button"
              className="sc-brief-media"
              onClick={() =>
                onOpenImage(
                  task.gt_image_url,
                  `${task.code} · ${ui('Reference & scoring', '参考真值与评分')}`,
                  pick(task.gt_caption),
                )
              }
              aria-label={
                ui('Enlarge ground truth visual: ', '放大查看参考真值图像：') +
                pick(task.gt_caption)
              }
            >
              <img loading="lazy" src={task.gt_image_url} alt={pick(task.gt_caption)} />
              <span className="sc-figure-zoom">{ui('Enlarge ↗', '放大 ↗')}</span>
            </button>
            <p>{pick(task.gt_caption)}</p>
          </details>
        </figure>
      </div>

      {task.context.length > 0 && (
        <details className="sc-drawer">
          <summary>
            {ui('Compare the kidney slide at two scales', '对照两个尺度下的肾脏切片')}
          </summary>
          <div className="sc-figures">
            {task.context.map((item) => (
              <figure className="sc-figure" key={item.image_url}>
                <button
                  type="button"
                  className="sc-figure-btn"
                  onClick={() => onOpenImage(item.image_url, pick(task.title), pick(item.caption))}
                >
                  <img src={item.image_url} alt={pick(item.caption)} loading="lazy" />
                </button>
                <figcaption>{pick(item.caption)}</figcaption>
              </figure>
            ))}
          </div>
        </details>
      )}
      {task.metrics.rows.length > 0 && (
        <div
          className="sc-table-wrap sc-task-metrics"
          tabIndex={0}
          role="region"
          aria-label={pick(task.metrics.caption)}
        >
          <table className="sc-table">
            <caption>{pick(task.metrics.caption)}</caption>
            <thead>
              <tr>
                {task.metrics.headers.map((header, hIndex) => (
                  <th scope="col" key={hIndex}>
                    {pick(header)}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {task.metrics.rows.map((row, rIndex) => (
                <tr key={rIndex}>
                  {row.map((cell, cIndex) => (
                    <td key={cIndex}>{pick(cell)}</td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {hasTrajectorySection && (
        <section className="sc-task-trajectory">
          <div className="sc-trajectory-head">
            <h3>{ui('How the agent worked', '智能体如何求解')}</h3>
          </div>

          {activeTrace && (
            <div className="sc-task-trace-block">
              {traces.length > 1 && (
                <div
                  className="sc-trace-switcher"
                  role="group"
                  aria-label={ui('Switch interactive trace', '切换交互轨迹')}
                >
                  {traces.map((trace) => (
                    <button
                      type="button"
                      key={trace.id}
                      className="sc-trace-tab"
                      aria-pressed={trace.id === activeTrace.id}
                      onClick={() => setSelectedTraceId(trace.id)}
                    >
                      <span
                        className={`sc-verdict-dot sc-verdict-${trace.verdict}`}
                        aria-hidden="true"
                      >
                        {VERDICT_META[trace.verdict].symbol}
                      </span>{' '}
                      {pick(trace.title)}
                    </button>
                  ))}
                </div>
              )}
              {task.trajectories.length ? (
                <details>
                  <summary>
                    {ui('Related MRI trace', '相关 MRI 轨迹')} · {pick(activeTrace.title)}
                  </summary>
                  <TraceHost key={activeTrace.id} trace={activeTrace} onOpenImage={onOpenImage} />
                </details>
              ) : (
                <TraceHost key={activeTrace.id} trace={activeTrace} onOpenImage={onOpenImage} />
              )}
            </div>
          )}

          {task.trajectories.length > 0 && (
            <TrajectoryStoryboard
              trajectories={task.trajectories}
              locale={shortLocale}
              onOpenImage={onOpenImage}
            />
          )}
        </section>
      )}

      <aside className={`sc-task-takeaway sc-verdict-border-${task.verdict}`}>
        <span className="sc-task-takeaway-label">{ui('Task takeaway', '本任务核心结论')}</span>
        <p>{pick(task.takeaway)}</p>
      </aside>
    </article>
  );
}

export function LadderDetailView({
  data,
  ladder,
  taskId,
}: {
  data: ShowcaseData;
  ladder: ShowcaseLadder;
  taskId?: string;
}) {
  const { pick, ui, shortLocale } = useText();
  const [lightboxImage, setLightboxImage] = useState<LightboxImage | null>(null);
  const openImage = useCallback((url: string, alt: string, caption: string) => {
    setLightboxImage({ url, alt, caption });
  }, []);

  const traceById = useMemo(() => new Map(data.traces.map((t) => [t.id, t])), [data.traces]);
  const datasets = useMemo(
    () =>
      ladder.dataset_ids
        .map((id) => data.datasets.find((d) => d.id === id))
        .filter((d): d is ShowcaseDataset => d !== undefined),
    [data.datasets, ladder.dataset_ids],
  );

  const idx = data.ladders.findIndex((s) => s.id === ladder.id);
  const prev = idx > 0 ? data.ladders[idx - 1] : undefined;
  const next = idx >= 0 && idx < data.ladders.length - 1 ? data.ladders[idx + 1] : undefined;

  useEffect(() => {
    if (!taskId) return;
    const raf = requestAnimationFrame(() => {
      const target = document.getElementById(`task-${taskId}`);
      target?.focus({ preventScroll: true });
      target?.scrollIntoView({ behavior: 'instant', block: 'start' });
    });
    return () => cancelAnimationFrame(raf);
  }, [ladder.id, taskId]);

  return (
    <article className="sc-ladder-page" data-ladder={ladder.id}>
      <p className="sc-breadcrumb">
        <a href="#/ladders">{ui('Ladders', '能力阶梯')}</a>
        <span aria-hidden="true">/</span>
        <span>
          {ladder.number} · {pick(ladder.short_title)}
        </span>
      </p>

      <header className="sc-ladder-header">
        <div className="sc-ladder-header-meta">
          <span className="sc-ladder-badge">
            {ui('Ladder', '阶梯')} {ladder.number}
          </span>
          <div className="sc-pills">
            {ladder.modalities.map((mod) => (
              <span className="sc-pill" key={mod}>
                {modalityLabel(mod, shortLocale)}
              </span>
            ))}
          </div>
        </div>
        <h1>{pick(ladder.title)}</h1>

        <div className="sc-hypothesis-callout">
          <span className="sc-hypothesis-label">{ui('Hypothesis', '核心研究假设')}</span>
          <p>{pick(ladder.hypothesis)}</p>
        </div>

        <p className="sc-ladder-summary">{pick(ladder.summary)}</p>

        {ladder.tasks.length > 0 && (
          <nav
            className="sc-task-jumpbar"
            aria-label={ui('Task escalation quick jump', '任务阶梯快速跳转')}
          >
            {ladder.tasks.map((task, tIdx) => (
              <span className="sc-jumpbar-item" key={task.id}>
                <a
                  className={`sc-jump-chip sc-verdict-tint-${task.verdict}`}
                  href={`#/ladders/${ladder.id}?task=${encodeURIComponent(task.id)}`}
                  aria-current={taskId === task.id ? 'location' : undefined}
                  onClick={(event) => {
                    const target = document.getElementById(`task-${task.id}`);
                    if (target && taskId === task.id) {
                      event.preventDefault();
                      target.focus({ preventScroll: true });
                      target.scrollIntoView({ behavior: 'instant', block: 'start' });
                    }
                  }}
                >
                  <span className={`sc-verdict-dot sc-verdict-${task.verdict}`} aria-hidden="true">
                    {VERDICT_META[task.verdict].symbol}
                  </span>
                  <strong>{task.code}</strong>
                  <span>{pick(task.title)}</span>
                </a>
                {tIdx < ladder.tasks.length - 1 && (
                  <span className="sc-jumpbar-arrow" aria-hidden="true">
                    →
                  </span>
                )}
              </span>
            ))}
          </nav>
        )}
      </header>

      <div className="sc-task-stack">
        {ladder.tasks.map((task) => {
          const taskTraces = task.trace_ids
            .map((id) => traceById.get(id))
            .filter((t): t is ShowcaseTrace => t !== undefined);
          return (
            <TaskArticle key={task.id} task={task} traces={taskTraces} onOpenImage={openImage} />
          );
        })}
      </div>

      <aside className="sc-limits">
        <h2>{ui('Scope & limits', '适用边界与局限')}</h2>
        <ul>
          {ladder.limits.map((limit, index) => (
            <li key={index}>{pick(limit)}</li>
          ))}
        </ul>
      </aside>

      <details className="sc-drawer">
        <summary>
          {ui('Datasets, protocols & GitHub provenance', '数据集、冻结协议与 GitHub 溯源记录')}
        </summary>
        <div className="sc-drawer-body">
          {datasets.length > 0 && (
            <>
              <h3>{ui('Imaging datasets used', '所用医学影像数据集')}</h3>
              <div className="sc-link-list">
                {datasets.map((dataset) => (
                  <a
                    className="sc-link-chip"
                    href={`#/datasets/${encodeURIComponent(dataset.id)}`}
                    key={dataset.id}
                  >
                    {pick(dataset.title)} →
                  </a>
                ))}
              </div>
            </>
          )}
          <h3>{ui('Retained records on GitHub', 'GitHub 保留的原始记录')}</h3>
          <div className="sc-link-list">
            {ladder.provenance.map((link) => (
              <a
                className="sc-link-chip"
                href={link.url}
                target="_blank"
                rel="noopener noreferrer"
                key={link.path}
              >
                {pick(link.label)} ↗
              </a>
            ))}
          </div>
        </div>
      </details>

      <nav className="sc-ladder-nav" aria-label={ui('Ladder navigation', '阶梯前后导航')}>
        {prev ? (
          <a href={`#/ladders/${prev.id}`}>
            <small>← {ui('Previous ladder', '上一条阶梯')}</small>
            <strong>
              {prev.number} · {pick(prev.short_title)}
            </strong>
          </a>
        ) : (
          <a href="#/ladders">
            <small>← {ui('All ladders', '全部阶梯')}</small>
            <strong>{ui('Back to capability ladders', '返回能力阶梯列表')}</strong>
          </a>
        )}
        {next ? (
          <a href={`#/ladders/${next.id}`}>
            <small>{ui('Next ladder', '下一条阶梯')} →</small>
            <strong>
              {next.number} · {pick(next.short_title)}
            </strong>
          </a>
        ) : (
          <a href="#/traces">
            <small>{ui('Interactive traces', '交互轨迹')} →</small>
            <strong>{ui('Explore all 5 traces', '查看全部 5 条交互轨迹')}</strong>
          </a>
        )}
      </nav>

      <LightboxDialog image={lightboxImage} onClose={() => setLightboxImage(null)} />
    </article>
  );
}

export function TracesView({ data, traceId }: { data: ShowcaseData; traceId?: string }) {
  const { pick, ui, shortLocale } = useText();
  const [image, setImage] = useState<LightboxImage | null>(null);
  const active = data.traces.find((t) => t.id === traceId) ?? data.traces[0]!;
  const owningLadder = data.ladders.find((s) => s.id === active.ladder_id);

  return (
    <div className="sc-traces-page" data-active-trace={active.id}>
      <div className="sc-page-intro">
        <p className="sc-eyebrow">{ui('Recorded runs', '运行记录')}</p>
        <h1>{ui('Interactive traces', '交互轨迹')}</h1>
        <p>
          {ui(
            'Follow the recorded method. Open the task for scoring and a separate reference comparison.',
            '逐步回看求解过程；进入对应任务可查看评分与参考对照图。',
          )}
        </p>
      </div>

      <div className="sc-trace-selector" role="group" aria-label={ui('Choose a trace', '选择轨迹')}>
        {data.traces.map((trace) => (
          <button
            type="button"
            key={trace.id}
            className="sc-trace-pick"
            data-trace-pick={trace.id}
            aria-pressed={trace.id === active.id}
            onClick={() => {
              location.hash = `#/traces/${trace.id}`;
            }}
          >
            <span className="sc-trace-pick-top">
              <small>
                {trace.modalities.map((mod) => modalityLabel(mod, shortLocale)).join(' · ')}
              </small>
              <span className={`sc-verdict-dot sc-verdict-${trace.verdict}`} aria-hidden="true">
                {VERDICT_META[trace.verdict].symbol}
              </span>
            </span>
            <strong>{pick(trace.title)}</strong>
            <span className="sc-trace-pick-model">
              {formatModelLabel(trace.model, shortLocale)}
            </span>
          </button>
        ))}
      </div>

      <section className="sc-trace-context">
        <div>
          <div className="sc-trace-badges">
            <span className={`sc-verdict sc-verdict-${active.verdict}`}>
              <span aria-hidden="true">{VERDICT_META[active.verdict].symbol}</span>
              {verdictLabel(active.verdict, shortLocale)}
            </span>
            <span className="sc-model-pill">{formatModelLabel(active.model, shortLocale)}</span>
          </div>
          <h2>{pick(active.title)}</h2>
          <p>{pick(active.summary)}</p>
        </div>
        <div className="sc-trace-side">
          {owningLadder && (
            <a
              className="sc-btn sc-btn-primary"
              href={`#/ladders/${owningLadder.id}?task=${encodeURIComponent(active.task_id)}`}
            >
              {ui('View in ladder context', '在能力阶梯中查看')} →
            </a>
          )}
          {active.provenance.map((link) => (
            <a
              className="sc-link-chip"
              href={link.url}
              target="_blank"
              rel="noopener noreferrer"
              key={link.path}
            >
              {pick(link.label)} ↗
            </a>
          ))}
        </div>
      </section>

      <TraceHost
        key={active.id}
        trace={active}
        onOpenImage={(url, alt, caption) => setImage({ url, alt, caption })}
      />
      <LightboxDialog image={image} onClose={() => setImage(null)} />
    </div>
  );
}

function modalityGroup(modalityEn: string): string {
  const lower = modalityEn.toLowerCase();
  if (lower.includes('histopathology') || lower.includes('microscopy')) return 'pathology';
  if (lower.includes('ultrasound')) return 'ultrasound';
  if (lower.includes('mri') || lower.includes('mra')) return 'mri';
  if (lower.includes('ct') || lower.includes('cbct') || lower.includes('cta')) return 'ct';
  return 'other';
}

export function DatasetsView({ data, datasetId }: { data: ShowcaseData; datasetId?: string }) {
  const { pick, ui } = useText();
  const [search, setSearch] = useState('');
  const [modality, setModality] = useState('all');
  const [lightboxImage, setLightboxImage] = useState<LightboxImage | null>(null);
  const ladderMap = useMemo(() => new Map(data.ladders.map((s) => [s.id, s])), [data.ladders]);

  if (datasetId) {
    const dataset = data.datasets.find((d) => d.id === datasetId);
    if (!dataset) {
      return (
        <div className="sc-dataset-detail">
          <h1>{ui('Dataset not found', '未找到该数据集')}</h1>
          <p>
            <a href="#/datasets">← {ui('Back to all active datasets', '返回数据集列表')}</a>
          </p>
        </div>
      );
    }
    const inputPanels = dataset.panels.filter((p) => p.role === 'input');
    const refPanels = dataset.panels.filter((p) => p.role === 'reference');
    const openPanel = (url: string, caption: BilingualText) =>
      setLightboxImage({ url, alt: pick(dataset.title), caption: pick(caption) });

    return (
      <article className="sc-dataset-detail" data-dataset={dataset.id}>
        <p className="sc-breadcrumb">
          <a href="#/datasets">{ui('Datasets', '数据集')}</a>
          <span aria-hidden="true">/</span>
          <span>{pick(dataset.title)}</span>
        </p>
        <div className="sc-pills">
          <span className="sc-pill">{pick(dataset.modality)}</span>
        </div>
        <h1>{pick(dataset.title)}</h1>
        <p className="sc-lede">{pick(dataset.summary)}</p>

        {inputPanels.length > 0 && (
          <section className="sc-prose-section">
            <h2>{ui('Source input snapshot', '原始输入样本预览')}</h2>
            <div className="sc-figures">
              {inputPanels
                .filter((p): p is typeof p & { image_url: string } => Boolean(p.image_url))
                .map((p) => (
                  <figure className="sc-figure" key={p.image_url}>
                    <button
                      type="button"
                      className="sc-figure-btn"
                      onClick={() => openPanel(p.image_url, p.caption)}
                      aria-label={ui('Enlarge figure: ', '放大查看图像：') + pick(dataset.title)}
                    >
                      <img loading="lazy" src={p.image_url} alt={pick(dataset.title)} />
                      <span className="sc-figure-zoom">{ui('Enlarge ↗', '放大 ↗')}</span>
                    </button>
                    <figcaption>{pick(p.caption)}</figcaption>
                  </figure>
                ))}
            </div>
          </section>
        )}

        {refPanels.length > 0 && (
          <details className="sc-drawer">
            <summary>{ui('Reveal ground truth / source reference', '展开参考标注与真值')}</summary>
            <div className="sc-drawer-body">
              <p>{pick(dataset.reference_note)}</p>
              <div className="sc-figures">
                {refPanels
                  .filter((p): p is typeof p & { image_url: string } => Boolean(p.image_url))
                  .map((p) => (
                    <figure className="sc-figure" key={p.image_url}>
                      <button
                        type="button"
                        className="sc-figure-btn"
                        onClick={() => openPanel(p.image_url, p.caption)}
                        aria-label={ui('Enlarge figure: ', '放大查看图像：') + pick(dataset.title)}
                      >
                        <img loading="lazy" src={p.image_url} alt={pick(dataset.title)} />
                        <span className="sc-figure-zoom">{ui('Enlarge ↗', '放大 ↗')}</span>
                      </button>
                      <figcaption>{pick(p.caption)}</figcaption>
                    </figure>
                  ))}
              </div>
              {refPanels
                .filter((p) => p.text)
                .map((p, idx) => (
                  <pre key={idx}>{p.text}</pre>
                ))}
            </div>
          </details>
        )}

        <div className="sc-meta-grid">
          <div className="sc-meta-box">
            <h2>{ui('Sample unit', '样本单位')}</h2>
            <p>{pick(dataset.sample_unit)}</p>
          </div>
          <div className="sc-meta-box">
            <h2>{ui('Original images', '原始影像')}</h2>
            <p>{pick(dataset.image_description)}</p>
          </div>
          <div className="sc-meta-box">
            <h2>{ui('Annotations & reference', '标注与参考标准')}</h2>
            <p>{pick(dataset.annotation_description)}</p>
          </div>
          <div className="sc-meta-box">
            <h2>{ui('Reference limits & terms', '参考边界与许可条款')}</h2>
            <p>
              {pick(dataset.reference_note)} {pick(dataset.terms_note)}
            </p>
          </div>
        </div>

        <section className="sc-prose-section">
          <h2>{ui('Related ladders', '相关能力阶梯')}</h2>
          <div className="sc-link-list">
            {dataset.ladder_ids.map((id) => {
              const ladder = ladderMap.get(id);
              return ladder ? (
                <a className="sc-link-chip" href={`#/ladders/${ladder.id}`} key={id}>
                  {ladder.number} · {pick(ladder.short_title)} →
                </a>
              ) : null;
            })}
          </div>
        </section>

        <section className="sc-prose-section">
          <h2>{ui('Source & provenance links', '来源与溯源链接')}</h2>
          <div className="sc-link-list">
            {dataset.links.map((link) => (
              <a
                className="sc-link-chip"
                href={link.url}
                target="_blank"
                rel="noopener noreferrer"
                key={link.url}
              >
                {pick(link.label)} ↗
              </a>
            ))}
          </div>
        </section>

        <LightboxDialog image={lightboxImage} onClose={() => setLightboxImage(null)} />
      </article>
    );
  }

  const query = search.trim().toLowerCase();
  const filtered = data.datasets.filter((d) => {
    if (modality !== 'all' && modalityGroup(d.modality.en) !== modality) return false;
    if (!query) return true;
    return [d.title.en, d.title.zh, d.modality.en, d.modality.zh, d.summary.en, d.summary.zh]
      .join(' ')
      .toLowerCase()
      .includes(query);
  });

  const filters: [string, string, string][] = [
    ['all', 'All', '全部'],
    ['ct', 'CT / CBCT', 'CT / CBCT'],
    ['mri', 'MRI / MRA', 'MRI / MRA'],
    ['ultrasound', 'Ultrasound', '超声'],
    ['pathology', 'Histopathology', '显微病理'],
  ];

  return (
    <div className="sc-datasets-page">
      <div className="sc-page-intro">
        <p className="sc-eyebrow">{ui('Imaging sources', '医学影像来源')}</p>
        <h1>{ui('Datasets', '数据集')}</h1>
        <p>
          {ui(
            `${data.datasets.length} dataset records from the research groups, including related studies. Some previews are local only.`,
            `共 ${data.datasets.length} 个数据集记录，包含相关研究。部分预览仅限本地。`,
          )}
        </p>
      </div>

      <div className="sc-filter-bar">
        <input
          type="search"
          aria-label={ui('Search datasets', '搜索数据集')}
          placeholder={ui('Search by name or modality…', '按名称或模态搜索…')}
          value={search}
          onChange={(event) => setSearch(event.target.value)}
        />
        <div
          className="sc-filter-pills"
          role="group"
          aria-label={ui('Filter by modality', '按影像模态筛选')}
        >
          {filters.map(([key, en, zh]) => (
            <button
              type="button"
              key={key}
              className="sc-filter-pill"
              data-modality-filter={key}
              aria-pressed={modality === key}
              onClick={() => setModality(key)}
            >
              {ui(en, zh)}
            </button>
          ))}
        </div>
      </div>

      {filtered.length > 0 ? (
        <div className="sc-dataset-grid">
          {filtered.map((dataset) => (
            <a
              className="sc-dataset-card"
              href={`#/datasets/${encodeURIComponent(dataset.id)}`}
              key={dataset.id}
              data-dataset-card={dataset.id}
            >
              {dataset.preview_url && (
                <div className="sc-dataset-thumb">
                  <img loading="lazy" src={dataset.preview_url} alt={pick(dataset.title)} />
                </div>
              )}
              <div className="sc-dataset-body">
                <div className="sc-pills">
                  <span className="sc-pill">{pick(dataset.modality)}</span>
                </div>
                <h3>{pick(dataset.title)}</h3>
                <p>{pick(dataset.summary)}</p>
              </div>
            </a>
          ))}
        </div>
      ) : (
        <p className="sc-empty-state" role="status">
          {ui('No matching datasets.', '没有匹配的数据集。')}
        </p>
      )}
    </div>
  );
}

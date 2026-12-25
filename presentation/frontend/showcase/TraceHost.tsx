import { lazy, Suspense, useEffect, useMemo, useState } from 'react';
import type { NativeTracePlan, NativeTraceView, ShowcaseTrace } from '../contracts.generated';
import type { VisualEntry } from '../task-visuals/types';
import { useLocale } from '../locale';
import { TrajectoryStoryboard, type TrajectoryStoryboardProps } from './TrajectoryStoryboard';

const NativeTraceReader = lazy(() =>
  import('../explainers/shell/NativeTraceReader').then((m) => ({ default: m.NativeTraceReader })),
);

interface TracePayload {
  plan: NativeTracePlan;
  view: NativeTraceView;
}

const cache = new Map<string, TracePayload>();

export function TraceHost({
  trace,
  onOpenImage,
}: {
  trace: ShowcaseTrace;
  onOpenImage: TrajectoryStoryboardProps['onOpenImage'];
}) {
  const { locale } = useLocale();
  const replay = (
    <TrajectoryStoryboard
      trajectories={[trace.replay]}
      locale={locale === 'zh-CN' ? 'zh' : 'en'}
      onOpenImage={onOpenImage}
    />
  );
  if (!trace.resource_url) return replay;
  return <NativeHost trace={trace} url={trace.resource_url} fallback={replay} />;
}

function formatTraceError(message: string, isZh: boolean): string {
  if (!isZh) return message;
  const responseMatch = /^Trace response (\d+)$/.exec(message);
  if (responseMatch) return `轨迹响应异常（${responseMatch[1]}）`;
  if (message === 'Incompatible trace') return '轨迹数据格式不兼容';
  if (message === 'Unable to load trace') return '轨迹加载失败';
  return message;
}

function NativeHost({
  trace,
  url,
  fallback,
}: {
  trace: ShowcaseTrace;
  url: string;
  fallback: React.ReactNode;
}) {
  const { locale } = useLocale();
  const isZh = locale === 'zh-CN';
  const ui = (en: string, zh: string) => (isZh ? zh : en);
  const [resource, setResource] = useState<TracePayload | undefined>(() => cache.get(url));
  const [error, setError] = useState<string>('');
  const [retry, setRetry] = useState(0);
  useEffect(() => {
    const cached = cache.get(url);
    if (cached) {
      setResource(cached);
      setError('');
      return;
    }
    const controller = new AbortController();
    setResource(undefined);
    setError('');
    fetch(url, { signal: controller.signal })
      .then((response) => {
        if (!response.ok) throw new Error(`Trace response ${response.status}`);
        return response.json() as Promise<TracePayload>;
      })
      .then((loaded) => {
        if (controller.signal.aborted) return;
        if (
          loaded?.plan?.id !== trace.story_id ||
          loaded.view?.family !== 'native-trace' ||
          !loaded.view.payload
        )
          throw new Error('Incompatible trace');
        cache.set(url, loaded);
        setResource(loaded);
      })
      .catch((err: unknown) => {
        if (!controller.signal.aborted) {
          setError(err instanceof Error ? err.message : 'Unable to load trace');
        }
      });
    return () => controller.abort();
  }, [url, retry, trace.story_id]);

  const entry = useMemo<VisualEntry>(
    () => ({
      role: 'task',
      illustration: {
        kind: 'native_trace',
        input: trace.title.en,
        output: trace.summary.en,
        caption: trace.summary.en,
        story_id: trace.story_id,
      },
    }),
    [trace],
  );

  return (
    <div className="sc-trace-host" data-trace-host={trace.id}>
      {error ? (
        <div className="sc-trace-error" role="alert">
          {ui('Unable to load interactive trace: ', '无法加载交互轨迹：')}
          {formatTraceError(error, isZh)}
          <button type="button" onClick={() => setRetry((n) => n + 1)}>
            {ui('Retry', '重试')}
          </button>
          {fallback}
        </div>
      ) : !resource ? (
        <div className="sc-trace-loading" role="status">
          {ui('Loading interactive native trace…', '正在加载原始坐标交互轨迹…')}
        </div>
      ) : (
        <Suspense
          fallback={
            <div className="sc-trace-loading" role="status">
              {ui('Initializing trace viewer…', '正在初始化轨迹查看器…')}
            </div>
          }
        >
          <NativeTraceReader
            key={trace.id}
            chapterNotes={trace.notes}
            entry={entry}
            plan={resource.plan}
            view={resource.view}
          />
        </Suspense>
      )}
    </div>
  );
}

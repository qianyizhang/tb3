import './showcase/showcase.css';
import { Component, useEffect, useRef, useState, type ErrorInfo, type ReactNode } from 'react';
import { createRoot } from 'react-dom/client';
import type { ShowcaseData } from './contracts.generated';
import { LocaleProvider, useLocale } from './locale';
import {
  DatasetsView,
  LadderDetailView,
  LaddersIndexView,
  OverviewView,
  TracesView,
} from './showcase/views';

type Route =
  | { page: 'overview' }
  | { page: 'ladders'; id?: string; taskId?: string }
  | { page: 'traces'; id?: string }
  | { page: 'datasets'; id?: string };

function parseHash(hash: string): Route {
  const raw = hash.replace(/^#\/?/, '');
  const [pathPart, queryPart = ''] = raw.split('?', 2);
  const clean = pathPart.replace(/\/+$/, '');
  if (!clean) return { page: 'overview' };
  const [section, rest] = clean.split('/', 2);
  const id = rest ? rest : undefined;
  const params = new URLSearchParams(queryPart);
  const taskId = params.get('task') || undefined;
  if (section === 'ladders') {
    return { page: 'ladders', id, taskId };
  }
  if (section === 'traces') return { page: 'traces', id };
  if (section === 'datasets') return { page: 'datasets', id };
  return { page: 'overview' };
}

function ShowcaseApp() {
  const { locale, setLocale } = useLocale();
  const isZh = locale === 'zh-CN';
  const [data, setData] = useState<ShowcaseData>();
  const [failed, setFailed] = useState(false);
  const [route, setRoute] = useState<Route>(() => parseHash(location.hash));
  const main = useRef<HTMLElement>(null);

  useEffect(() => {
    const controller = new AbortController();
    fetch('./data/showcase.json', { signal: controller.signal })
      .then((res) => {
        if (!res.ok) throw new Error(`Showcase response ${res.status}`);
        return res.json() as Promise<unknown>;
      })
      .then((raw) => {
        const value = raw as Partial<ShowcaseData> | null;
        if (
          value?.schema_version !== 2 ||
          !value.hero?.featured_task ||
          !Array.isArray(value.ladders) ||
          !value.ladders.length ||
          !Array.isArray(value.traces) ||
          !value.traces.length ||
          !Array.isArray(value.datasets) ||
          !Array.isArray(value.frontier) ||
          !Array.isArray(value.takeaways)
        ) {
          throw new Error('Incompatible showcase data');
        }
        setData(value as ShowcaseData);
      })
      .catch(() => {
        if (!controller.signal.aborted) setFailed(true);
      });
    return () => controller.abort();
  }, []);

  useEffect(() => {
    const onHash = () => {
      const next = parseHash(location.hash);
      setRoute(next);
      if (!(next.page === 'ladders' && next.taskId)) {
        window.scrollTo({ top: 0, behavior: 'auto' });
      }
    };
    window.addEventListener('hashchange', onHash);
    return () => window.removeEventListener('hashchange', onHash);
  }, []);

  useEffect(() => {
    const description = isZh
      ? '沿着五条医学影像能力阶梯，检验编程智能体在 3D CT、MRI、冠脉造影、数字病理与心脏超声中的真实能力边界。'
      : 'Follow the search for a medical imaging benchmark task that challenges AI agents across 3D CT, MRI, and pathology.';
    document.querySelector('meta[name="description"]')?.setAttribute('content', description);

    const base = isZh ? 'TB3 医学影像研究展示' : 'TB3 Medical Showcase';
    if (!data) {
      document.title = base;
      return;
    }
    if (route.page === 'ladders' && route.id) {
      const ladder = data.ladders.find((s) => s.id === route.id);
      if (ladder) {
        document.title = `${isZh ? ladder.short_title.zh : ladder.short_title.en} · ${base}`;
        return;
      }
    }
    if (route.page === 'ladders') {
      document.title = `${isZh ? '能力阶梯' : 'Capability Ladders'} · ${base}`;
      return;
    }
    if (route.page === 'traces') {
      const trace = route.id ? data.traces.find((t) => t.id === route.id) : undefined;
      document.title = `${trace ? (isZh ? trace.title.zh : trace.title.en) : isZh ? '交互轨迹' : 'Interactive Traces'} · ${base}`;
      return;
    }
    if (route.page === 'datasets') {
      const dataset = route.id ? data.datasets.find((d) => d.id === route.id) : undefined;
      document.title = `${dataset ? (isZh ? dataset.title.zh : dataset.title.en) : isZh ? '数据集' : 'Datasets'} · ${base}`;
      return;
    }
    document.title = base;
  }, [data, route, isZh]);

  const activeLadder =
    data && route.page === 'ladders' && route.id
      ? data.ladders.find((s) => s.id === route.id)
      : undefined;

  return (
    <>
      <a
        className="skip-link"
        href="#main"
        onClick={(event) => {
          event.preventDefault();
          main.current?.focus();
        }}
      >
        {isZh ? '跳到正文' : 'Skip to content'}
      </a>
      <header className="sc-header">
        <a className="sc-brand" href="#/">
          {isZh ? 'TB3 医学影像研究展示' : 'TB3 Medical Showcase'}
        </a>
        <nav className="sc-nav" aria-label={isZh ? '主导航' : 'Primary navigation'}>
          <a href="#/" aria-current={route.page === 'overview' ? 'page' : undefined}>
            {isZh ? '概览' : 'Overview'}
          </a>
          <a href="#/ladders" aria-current={route.page === 'ladders' ? 'page' : undefined}>
            {isZh ? '能力阶梯' : 'Ladders'}
          </a>
          <a href="#/traces" aria-current={route.page === 'traces' ? 'page' : undefined}>
            {isZh ? '交互轨迹' : 'Traces'}
          </a>
          <a href="#/datasets" aria-current={route.page === 'datasets' ? 'page' : undefined}>
            {isZh ? '数据集' : 'Datasets'}
          </a>
        </nav>
        <div className="sc-tools">
          <a className="sc-back-link" href="https://qianyizhang.github.io/">
            {isZh ? '← 项目索引' : '← Projects'}
          </a>
          <button
            type="button"
            className="sc-lang-btn"
            aria-label={isZh ? 'Switch language to English' : '切换为中文'}
            onClick={() => setLocale(isZh ? 'en' : 'zh-CN')}
          >
            {isZh ? 'EN' : '中文'}
          </button>
        </div>
      </header>

      <main className="sc-main" id="main" ref={main} tabIndex={-1}>
        {failed ? (
          <section className="sc-hero" role="alert">
            <h1>{isZh ? '无法加载展示数据' : 'Unable to load showcase data'}</h1>
            <p className="sc-lede">{isZh ? '请刷新页面重试。' : 'Reload the page to try again.'}</p>
          </section>
        ) : !data ? (
          <section className="sc-hero" role="status">
            <p className="sc-lede">{isZh ? '正在加载研究内容…' : 'Loading capability ladders…'}</p>
          </section>
        ) : route.page === 'overview' ? (
          <OverviewView data={data} />
        ) : route.page === 'ladders' ? (
          activeLadder ? (
            <LadderDetailView
              key={activeLadder.id}
              data={data}
              ladder={activeLadder}
              taskId={route.taskId}
            />
          ) : (
            <LaddersIndexView data={data} />
          )
        ) : route.page === 'traces' ? (
          <TracesView data={data} traceId={route.id} />
        ) : (
          <DatasetsView data={data} datasetId={route.id} />
        )}

        <footer className="sc-footer">
          <p>{isZh ? 'TB3 医学影像研究展示' : 'TB3 Medical Showcase'}</p>
          {data && (
            <a
              href={`${data.source_base_url}presentation/showcase/README.md`}
              target="_blank"
              rel="noopener noreferrer"
            >
              {isZh ? '图像来源与许可' : 'Image credits and licenses'} ↗
            </a>
          )}
          <p>
            {data && (
              <a
                href={data.source_base_url.replace(/\/blob\/main\/?$/, '')}
                target="_blank"
                rel="noopener noreferrer"
              >
                GitHub ↗
              </a>
            )}
          </p>
        </footer>
      </main>
    </>
  );
}

function ShowcaseBoundaryFallback() {
  const { locale } = useLocale();
  const isZh = locale === 'zh-CN';
  return (
    <main className="sc-main" role="alert">
      <h1>{isZh ? '无法显示展示页面' : 'Unable to display the showcase'}</h1>
      <p>{isZh ? '请刷新页面重试。' : 'Reload the page to try again.'}</p>
    </main>
  );
}

class ShowcaseBoundary extends Component<{ children: ReactNode }, { failed: boolean }> {
  state = { failed: false };
  static getDerivedStateFromError() {
    return { failed: true };
  }
  componentDidCatch(error: Error, info: ErrorInfo) {
    console.error('Showcase render error', error, info.componentStack);
  }
  render() {
    return this.state.failed ? <ShowcaseBoundaryFallback /> : this.props.children;
  }
}

const root = document.getElementById('showcase-root');
if (!root) throw new Error('The showcase root is missing');
createRoot(root).render(
  <LocaleProvider>
    <ShowcaseBoundary>
      <ShowcaseApp />
    </ShowcaseBoundary>
  </LocaleProvider>,
);

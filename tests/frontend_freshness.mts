/** Real Vite builds and Python freshness checks, with disposable sources and no browser. */
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { execFileSync, spawn } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { test } from 'node:test';
import type { EntryBuild } from '../presentation/tooling/frontend-build.mts';

const repository = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const environment = {
  ...process.env,
  PYTHONPATH: path.join(repository, 'src'),
  TB3_PYTHON: process.env.TB3_PYTHON || path.join(repository, '.venv/bin/python'),
};

test('real build scopes freshness, preserves evidence, and rejects incomplete publication', async () => {
  const root = fs.realpathSync(fs.mkdtempSync(path.join(os.tmpdir(), 'tb3-frontend-freshness-')));
  const write = (name: string, content: string) => {
    fs.mkdirSync(path.dirname(path.join(root, name)), { recursive: true });
    fs.writeFileSync(path.join(root, name), content);
  };
  const build = () =>
    execFileSync(process.execPath, ['scripts/build_frontend.mts'], {
      cwd: root,
      env: environment,
      stdio: 'pipe',
    });
  const read = (name: string) => fs.readFileSync(path.join(root, name), 'utf8');
  const receiptName = '.local/frontend/manifest.json';
  const receipt = () => JSON.parse(read(receiptName)) as { entries: Record<string, EntryBuild> };
  const check = (entry: string) =>
    execFileSync(
      environment.TB3_PYTHON,
      [
        '-c',
        'from pathlib import Path; from tb3_medical.presentation.frontend import assets; import sys; assets(Path.cwd(), sys.argv[1])',
        entry,
      ],
      { cwd: root, env: environment, stdio: 'pipe' },
    );
  try {
    fs.symlinkSync(path.join(repository, 'node_modules'), path.join(root, 'node_modules'));
    for (const name of [
      'package.json',
      'package-lock.json',
      'tsconfig.json',
      'tsconfig.tooling.json',
      'scripts/build_frontend.mts',
      'presentation/tooling/python.mts',
      'presentation/tooling/frontend-build.mts',
      'src/tb3_medical/presentation/frontend.py',
      'src/tb3_medical/presentation/frontend_assets.py',
      'src/tb3_medical/presentation/contracts.py',
    ])
      write(name, fs.readFileSync(path.join(repository, name), 'utf8'));
    write(
      'presentation/assets/teaching-prefabs.json',
      JSON.stringify({
        packs: {
          fixture: {
            manifest: 'presentation/task-explorer/pack/manifest.json',
            retained_files: ['source.json', 'evidence.json'],
          },
        },
      }),
    );
    write('presentation/task-explorer/pack/manifest.json', '{}');
    write('presentation/task-explorer/pack/source.json', '{"source":1}');
    write('presentation/task-explorer/pack/evidence.json', '{"pin":1}');
    write('presentation/task-explorer/pack/image.svg', '<svg xmlns="http://www.w3.org/2000/svg"/>');
    write('presentation/task-explorer/images/one.json', '{"value":1}');
    write('presentation/frontend/theme.module.css', '.sample { color: red; }');
    write('presentation/frontend/shared.ts', 'export const shared = 1;');
    write('presentation/frontend/transitive.ts', 'export const value = 1;');
    write(
      'presentation/frontend/explorer.tsx',
      `
      import raw from '../task-explorer/pack/source.json?raw';
      import url from '../task-explorer/pack/image.svg?url';
      import inline from '../task-explorer/pack/image.svg?inline';
      import styles from './theme.module.css';
      import {value} from './transitive';
      const images = import.meta.glob('../task-explorer/images/*.json', { eager: true });
      const empty = import.meta.glob('../task-explorer/empty/*.json', { eager: true });
      console.log(raw, url, inline, styles, value, images, empty);
    `,
    );
    write('presentation/frontend/explainer-export.tsx', 'import "./explorer";');
    for (const entry of ['overview', 'restoration-export', 'native-trace-export', 'showcase'])
      write(
        `presentation/frontend/${entry}.tsx`,
        'import {shared} from "./shared"; console.log(shared);',
      );
    build();
    const first = receipt();
    for (const entry of Object.keys(first.entries)) check(entry);
    for (const name of [
      'presentation/frontend/transitive.ts',
      'presentation/frontend/theme.module.css',
      'presentation/task-explorer/pack/source.json',
      'presentation/task-explorer/pack/image.svg',
      'presentation/task-explorer/pack/manifest.json',
      'presentation/task-explorer/pack/evidence.json',
    ]) {
      assert.ok(first.entries.explorer.inputs[name], `missing consumed dependency ${name}`);
      const original = read(name);
      write(name, original + '\nchanged');
      assert.throws(() => check('explorer'), /missing or stale/);
      check('restoration-export');
      write(name, original);
    }
    const shared = 'presentation/frontend/shared.ts';
    write(shared, 'export const shared = 2;');
    assert.throws(() => check('overview'), /missing or stale/);
    assert.throws(() => check('restoration-export'), /missing or stale/);
    write(shared, 'export const shared = 1;');
    for (const directory of ['images', 'empty']) {
      const name = `presentation/task-explorer/${directory}/new.json`;
      write(name, '{}');
      assert.throws(() => check('explorer'), /missing or stale/);
      check('native-trace-export');
      fs.unlinkSync(path.join(root, name));
    }
    write('presentation/frontend/unimported.ts', 'export const unused = 2;');
    write('presentation/task-explorer/pack/source.json', '{"source":2}');
    for (const entry of ['overview', 'restoration-export', 'native-trace-export', 'showcase'])
      check(entry);
    build();
    const rebuilt = receipt();
    assert.notDeepEqual(rebuilt.entries.explorer, first.entries.explorer);
    for (const entry of ['overview', 'restoration-export', 'native-trace-export', 'showcase'])
      assert.deepEqual(
        rebuilt.entries[entry],
        first.entries[entry],
        `unrelated rebuild changed ${entry}`,
      );

    const accepted = read(receiptName);
    const brokenStory = 'groups/unselected/presentation/stories/invalid.story.md';
    write(brokenStory, 'Invalid canonical story');
    assert.throws(build, /metadata|header|story/i, 'full catalogue validation must still run');
    assert.equal(read(receiptName), accepted);
    fs.unlinkSync(path.join(root, brokenStory));
    const style = read('presentation/frontend/theme.module.css');
    write('presentation/frontend/theme.module.css', '@import "./extra.css";');
    assert.throws(build, /Untracked CSS side dependency/);
    assert.equal(read(receiptName), accepted);
    write('presentation/frontend/theme.module.css', style);
    const explorer = read('presentation/frontend/explorer.tsx');
    for (const unsupported of [
      'const part = "transitive"; import(`./${part}.ts`);',
      'import Worker from "./shared.ts?worker"; console.log(Worker);',
      'import "./style.pcss";',
      'console.log(new URL("./transitive.ts", import.meta.url));',
    ]) {
      write('presentation/frontend/style.pcss', 'body {color: red}');
      write('presentation/frontend/explorer.tsx', explorer + unsupported);
      assert.throws(build, /Untracked/);
      assert.equal(read(receiptName), accepted);
    }
    write('presentation/frontend/explorer.tsx', explorer);
    for (const unsupported of [
      '@value red from "./tokens.css";',
      '.sample {background: image-set("./a.png" 1x);}',
    ]) {
      write('presentation/frontend/theme.module.css', unsupported);
      assert.throws(build, /Untracked CSS side dependency/);
      assert.equal(read(receiptName), accepted);
    }
    write('presentation/frontend/theme.module.css', style);
    write('presentation/outside.json', '{}');
    write(
      'presentation/frontend/explorer.tsx',
      explorer + '\nimport outside from "../outside.json"; console.log(outside);',
    );
    assert.throws(build, /lacks a pre-build fingerprint/);
    assert.equal(read(receiptName), accepted);
    write('presentation/frontend/explorer.tsx', explorer);

    // Mutate after the build has taken its initial snapshot, before publication.
    let mutated = false;
    let output = '';
    const code = await new Promise<number | null>((resolve, reject) => {
      const child = spawn(process.execPath, ['scripts/build_frontend.mts'], {
        cwd: root,
        env: environment,
      });
      child.on('error', reject);
      child.stdout.on('data', (chunk: Buffer) => {
        output += chunk.toString();
        if (!mutated && output.includes('building')) {
          mutated = true;
          write(shared, 'export const shared = 3;');
        }
      });
      child.stderr.on('data', (chunk: Buffer) => {
        output += chunk.toString();
      });
      child.on('close', resolve);
    });
    assert.ok(mutated, 'mutation must occur during the build');
    assert.notEqual(code, 0);
    assert.match(output, /source changed during the build/);
    assert.equal(read(receiptName), accepted, 'failed builds preserve the previous receipt');
    assert.equal(
      fs
        .readdirSync(path.join(root, '.local'))
        .filter((name) => name.startsWith('frontend-pending')).length,
      0,
    );
  } finally {
    assert.equal(
      fs.realpathSync(path.join(root, 'node_modules')),
      fs.realpathSync(path.join(repository, 'node_modules')),
    );
    fs.unlinkSync(path.join(root, 'node_modules'));
    fs.rmSync(root, { recursive: true, force: true });
  }
});

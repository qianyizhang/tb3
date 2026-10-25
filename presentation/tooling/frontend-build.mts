/** Capture the physical dependency graph before tree shaking; Python owns receipt validation. */
import path from 'node:path';
import { readFileSync } from 'node:fs';
import { parseSync, Visitor, type ESTree, type Plugin } from 'vite';

export interface BuildSnapshot {
  inputs: Record<string, string>;
  shared: string[];
  packs: string[][];
}

export interface EntryBuild {
  inputs: Record<string, string>;
  directories: Record<string, string[]>;
  outputs: Record<string, string>;
}

export function entryDependencies(root: string, snapshot: BuildSnapshot) {
  const files = new Set(snapshot.shared);
  const directories = new Set<string>();
  function physical(id: string): string | null {
    if (id.startsWith('\0') || id.includes('/node_modules/')) return null;
    if (/[?&](?:worker|sharedworker)(?:&|$)/.test(id))
      throw Error(`Untracked worker dependency: ${id}`);
    const name = path.relative(root, id.split(/[?#]/, 1)[0]).split(path.sep).join('/');
    if (!(name in snapshot.inputs))
      throw Error(`Frontend dependency lacks a pre-build fingerprint: ${id}`);
    return name;
  }
  function globDirectory(pattern: string, importer: string) {
    pattern = pattern.replace(/^!/, '');
    if (!pattern.startsWith('./') && !pattern.startsWith('../') && !pattern.startsWith('/'))
      throw Error(`Frontend glob must be relative or root-relative: ${pattern}`);
    const absolute = pattern.startsWith('/')
      ? path.join(root, pattern)
      : path.resolve(root, path.dirname(importer), pattern);
    const prefix = absolute.split(/[*?[\]{}()!+|]/, 1)[0];
    const directory = path
      .relative(root, prefix.slice(0, prefix.lastIndexOf(path.sep)))
      .split(path.sep)
      .join('/');
    if (!directory || directory.startsWith('../'))
      throw Error(`Frontend glob must stay within a source directory: ${pattern}`);
    directories.add(directory);
  }
  function inspectSource(name: string) {
    if (/\.(?:pcss|postcss|scss|sass|less|styl|stylus)$/.test(name))
      throw Error(`Untracked stylesheet dependency: ${name}`);
    if (!/\.(?:[cm]?[jt]sx?|css)$/.test(name)) return;
    const source = readFileSync(path.join(root, name), 'utf8');
    if (name.endsWith('.css')) {
      // Vite's CSS side reads are absent from its module graph. Fail closed until
      // those features have a dependency collector; current styles are self-contained.
      if (
        /@(?:import|value)\b|\bcomposes\s*:|\b(?:url|image-set)\s*\(/i.test(
          source.replace(/\/\*[\s\S]*?\*\//g, ''),
        )
      )
        throw Error(`Untracked CSS side dependency in ${name}; extend frontend dependency capture`);
      return;
    }
    const ast = parseSync(name, source);
    if (ast.errors.length) throw Error(`Cannot inspect frontend dependencies: ${name}`);
    function metaMember(node: ESTree.Node, member: string) {
      return (
        node.type === 'MemberExpression' &&
        node.object.type === 'MetaProperty' &&
        node.object.meta.name === 'import' &&
        node.object.property.name === 'meta' &&
        node.property.type === 'Identifier' &&
        node.property.name === member
      );
    }
    new Visitor({
      ImportExpression(node) {
        if (node.source.type !== 'Literal' || typeof node.source.value !== 'string')
          throw Error(`Untracked variable import in ${name}; use an explicit import.meta.glob`);
      },
      CallExpression(node) {
        if (!metaMember(node.callee, 'glob')) return;
        const pattern = node.arguments[0];
        const patterns = pattern?.type === 'ArrayExpression' ? pattern.elements : [pattern];
        for (const item of patterns) {
          if (item?.type !== 'Literal' || typeof item.value !== 'string')
            throw Error(`Unsupported frontend glob in ${name}`);
          globDirectory(item.value, name);
        }
        const options = node.arguments[1];
        if (
          options &&
          (options.type !== 'ObjectExpression' ||
            options.properties.some(
              (property) =>
                property.type !== 'Property' ||
                property.computed ||
                (property.key.type === 'Identifier'
                  ? property.key.name
                  : property.key.type === 'Literal'
                    ? property.key.value
                    : 'base') === 'base',
            ))
        )
          throw Error(`Unsupported frontend glob options in ${name}`);
      },
      NewExpression(node) {
        if (
          node.callee.type === 'Identifier' &&
          node.callee.name === 'URL' &&
          node.arguments.some((argument) => metaMember(argument, 'url'))
        )
          throw Error(`Untracked URL asset in ${name}; import it with ?url instead`);
      },
    }).visit(ast.program);
  }
  const plugin: Plugin = {
    name: 'tb3-entry-dependencies',
    enforce: 'pre',
    // Read original CSS and TS, before Vite removes glob calls or CSS modules.
    load(id) {
      const name = physical(id);
      if (name) inspectSource(name);
      return null;
    },
    buildEnd(error) {
      if (error) return;
      for (const id of this.getModuleIds()) {
        const name = physical(id);
        if (name) files.add(name);
      }
    },
  };
  return {
    plugin,
    identity(outputs: Record<string, string>): EntryBuild {
      // Keep the declaration and evidence bytes for each consumed source pack,
      // even when the renderer does not import its provenance manifest directly.
      for (const pack of snapshot.packs) {
        if (pack.some((name) => files.has(name))) {
          files.add('presentation/assets/teaching-prefabs.json');
          pack.forEach((name) => files.add(name));
        }
      }
      return {
        inputs: Object.fromEntries([...files].sort().map((name) => [name, snapshot.inputs[name]])),
        // Conservative directory membership handles new glob matches, including
        // previously empty globs. Existing unmatched file contents are not pinned.
        directories: Object.fromEntries(
          [...directories].sort().map((directory) => [
            directory,
            Object.keys(snapshot.inputs)
              .filter((name) => name.startsWith(directory + '/'))
              .sort(),
          ]),
        ),
        outputs,
      };
    },
  };
}

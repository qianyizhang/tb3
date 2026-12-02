"""The workbench's static Python imports must form an acyclic graph."""

import ast
import unittest
from graphlib import CycleError, TopologicalSorter
from importlib.util import resolve_name
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[1] / "src"


def module_name(path):
    parts = path.relative_to(SOURCE).with_suffix("").parts
    return ".".join(parts[:-1] if parts[-1] == "__init__" else parts)


def dependencies(path, modules):
    module = module_name(path)
    package = module if path.name == "__init__.py" else module.rpartition(".")[0]
    for node in ast.walk(ast.parse(path.read_bytes(), filename=str(path))):
        if isinstance(node, ast.Import):
            yield from (alias.name for alias in node.names if alias.name in modules)
        elif isinstance(node, ast.ImportFrom):
            base = resolve_name("." * node.level + (node.module or ""), package)
            if base in modules and (base != module or node.module):
                yield base
            for alias in node.names:
                child = f"{base}.{alias.name}"
                if child in modules:
                    yield child


class PackageImportTests(unittest.TestCase):
    def test_static_imports_are_acyclic(self):
        modules = {module_name(p): p for p in sorted((SOURCE / "tb3_medical").rglob("*.py"))}
        graph = {name: set(dependencies(path, modules)) for name, path in modules.items()}
        try:
            TopologicalSorter(graph).prepare()
        except CycleError as exc:
            self.fail("Import cycle: " + " -> ".join(reversed(exc.args[1])))

"""Compose typed reader views around canonical plans; legacy stories retain their adapter."""

from dataclasses import dataclass
from pathlib import Path

from .. import storage
from ..presentation.contracts import ExplainerView, StoryPlan
from .assets import check_dependencies
from .families.restoration import compile_view as restoration_view
from .native_trace import compile_view as native_view


@dataclass(frozen=True, slots=True)
class CompiledStory:
    plan: StoryPlan
    view: ExplainerView | None

    def check_inputs(self, root: Path) -> None:
        view = self.view
        check_dependencies(root, view["dependencies"] if view else self.plan["dependencies"])
        if view and view["family"] == "native-trace":
            for path in view["missing"]:
                if storage.inside(root, path).is_file():
                    raise ValueError(
                        f"Native asset availability changed: {path}; recompile the story"
                    )


def compile_view(root: Path, plan: StoryPlan) -> ExplainerView | None:
    return (
        native_view(root, plan)
        if plan["recipe"] == "native-trace-v1"
        else restoration_view(root, plan)
    )


def compile_views(root: Path, plans: dict[str, StoryPlan]) -> dict[str, ExplainerView]:
    if not plans:
        return {}
    return {
        key: view for key, plan in plans.items() if (view := compile_view(root, plan)) is not None
    }

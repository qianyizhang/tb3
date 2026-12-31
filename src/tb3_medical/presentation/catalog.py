"""Compose group-owned task navigation without changing experiment evidence."""

from collections.abc import Iterator
from copy import deepcopy
from pathlib import Path

from .. import storage
from ..errors import MedicalError
from ..types import Document, Pathish

DEFAULT_CATALOG = "presentation/task-explorer/catalog.json"


def _collections(
    root: Pathish,
    name: Pathish,
    parents: tuple[Path, ...],
) -> Iterator[Document]:
    path = storage.inside(root, name)
    if path in parents:
        raise MedicalError(f"Task collection cycle: {name}")
    data = storage.read_object(path)
    yield data
    for child in data.get("collections", []):
        yield from _collections(root, child, (*parents, path))


class TaskCatalog:
    """Read group catalogues once in declaration order. Only composition reads ancillary metadata."""

    def __init__(
        self,
        root: Pathish,
        catalog: Pathish = DEFAULT_CATALOG,
    ):
        self._root = Path(root).resolve()
        self._collections = list(_collections(root, catalog, ()))

    def compose(self) -> Document:
        entries: list[Document] = []
        inventories: list[Document] = []
        families: Document = {}
        contexts: Document = {}
        top = self._collections[0]
        taxonomies: dict[Path, Document] = {}
        taxonomy = {}
        seen: set[str] = set()
        for data in self._collections:
            for row in data.get("entries", []):
                key = row["id"]
                if key in seen:
                    raise MedicalError(f"Duplicate task brief ID: {key}")
                seen.add(key)
                entries.append(deepcopy(row))
            if data.get("inventory"):
                inventory = storage.read_object(storage.inside(self._root, data["inventory"]))
                inventories.extend(
                    {**repo, "require_brief_coverage": data.get("require_brief_coverage")}
                    for repo in inventory["repositories"]
                )
            for target, key in ((families, "task_families"), (contexts, "repository_contexts")):
                for name, value in data.get(key, {}).items():
                    if name in target and target[name] != value:
                        raise MedicalError(f"Conflicting catalogue {key}: {name}")
                    target[name] = deepcopy(value)
            if data.get("taxonomy"):
                path = storage.inside(self._root, data["taxonomy"])
                if path not in taxonomies:
                    taxonomies[path] = storage.read(path)
                if data is top:
                    taxonomy = taxonomies[path]
        repo_ids = [repo["id"] for repo in inventories]
        if len(repo_ids) != len(set(repo_ids)):
            raise MedicalError("Duplicate inventory repository")
        return {
            **deepcopy(top),
            "entries": entries,
            "inventory": {"repositories": inventories},
            "task_families": families,
            "repository_contexts": contexts,
            "taxonomy": taxonomy,
        }


def collection(root: Pathish, catalog: Pathish) -> Document:
    return TaskCatalog(root, catalog).compose()


def classify(root: Pathish, data: Document) -> int:
    """Validate navigation axes and resolve durable experiment IDs from records."""
    root = Path(root).resolve()
    taxonomy = data["taxonomy"]
    has_task_axes = any(axis in taxonomy for axis in ("categories", "roles", "agent_work"))
    modality_labels = taxonomy.get("modalities", {"unspecified": "Not specified"})
    if (
        not isinstance(modality_labels, dict)
        or not modality_labels
        or any(
            not isinstance(key, str)
            or not key.strip()
            or not isinstance(label, str)
            or not label.strip()
            for key, label in modality_labels.items()
        )
        or "unspecified" not in modality_labels
    ):
        raise MedicalError("Task taxonomy needs valid modality labels and unspecified")
    families = data["task_families"]
    family_axes: dict[str, tuple[str, str | None, str | None, str | None]] = {}
    experiments = {}
    for path in sorted(root.glob("groups/*/experiments/*/experiment.toml")):
        row = storage.read(path)
        if row["id"] in experiments:
            raise MedicalError("Duplicate experiment ID: " + row["id"])
        experiments[row["id"]] = {**row, "record_path": str(path.relative_to(root))}
    covered = set()
    for entry in data["entries"]:
        key = entry["id"]
        modalities = entry.get("modalities")
        if modalities is None:
            if data.get("require_modalities"):
                raise MedicalError(f"{key}: missing explicit modalities")
            modalities = ["unspecified"]
        if (
            not isinstance(modalities, list)
            or not modalities
            or any(not isinstance(modality, str) for modality in modalities)
            or len(modalities) != len(set(modalities))
            or any(modality not in modality_labels for modality in modalities)
            or (
                len(modalities) > 1
                and any(
                    modality in {"unspecified", "imaging-unspecified"} for modality in modalities
                )
            )
        ):
            raise MedicalError(f"{key}: invalid modalities: {modalities}")
        entry["modalities"] = modalities
        if has_task_axes:
            for field, axis in (
                ("category", "categories"),
                ("role", "roles"),
                ("agent_work", "agent_work"),
            ):
                if entry.get(field) not in taxonomy[axis]:
                    raise MedicalError(f"{key}: unknown or missing {field}: {entry.get(field)}")
            operations = entry.get("operations", [])
            if len(operations) != len(set(operations)) or any(
                op not in taxonomy["categories"] or op == entry["category"] for op in operations
            ):
                raise MedicalError(f"{key}: invalid secondary operations")
            if entry["role"] != "task" and entry["agent_work"] != "none":
                raise MedicalError(f"{key}: supporting research must not imply an agent task")
            if entry["role"] == "task" and entry["agent_work"] == "none":
                raise MedicalError(f"{key}: task needs an agent-work description")
        family = entry.get("task_family")
        if family:
            if family not in families or not all(
                families[family].get(k) for k in ("title", "selector")
            ):
                raise MedicalError(f"{key}: unknown or incomplete task family: {family}")
            axes = (
                entry.get("repository_id", key),
                entry.get("category"),
                entry.get("role"),
                entry.get("agent_work"),
            )
            if family in family_axes and family_axes[family] != axes:
                raise MedicalError(f"{key}: task family crosses repository or task axes: {family}")
            family_axes[family] = axes
        seen = set()
        studies = []
        for link in entry.get("experiments", []):
            exp = experiments.get(link.get("id"))
            scope = link.get("scope")
            if not exp or not isinstance(scope, str) or not scope.strip() or link["id"] in seen:
                raise MedicalError(f"{key}: unknown, duplicate or unscoped experiment link: {link}")
            if exp["group_id"] != entry.get("owner_group"):
                raise MedicalError(f"{key}: experiment belongs to another research owner")
            seen.add(exp["id"])
            covered.add(exp["id"])
            protocol = storage.inside(root, str(Path(exp["record_path"]).parent / exp["protocol"]))
            if not protocol.is_file():
                raise MedicalError(f"{key}: missing experiment protocol: {protocol}")
            studies.append(
                {
                    "id": exp["id"],
                    "title": exp["title"],
                    "scope": link["scope"],
                    "record_path": exp["record_path"],
                    "protocol": str(protocol.relative_to(root)),
                    "tasks": [task["id"] for task in exp.get("tasks", [])],
                }
            )
        entry["studies"] = studies
    if data.get("require_experiment_coverage"):
        missing = experiments.keys() - covered
        if missing:
            raise MedicalError("Experiments missing task navigation: " + ", ".join(sorted(missing)))
    taxonomy.setdefault("modalities", modality_labels)
    return len(covered)

"""Read byte-exact gzip objects and bounded reconstruction recipes."""

from __future__ import annotations

import base64
import gzip
import hashlib
import shutil
import subprocess
import tempfile
from collections.abc import Generator, Iterable, Iterator
from pathlib import Path
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, TypeAdapter

from . import storage
from .errors import MedicalError

CHUNK_BYTES = 1024 * 1024
MAX_RECIPE_BYTES = 16 * CHUNK_BYTES
MAX_ZSTD_BASIS_BYTES = 256 * CHUNK_BYTES
Digest = Annotated[str, Field(pattern=r"^[a-f0-9]{64}$")]
Count = Annotated[int, Field(ge=0)]


class Blob(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    sha256: Digest
    bytes: Count


class Part(Blob):
    prefix: Count


class Splice(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    version: Literal[1]
    codec: Literal["splice"]
    literals: str
    parts: list[Part]


class Delta(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    version: Literal[1]
    codec: Literal["zstd-delta"]
    basis: Blob
    patch: str


Recipe = Annotated[Splice | Delta, Field(discriminator="codec")]
RECIPE = TypeAdapter(Recipe)


def plain_path(store: Path, digest: str) -> Path:
    return storage.inside(store, f"objects/{digest[:2]}/{digest}.gz")


def recipe_path(store: Path, digest: str) -> Path:
    return storage.inside(store, f"recipes/{digest[:2]}/{digest}.json.gz")


def load_recipe(path: Path) -> Splice | Delta:
    try:
        with gzip.open(path, "rb") as stream:
            raw = stream.read(MAX_RECIPE_BYTES + 1)
    except EOFError as exc:
        raise MedicalError(f"Truncated artifact recipe: {path}") from exc
    if len(raw) > MAX_RECIPE_BYTES:
        raise MedicalError(f"Artifact recipe exceeds {MAX_RECIPE_BYTES} bytes: {path}")
    return RECIPE.validate_json(raw)


def _checked(chunks: Iterable[bytes], digest: str, size: int, path: Path) -> Iterator[bytes]:
    hasher = hashlib.sha256()
    total = 0
    for chunk in chunks:
        total += len(chunk)
        if total > size:
            raise MedicalError(f"Object length exceeds manifest: {path}")
        hasher.update(chunk)
        yield chunk
    if total != size or hasher.hexdigest() != digest:
        raise MedicalError(f"Object fingerprint differs: {path}")


def _gzip_chunks(path: Path) -> Iterator[bytes]:
    try:
        with gzip.open(path, "rb") as stream:
            while chunk := stream.read(CHUNK_BYTES):
                yield chunk
    except EOFError as exc:
        raise MedicalError(f"Truncated compressed object: {path}") from exc


def _consume(chunks: Iterator[bytes], output: Path | None) -> None:
    if output is None:
        for _ in chunks:
            pass
    else:
        with output.open("xb") as destination:
            for chunk in chunks:
                destination.write(chunk)


def check_gzip(path: Path, digest: str, size: int, output: Path | None = None) -> None:
    _consume(_checked(_gzip_chunks(path), digest, size, path), output)


def _splice(store: Path, recipe: Splice, size: int) -> Generator[bytes, None, None]:
    literals = base64.b64decode(recipe.literals, validate=True)
    if (
        sum(part.prefix for part in recipe.parts) > len(literals)
        or len(literals) + sum(part.bytes for part in recipe.parts) != size
    ):
        raise MedicalError("Artifact splice lengths differ from the manifest")
    offset = 0
    for part in recipe.parts:
        end = offset + part.prefix
        yield literals[offset:end]
        path = plain_path(store, part.sha256)
        yield from _checked(_gzip_chunks(path), part.sha256, part.bytes, path)
        offset = end
    yield literals[offset:]


def _delta(store: Path, recipe: Delta) -> Generator[bytes, None, None]:
    executable = shutil.which("zstd")
    if executable is None:
        raise MedicalError("zstd is required to verify or restore this compact HTML object")
    if recipe.basis.bytes > MAX_ZSTD_BASIS_BYTES:
        raise MedicalError("Artifact delta basis exceeds 256 MiB")
    with tempfile.TemporaryDirectory(prefix="tb3-artifact-delta-") as directory:
        basis = Path(directory) / "basis"
        patch = Path(directory) / "patch.zst"
        check_gzip(
            plain_path(store, recipe.basis.sha256), recipe.basis.sha256, recipe.basis.bytes, basis
        )
        patch.write_bytes(base64.b64decode(recipe.patch, validate=True))
        args = [executable, "-q", "-d", "--long=28", f"--patch-from={basis}", "-c", str(patch)]
        with subprocess.Popen(args, stdout=subprocess.PIPE) as process:
            assert process.stdout is not None
            try:
                while chunk := process.stdout.read(CHUNK_BYTES):
                    yield chunk
                if process.wait():
                    raise MedicalError("Could not decode the artifact delta")
            finally:
                if process.poll() is None:
                    process.kill()


def check_recipe(
    store: Path, path: Path, digest: str, size: int, output: Path | None = None
) -> None:
    recipe = load_recipe(path)
    chunks = _splice(store, recipe, size) if isinstance(recipe, Splice) else _delta(store, recipe)
    try:
        _consume(_checked(chunks, digest, size, path), output)
    finally:
        chunks.close()


def storage_paths(store: Path, digest: str) -> set[Path]:
    """Resolve an object's representation and all its direct gzip dependencies."""
    path = recipe_path(store, digest)
    if not path.exists():
        return {plain_path(store, digest)}
    recipe = load_recipe(path)
    blobs = recipe.parts if isinstance(recipe, Splice) else [recipe.basis]
    return {path, *(plain_path(store, blob.sha256) for blob in blobs)}

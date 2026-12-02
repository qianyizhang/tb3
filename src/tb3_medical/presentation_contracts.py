"""Compatibility entry point for ``tb3_medical.presentation.contracts``."""

from .presentation.contracts import (
    main,
    typescript,
    validate_explainer_view,
    validate_native_trace_view,
    validate_payload,
)

__all__ = [
    "main",
    "typescript",
    "validate_explainer_view",
    "validate_native_trace_view",
    "validate_payload",
]

if __name__ == "__main__":
    raise SystemExit(main())

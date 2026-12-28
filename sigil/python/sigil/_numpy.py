"""NumPy, imported when something of it is first asked for, so the package itself is imported without it."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from ._extras import missing

__all__ = ["numpy"]

if TYPE_CHECKING:
    import numpy
else:
    class _NumPy:
        def __getattr__(self, name: str) -> Any:
            try:
                import numpy as imported
            except ImportError:
                raise missing("meshes and points need NumPy", "numpy") from None
            setattr(self, name, getattr(imported, name))
            return getattr(imported, name)

    numpy = _NumPy()

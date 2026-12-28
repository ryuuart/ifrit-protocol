"""The packages that some things need and the library does without: what a refusal says where one is not installed."""

from __future__ import annotations

from importlib.util import find_spec

__all__ = ["installs", "missing"]


def installs(package: str) -> str:
    """The command that installs a package for this Python. An environment that uv made has no ``pip`` in it, and is given to uv."""
    return f"{'' if find_spec('pip') else 'uv '}pip install {package}"


def missing(need: str, package: str) -> ImportError:
    """The refusal of what needs a package that is not installed, where ``need`` says what does."""
    return ImportError(f"{need}: install it with `{installs(package)}`")

"""Shared asset registry. Lane modules register, build.py saves."""

from __future__ import annotations

REGISTRY: dict[str, tuple[object, dict]] = {}


def asset(name: str, **save_options):
    """Register an asset factory under ``name`` (e.g. ``chars/guide``)."""

    def decorator(fn):
        if name in REGISTRY:
            raise ValueError(f"asset already registered: {name}")
        REGISTRY[name] = (fn, save_options)
        return fn

    return decorator

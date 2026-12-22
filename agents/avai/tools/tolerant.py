"""Accept the slightly wrong argument types a language model sends to a tool.

A model may send ``limit: null`` or ``"5"``, or wrap an id in a list. Each of
those raised ``TypeError``/``AttributeError`` inside a tool and ended the whole
answer (Kapilar, 23 Dec 2026). Only the arguments are repaired: an error raised
by the tool's own work still surfaces.
"""

from __future__ import annotations

import functools
import inspect
from typing import Any, Callable

_MISSING = inspect.Parameter.empty


def _repair(value: Any, parameter: inspect.Parameter) -> Any:
    wants = str(parameter.annotation)
    if isinstance(value, (list, tuple)) and ("str" in wants or "int" in wants):
        value = value[0] if value else None
    if value is None:
        return None if parameter.default is _MISSING else parameter.default
    if "int" in wants and "str" not in wants:
        try:
            return int(float(value))
        except (TypeError, ValueError, OverflowError):
            return parameter.default
    if "str" in wants and not isinstance(value, str):
        return str(value)
    return value


def tolerant(tool: Callable) -> Callable:
    """Wrap ``tool`` so badly typed arguments are repaired or reported."""
    signature = inspect.signature(tool)

    @functools.wraps(tool)
    def call(*args: Any, **kwargs: Any) -> Any:
        bound = signature.bind(*args, **kwargs)
        for name, value in bound.arguments.items():
            parameter = signature.parameters[name]
            bound.arguments[name] = _repair(value, parameter)
            if bound.arguments[name] is None and parameter.default is _MISSING:
                return {"error": f"'{name}' is required"}
        return tool(*bound.args, **bound.kwargs)

    return call

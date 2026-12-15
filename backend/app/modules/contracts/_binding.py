"""A tiny binding point so a contract can be implemented by a later stream without imports
between streams. The implementing module calls `SLOT.bind(impl)`; tests use `SLOT.override()`.

`default` is a dotted path imported lazily on first use (so contracts never import a feature
module at import time and cannot create cycles). With no binding and no default, `get()` raises
`NotBound`: a call that must not be silently dropped (a safeguarding flag) fails loudly.
"""

import importlib
from collections.abc import Iterator
from contextlib import contextmanager


class NotBound(RuntimeError):
    """No implementation is bound for this contract yet (its stream has not merged)."""


class Slot[T]:
    def __init__(self, name: str, default: str | None = None) -> None:
        self.name = name
        self._default = default  # "package.module:attribute"
        self._impl: T | None = None

    def bind(self, impl: T) -> None:
        self._impl = impl

    def is_bound(self) -> bool:
        return self._impl is not None or self._default is not None

    def get(self) -> T:
        if self._impl is None and self._default is not None:
            module, _, attr = self._default.partition(":")
            self._impl = getattr(importlib.import_module(module), attr)
        if self._impl is None:
            raise NotBound(f"contract {self.name} has no implementation bound")
        return self._impl

    @contextmanager
    def override(self, impl: T) -> Iterator[T]:
        before = self._impl
        self._impl = impl
        try:
            yield impl
        finally:
            self._impl = before

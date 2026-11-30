"""Tells Cosmic Ray which custom operators exist."""

from library_ops.operators import RemoveRaise, SkipCommit, SkipStatusChange

_OPERATORS = {
    "remove-raise": RemoveRaise,
    "skip-status-change": SkipStatusChange,
    "skip-commit": SkipCommit,
}


class Provider:
    def __iter__(self):
        return iter(_OPERATORS)

    def __getitem__(self, name):
        return _OPERATORS[name]

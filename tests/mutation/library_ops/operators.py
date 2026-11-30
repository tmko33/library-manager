"""Three mutations that imitate realistic mistakes in business rules.

Each operator replaces one whole statement with ``pass``:

* RemoveRaise       - a rule is no longer enforced
* SkipStatusChange  - a loan, copy, fine or reservation never changes state
* SkipCommit        - a change is never saved
"""

from cosmic_ray.operators.operator import Example, Operator
from parso.python.tree import Keyword


class _ReplaceStatementWithPass(Operator):
    """Shared behaviour. A subclass only says which statements it targets."""

    def targets(self, node) -> bool:
        raise NotImplementedError

    def mutation_positions(self, node):
        if self.targets(node):
            yield (node.start_pos, node.end_pos)

    def mutate(self, node, index):
        # The first leaf's prefix holds the indentation, so it must be kept.
        return Keyword("pass", node.start_pos, prefix=node.get_first_leaf().prefix)


class RemoveRaise(_ReplaceStatementWithPass):
    """Replace ``raise ...`` with ``pass``."""

    def targets(self, node) -> bool:
        return node.type == "raise_stmt"

    @classmethod
    def examples(cls):
        return (Example("raise ValueError('no')", "pass"),)


class SkipStatusChange(_ReplaceStatementWithPass):
    """Replace ``something.status = value`` with ``pass``."""

    def targets(self, node) -> bool:
        if node.type != "expr_stmt":
            return False
        left, equals = node.children[0], node.children[1]
        return (
            equals.type == "operator"
            and equals.value == "="
            and left.get_code(include_prefix=False).strip().endswith(".status")
        )

    @classmethod
    def examples(cls):
        return (Example("loan.status = RETURNED", "pass"),)


class SkipCommit(_ReplaceStatementWithPass):
    """Replace the statement ``await self.commit()`` with ``pass``."""

    def targets(self, node) -> bool:
        return (
            node.parent is not None
            and node.parent.type == "simple_stmt"
            and node.get_code(include_prefix=False).strip() == "await self.commit()"
        )

    @classmethod
    def examples(cls):
        return (
            Example(
                "async def f(self):\n    await self.commit()\n",
                "async def f(self):\n    pass\n",
            ),
        )

"""Mark mutants that say nothing about the tests as skipped, before the run.

Two kinds are skipped, because they would be "killed" without any test checking
behaviour and so would raise the score unfairly:

1. Changes to ``|`` - in these three files it only appears in type hints such as
   ``int | None``, so the file fails as soon as it is imported.
2. Changes that leave the file as invalid Python, for example replacing the
   ``*`` that marks keyword-only parameters.

Usage: python tests/mutation/skip_invalid.py tests/mutation/session.sqlite
"""

import sys
from collections import Counter

from cosmic_ray.mutating import mutate_code
from cosmic_ray.plugins import get_operator
from cosmic_ray.util import read_python_source
from cosmic_ray.work_db import WorkDB, use_db
from cosmic_ray.work_item import WorkerOutcome, WorkResult

TYPE_HINT = "changes a type hint, not behaviour"
NOT_PYTHON = "mutated file is not valid Python"


def reason_to_skip(mutation) -> str | None:
    if mutation.operator_name.startswith("core/ReplaceBinaryOperator_BitOr_"):
        return TYPE_HINT

    operator = get_operator(mutation.operator_name)(**mutation.operator_args)
    source = read_python_source(mutation.module_path)
    mutated = mutate_code(source, operator, mutation.occurrence)
    if mutated is None:
        return None
    try:
        compile(mutated, str(mutation.module_path), "exec")
    except SyntaxError:
        return NOT_PYTHON
    return None


def main(session_file: str) -> None:
    skipped: Counter[str] = Counter()
    with use_db(session_file, WorkDB.Mode.open) as database:
        pending = database.pending_work_items
        for item in pending:
            reason = reason_to_skip(item.mutations[0])
            if reason:
                database.set_result(
                    item.job_id,
                    WorkResult(output=reason, worker_outcome=WorkerOutcome.SKIPPED),
                )
                skipped[reason] += 1

    print(f"Mutants waiting before the filter: {len(pending)}")
    for reason, count in skipped.items():
        print(f"  skipped, {reason}: {count}")
    print(f"Mutants left to run: {len(pending) - sum(skipped.values())}")


if __name__ == "__main__":
    main(sys.argv[1])

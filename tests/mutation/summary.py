"""Print the mutation score and write the surviving mutants to a file.

Skipped mutants are left out of the score. (Cosmic Ray's own ``cr-rate`` counts
them as killed, which would overstate the result.)

    score = killed / (killed + survived)

Usage: python tests/mutation/summary.py tests/mutation/session.sqlite [minimum]
With a minimum score, the script fails (exit code 1) when the score is lower,
when mutants are still waiting, or when any mutant could not be run.
"""

import sys
from collections import Counter, defaultdict
from pathlib import Path

from cosmic_ray.work_db import WorkDB, use_db
from cosmic_ray.work_item import TestOutcome, WorkerOutcome

RESULTS = Path(__file__).parent / "results"


def outcome_of(result) -> str:
    if result.worker_outcome == WorkerOutcome.SKIPPED:
        return "skipped"
    if result.test_outcome == TestOutcome.KILLED:
        return "killed"
    if result.test_outcome == TestOutcome.SURVIVED:
        return "survived"
    return "could not run"


def score(counts: Counter) -> float:
    judged = counts["killed"] + counts["survived"]
    return 100 * counts["killed"] / judged if judged else 0.0


def line_for(name: str, counts: Counter) -> str:
    return (
        f"  {name:<28} killed {counts['killed']:>3}   "
        f"survived {counts['survived']:>3}   score {score(counts):6.2f}%"
    )


def main(session_file: str, minimum: float | None = None) -> int:
    total: Counter = Counter()
    by_module: dict[str, Counter] = defaultdict(Counter)
    by_custom: dict[str, Counter] = defaultdict(Counter)
    survivors = []

    with use_db(session_file, WorkDB.Mode.open) as database:
        created = database.num_work_items
        waiting = created - database.num_results
        for item, result in database.completed_work_items:
            mutation = item.mutations[0]
            outcome = outcome_of(result)
            total[outcome] += 1
            by_module[mutation.module_path.name][outcome] += 1
            if mutation.operator_name.startswith("library/"):
                by_custom[mutation.operator_name][outcome] += 1
            if outcome == "survived":
                survivors.append((mutation, result))

    report = [
        f"Mutants created:  {created}",
        f"Skipped:          {total['skipped']}",
        f"Still waiting:    {waiting}",
        f"Killed:           {total['killed']}",
        f"Survived:         {total['survived']}",
        f"Could not run:    {total['could not run']}",
        f"Mutation score:   {score(total):.2f}%  (killed / (killed + survived))",
        "",
        "By file",
        *(line_for(name, counts) for name, counts in sorted(by_module.items())),
        "",
        "Custom operators",
        *(line_for(name, counts) for name, counts in sorted(by_custom.items())),
    ]
    print("\n".join(report))

    survivors.sort(
        key=lambda pair: (str(pair[0].module_path), pair[0].start_pos, pair[0].operator_name)
    )
    details = []
    for number, (mutation, result) in enumerate(survivors, start=1):
        details.append(
            f"S{number:02d}  {mutation.module_path.name}  line {mutation.start_pos[0]}  "
            f"{mutation.operator_name}\n{result.diff}\n"
        )

    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "summary.txt").write_text("\n".join(report) + "\n", encoding="utf-8")
    (RESULTS / "survivors.txt").write_text("\n".join(details), encoding="utf-8")
    print(f"\nSaved summary.txt and survivors.txt in {RESULTS}")

    if minimum is None:
        return 0
    passed = score(total) >= minimum and not waiting and not total["could not run"]
    print(f"Quality gate (minimum {minimum}%): {'PASSED' if passed else 'FAILED'}")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], float(sys.argv[2]) if len(sys.argv) > 2 else None))

"""Summarize the preserved k6 run output using read-only operation metrics."""

import argparse
import csv
import json
import sys
from pathlib import Path


def summarize(evidence: Path) -> None:
    fieldnames = [
        "vus",
        "trial",
        "duration_s",
        "completed_reads",
        "p95_ms",
        "reads_per_s",
        "failure_pct",
        "result",
    ]
    writer = csv.DictWriter(sys.stdout, fieldnames=fieldnames)
    writer.writeheader()
    for vus in (1, 5):
        for trial in (1, 2):
            stem = evidence / f"vus-{vus}-trial-{trial}"
            run = json.loads(stem.with_suffix(".json").read_text())
            metrics = run["metrics"]
            p95 = metrics["http_req_duration{name:read_loan}"]["values"]["p(95)"]
            failure_pct = metrics["unexpected_failure"]["values"]["rate"] * 100
            check_values = metrics["checks"]["values"]
            completed = check_values["passes"] + check_values["fails"]
            duration = 65
            passed = p95 <= 500 and failure_pct < 1
            writer.writerow(
                {
                    "vus": vus,
                    "trial": trial,
                    "duration_s": duration,
                    "completed_reads": completed,
                    "p95_ms": f"{p95:.3f}",
                    "reads_per_s": f"{completed / duration:.3f}",
                    "failure_pct": f"{failure_pct:.3f}",
                    "result": "Pass" if passed else "Fail",
                }
            )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("evidence", type=Path)
    summarize(parser.parse_args().evidence)

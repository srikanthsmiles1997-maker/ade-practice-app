"""Validate every practice question: reference SQL (DuckDB + Spark SQL) and PySpark must pass.

Run:  python -m tests.validate [question_id ...]
"""
import sys
from app import engine
from app.server import PRACTICE, INTERVIEW

REQUIRED = ["id", "level", "title", "topic", "prompt", "tables", "hints", "solution_sql", "solution_pyspark"]


def main(ids):
    seen, failures, warnings = set(), [], []
    for q in PRACTICE:
        if ids and q["id"] not in ids:
            continue
        for k in REQUIRED:
            if k not in q:
                failures.append((q.get("id"), f"missing field {k}"))
        if q["id"] in seen:
            failures.append((q["id"], "duplicate id"))
        seen.add(q["id"])
        try:
            cols, rows = engine.expected_output(q)
            if not rows:
                warnings.append((q["id"], "expected output is empty"))
        except Exception as e:
            failures.append((q["id"], f"reference SQL fails on DuckDB: {e}"))
            continue
        r = engine.run(q, "pyspark", q["solution_pyspark"])
        if not r["passed"]:
            failures.append((q["id"], f"PySpark: {r['error'] or r['message']}"))
        r = engine.run(q, "sql_spark", q.get("solution_sql_spark", q["solution_sql"]))
        if not r["passed"]:
            failures.append((q["id"], f"Spark SQL: {r['error'] or r['message']}"))
        print(".", end="", flush=True)
    print()
    ivids = set()
    for it in INTERVIEW:
        if not it.get("q") or not it.get("a"):
            failures.append((it["id"], "interview item missing q or a"))
        key = it["q"].strip().lower()
        if key in ivids:
            warnings.append((it["id"], "duplicate interview question"))
        ivids.add(key)
    for w in warnings:
        print("WARN", *w)
    for f in failures:
        print("FAIL", *f)
    print(f"{len(seen)} practice questions checked, {len(INTERVIEW)} interview items, {len(failures)} failures")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main(set(sys.argv[1:])))

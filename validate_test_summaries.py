"""Validate baseline and LLM test summary files before scoring.

Run: uv run python validate_test_summaries.py
"""

import json
from pathlib import Path


def load_jsonl(path):
    with path.open("r", encoding="utf-8") as file:
        return [json.loads(line) for line in file if line.strip()]


def check_summaries(path, expected_ids):
    summaries = load_jsonl(path)
    ids = [row.get("registrationNumber") for row in summaries]
    absent = expected_ids - set(ids)
    extra = set(ids) - expected_ids
    duplicates = len(ids) - len(set(ids))
    empty = sum(not isinstance(row.get("summary"), str) or not row["summary"].strip()
                for row in summaries)
    print(f"\n{path}:")
    print(f"  summaries: {len(summaries)}")
    print(f"  missing IDs: {len(absent)}; extra IDs: {len(extra)}")
    print(f"  duplicates: {duplicates}; empty summaries: {empty}")
    if absent:
        print(f"  missing: {sorted(absent)}")
    return not (absent or extra or duplicates or empty)


def main():
    test = load_jsonl(Path("data/splits/test.jsonl"))
    dev = load_jsonl(Path("data/splits/development.jsonl"))
    test_ids = {row["registrationNumber"] for row in test}
    dev_ids = {row["registrationNumber"] for row in dev}
    if len(test) != 20 or len(test_ids) != 20 or dev_ids & test_ids:
        raise ValueError("Invalid held-out split: duplicates, wrong size or overlap")

    baseline_ok = check_summaries(Path("summaries/baseline_test.jsonl"), test_ids)
    llm_ok = check_summaries(Path("summaries/llm_v8_test.jsonl"), test_ids)
    if not baseline_ok or not llm_ok:
        raise SystemExit("FAIL: Some held-out summaries need attention")
    print("\nPASS: Both outputs have exactly one nonempty summary per test company.")
    print("Note: This validates structure, NOT the factual accuracy of the prose.")


if __name__ == "__main__":
    main()

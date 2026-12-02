"""Create an EMPTY, matched evaluation sheet for both holdout approaches.

Run only after both summary files pass validate_test_summaries.py:
    uv run python prepare_holdout_evaluation.py

The script intentionally leaves all scores blank. It never looks at development
scores, avoiding accidental reuse of baseline ratings.
"""

import csv
import json
from pathlib import Path

TEST = Path("data/splits/test.jsonl")
BASELINE = Path("summaries/baseline_test.jsonl")
LLM = Path("summaries/llm_v8_test.jsonl")
OUTPUT = Path("outputs/holdout_evaluation.csv")


def load_jsonl(path):
    with path.open("r", encoding="utf-8") as file:
        return [json.loads(line) for line in file if line.strip()]


def summary_map(path):
    records = load_jsonl(path)
    mapping = {}
    for record in records:
        reg = record["registrationNumber"]
        if reg in mapping:
            raise ValueError(f"Duplicate company in {path}: {reg}")
        text = record.get("summary")
        if not isinstance(text, str) or not text.strip():
            raise ValueError(f"Missing summary in {path}: {reg}")
        mapping[reg] = text
    return mapping


def main():
    if OUTPUT.exists():
        raise FileExistsError(
            f"{OUTPUT} already exists. Rename or move the existing evaluation "
            "before generating a new blank template."
        )
    test = load_jsonl(TEST)
    if len(test) != 20 or len({r['registrationNumber'] for r in test}) != 20:
        raise ValueError("Expected exactly 20 distinct test companies")
    baseline = summary_map(BASELINE)
    llm = summary_map(LLM)
    expected = {r["registrationNumber"] for r in test}
    if set(baseline) != expected or set(llm) != expected:
        raise ValueError("Missing or extra company IDs in baseline or LLM summaries")

    rows = []
    for company in test:
        registration = company["registrationNumber"]
        name = (company.get("profile") or {}).get("companyName", "")
        for approach, output in [("Rule-based baseline", baseline), ("LLM Version 8", llm)]:
            rows.append({
                "Registration Number": registration,
                "Company": name,
                "Approach": approach,
                "Word Count": len(output[registration].split()),
                "Factual Accuracy (1-5)": "",
                "Coverage (1-5)": "",
                "Relevance (1-5)": "",
                "Readability (1-5)": "",
                "Error Category": "",
                "Errors or Missing Facts": "",
                "Evaluation Notes": "",
            })

    OUTPUT.parent.mkdir(exist_ok=True)
    with OUTPUT.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    print(f"Companies represented: {len(test)}")
    print(f"Evaluation rows (2 approaches per company): {len(rows)}")
    print(f"Blank scoring template: {OUTPUT}")


if __name__ == "__main__":
    main()

"""Create a manual LLM evaluation template for OneCredit's 10 baseline cases.

Run from the ds-take-home project root:
    uv run python prepare_llm_evaluation.py

The template leaves LLM scores blank so that they are assigned independently
of the baseline scores.
"""

import csv
import json
from pathlib import Path

BASELINE_PATH = Path("outputs/baseline_evaluation.csv")
LLM_PATH = Path("summaries/llm_v8_dev.jsonl")
OUTPUT_PATH = Path("outputs/llm_evaluation.csv")


def main():
    with BASELINE_PATH.open("r", encoding="utf-8-sig", newline="") as file:
        baseline_rows = list(csv.DictReader(file))

    if not baseline_rows:
        raise ValueError("Baseline evaluation CSV is empty")

    selected_ids = [row["Registration Number"].strip() for row in baseline_rows]
    if len(selected_ids) != len(set(selected_ids)):
        raise ValueError("Duplicate registration numbers in baseline evaluation")

    llm_summaries = {}
    with LLM_PATH.open("r", encoding="utf-8") as file:
        for line_number, line in enumerate(file, start=1):
            if not line.strip():
                continue
            record = json.loads(line)
            registration = record["registrationNumber"]
            summary = record["summary"]

            if registration in llm_summaries:
                raise ValueError(f"Duplicate LLM summary for {registration}")
            if not isinstance(summary, str) or not summary.strip():
                raise ValueError(f"Empty summary at line {line_number}")
            llm_summaries[registration] = summary.strip()

    missing = sorted(set(selected_ids) - set(llm_summaries))
    if missing:
        raise ValueError(f"Missing LLM summaries for: {', '.join(missing)}")

    results = []
    for row in baseline_rows:
        registration = row["Registration Number"].strip()
        summary = llm_summaries[registration]
        results.append({
            "Registration Number": registration,
            "Company": row["Company"],
            "Selection Reason": row.get("Selection Reason", ""),
            "LLM Word Count": len(summary.split()),
            "Factual Accuracy (1-5)": "",
            "Coverage (1-5)": "",
            "Relevance (1-5)": "",
            "Readability (1-5)": "",
            "Error Category": "",
            "Errors or Missing Facts": "",
            "Evaluation Notes": "",
        })

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT_PATH.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(results[0].keys()))
        writer.writeheader()
        writer.writerows(results)

    print("LLM summaries available:", len(llm_summaries))
    print("Evaluation companies:", len(results))
    print("Missing selected summaries: 0")
    print("Evaluation template saved to:", OUTPUT_PATH)
    print("Enter scores manually; do not copy the baseline ratings.")


if __name__ == "__main__":
    main()

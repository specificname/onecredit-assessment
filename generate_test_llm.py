"""Generate held-out LLM summaries with the FROZEN llm_summarizer.py Version 8.

Prerequisite: in llm_summarizer.py, replace its input_file assignment with
    input_file = Path(os.environ.get("INPUT_FILE", "data/splits/development.jsonl"))
and make sure `import os` exists.

Run from the ds-take-home root:
    uv run python generate_test_llm.py

This runner never edits the Version 8 model, prompt or preprocessing code.
Each successfully generated summary is saved immediately; rerun to resume.
"""

import json
import os
from pathlib import Path
import subprocess
import sys
import time

TEST_PATH = Path("data/splits/test.jsonl")
DEV_PATH = Path("data/splits/development.jsonl")
OUTPUT_PATH = Path("summaries/llm_v8_test.jsonl")


def read_jsonl(path):
    with path.open("r", encoding="utf-8") as file:
        return [json.loads(line) for line in file if line.strip()]


def validated_summary(record, expected_id):
    if record.get("registrationNumber") != expected_id:
        raise ValueError(f"Unexpected registration number for {expected_id}")
    summary = record.get("summary")
    if not isinstance(summary, str) or not summary.strip():
        raise ValueError(f"Missing or empty summary for {expected_id}")
    return summary


def main():
    test = read_jsonl(TEST_PATH)
    dev = read_jsonl(DEV_PATH)
    test_ids = [company["registrationNumber"] for company in test]
    dev_ids = {company["registrationNumber"] for company in dev}
    if len(test) != 20 or len(set(test_ids)) != 20:
        raise ValueError("Expected exactly 20 distinct held-out companies")
    if set(test_ids) & dev_ids:
        raise ValueError("Development and test IDs overlap")

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    completed = {}
    if OUTPUT_PATH.exists():
        for record in read_jsonl(OUTPUT_PATH):
            registration = record["registrationNumber"]
            if registration not in test_ids or registration in completed:
                raise ValueError(f"Unexpected or duplicate saved company: {registration}")
            completed[registration] = validated_summary(record, registration)

    print(f"Previously completed: {len(completed)} / {len(test)}")
    print("Using the existing Version 8 prompt without modification.")

    for index, company in enumerate(test, start=1):
        registration = company["registrationNumber"]
        if registration in completed:
            print(f"[{index}/{len(test)}] Already completed: {registration}")
            continue

        trial_file = Path("summaries") / (
            f"llm_trial_v8_{registration.lower().replace('-', '_')}.jsonl"
        )
        print(f"[{index}/{len(test)}] Processing: {registration}", flush=True)

        if not trial_file.exists():
            environment = os.environ.copy()
            environment["TARGET_ID"] = registration
            environment["INPUT_FILE"] = str(TEST_PATH)
            environment["PYTHONIOENCODING"] = "utf-8"
            result = subprocess.run(
                [sys.executable, "llm_summarizer.py"],
                env=environment,
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            if result.returncode != 0:
                print("Generation failed. Saved summaries remain intact.")
                print(result.stderr[-4000:])
                break
            time.sleep(3)

        try:
            records = read_jsonl(trial_file)
            if len(records) != 1:
                raise ValueError("Expected exactly one summary in the trial file")
            record = records[0]
            summary = validated_summary(record, registration)
        except (OSError, ValueError, KeyError, json.JSONDecodeError) as error:
            print(f"Cannot use trial file for {registration}: {error}")
            print("Inspect the trial file before rerunning. Other summaries were preserved.")
            break

        with OUTPUT_PATH.open("a", encoding="utf-8") as file:
            file.write(json.dumps({
                "registrationNumber": registration,
                "summary": summary,
            }, ensure_ascii=False) + "\n")
        completed[registration] = summary
        print(f"Saved: {registration}")

    print("\n=== Held-out LLM generation ===")
    print(f"Test companies: {len(test)}")
    print(f"LLM summaries completed: {len(completed)}")
    print(f"Remaining: {len(test) - len(completed)}")
    print(f"Output: {OUTPUT_PATH}")
    if len(completed) < len(test):
        print("Incomplete. Resolve the error or rate limit, then rerun to resume.")
    else:
        print("All held-out LLM summaries generated.")


if __name__ == "__main__":
    main()

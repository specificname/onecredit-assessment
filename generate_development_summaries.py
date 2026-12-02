
import json
import os
import subprocess
import sys
import time
from pathlib import Path


# Step 1: Load the development companies
input_file = Path("data/splits/development.jsonl")
output_file = Path("summaries/llm_v8_dev.jsonl")

with input_file.open("r", encoding="utf-8") as file:
    companies = [
        json.loads(line)
        for line in file
        if line.strip()
    ]

company_ids = [
    company["registrationNumber"]
    for company in companies
]

assert len(companies) == 30
assert len(set(company_ids)) == 30

output_file.parent.mkdir(exist_ok=True)


# Step 2: Load previously completed summaries
completed = {}

if output_file.exists():
    with output_file.open("r", encoding="utf-8") as file:
        for line in file:
            if not line.strip():
                continue

            record = json.loads(line)
            registration = record["registrationNumber"]

            if registration in completed:
                raise ValueError(
                    f"Duplicate summary: {registration}"
                )

            if registration not in company_ids:
                raise ValueError(
                    f"Unexpected company: {registration}"
                )

            completed[registration] = record["summary"]

print("Previously completed:", len(completed))


# Step 3: Generate summaries sequentially
for index, company in enumerate(companies, start=1):

    registration = company["registrationNumber"]
    name = company["profile"]["companyName"]

    if registration in completed:
        print(f"[{index}/30] Skipping completed: {name}")
        continue

    print(f"\n[{index}/30] Processing: {name}")

    trial_file = Path("summaries") / (
        f"llm_trial_v8_"
        f"{registration.lower().replace('-', '_')}.jsonl"
    )

    # Reuse an existing Version 8 trial if available.
    if not trial_file.exists():

        environment = os.environ.copy()
        environment["TARGET_ID"] = registration

        # Use UTF-8 encoding for the child Python process
        environment["PYTHONIOENCODING"] = "utf-8"

        result = subprocess.run(
            [sys.executable, "llm_summarizer.py"],
            env=environment,
            capture_output=True,
            text=True,
            encoding="utf-8"
        )

        if result.returncode != 0:
            print("Generation failed:")
            print(result.stderr)
            print("Completed summaries have been preserved.")
            break

        # Space out API requests
        time.sleep(3)

    # Step 4: Read and validate the generated summary
    try:
        with trial_file.open("r", encoding="utf-8") as file:
            records = [
                json.loads(line)
                for line in file
                if line.strip()
            ]

        if len(records) != 1:
            raise ValueError("Expected exactly one summary")

        record = records[0]

        if record["registrationNumber"] != registration:
            raise ValueError("Registration number mismatch")

        summary = record["summary"]

        if not isinstance(summary, str) or not summary.strip():
            raise ValueError("Empty or invalid summary")

    except (OSError, ValueError, KeyError) as error:
        print(f"Validation failed: {error}")
        break

    # Step 5: Append to the combined output
    with output_file.open("a", encoding="utf-8") as file:
        file.write(
            json.dumps(record, ensure_ascii=False) + "\n"
        )

    completed[registration] = summary
    print(f"Saved: {registration}")


# Step 6: Display completion status
print("\n=== Generation Results ===")
print("Development companies:", len(companies))
print("Summaries completed:", len(completed))
print("Summaries remaining:", len(companies) - len(completed))
print("Output file:", output_file)

if len(completed) == len(companies):
    print("\nAll development summaries generated!")
else:
    print("\nGeneration incomplete. Rerun to resume.")

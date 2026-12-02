
import json
from pathlib import Path

# Load the development dataset
dev_file = Path("data/splits/development.jsonl")

with dev_file.open("r", encoding="utf-8") as file:
    companies = [
        json.loads(line)
        for line in file
        if line.strip()
    ]

# Load the generated baseline summaries
summary_file = Path("summaries/baseline_dev.jsonl")

with summary_file.open("r", encoding="utf-8") as file:
    summaries = [
        json.loads(line)
        for line in file
        if line.strip()
    ]

# Extract registration numbers
dev_ids = {
    company["registrationNumber"]
    for company in companies
}

summary_ids = [
    summary["registrationNumber"]
    for summary in summaries
]

# Check for missing and unexpected companies
missing_ids = dev_ids - set(summary_ids)
extra_ids = set(summary_ids) - dev_ids

# Check for duplicate summaries
duplicate_count = len(summary_ids) - len(set(summary_ids))

# Check for empty summaries
empty_count = sum(
    not isinstance(s.get("summary"), str)
    or not s["summary"].strip()
    for s in summaries
)

print("=== Baseline Validation ===")
print("Development companies:", len(companies))
print("Generated summaries:", len(summaries))
print("Missing summaries:", len(missing_ids))
print("Unexpected company IDs:", len(extra_ids))
print("Duplicate summaries:", duplicate_count)
print("Empty summaries:", empty_count)

print("\nMissing IDs:", sorted(missing_ids))
print("Unexpected IDs:", sorted(extra_ids))

if (
    not missing_ids
    and not extra_ids
    and duplicate_count == 0
    and empty_count == 0
):
    print("\nBaseline validation PASSED!")
else:
    print("\nBaseline validation FAILED!")

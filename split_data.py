
import json
import random
from pathlib import Path

# Step 1: Load the original dataset
input_file = Path("data/companies.jsonl")

with input_file.open("r", encoding="utf-8") as file:
    companies = [
        json.loads(line)
        for line in file
        if line.strip()
    ]

print("Total companies:", len(companies))

# Step 2: Check the number of records and unique IDs
assert len(companies) == 50, "Expected 50 companies"

company_ids = [c["registrationNumber"] for c in companies]

assert len(set(company_ids)) == 50, (
    "Duplicate registration numbers detected"
)

# Step 3: Randomly shuffle the records
# A fixed seed ensures reproducibility
companies.sort(key=lambda c: c["registrationNumber"])

random.seed(42)
random.shuffle(companies)

# Step 4: Split into development and test datasets
development_data = companies[:30]
test_data = companies[30:]

# Verify there is no overlap
dev_ids = {c["registrationNumber"] for c in development_data}
test_ids = {c["registrationNumber"] for c in test_data}

assert dev_ids.isdisjoint(test_ids)

# Step 5: Create an output folder
output_dir = Path("data/splits")
output_dir.mkdir(parents=True, exist_ok=True)

# Step 6: Save the datasets as JSONL files
def save_jsonl(records, filepath):
    with filepath.open("w", encoding="utf-8") as file:
        for record in records:
            file.write(
                json.dumps(record, ensure_ascii=False) + "\n"
            )

save_jsonl(
    development_data,
    output_dir / "development.jsonl"
)

save_jsonl(
    test_data,
    output_dir / "test.jsonl"
)

# Step 7: Display the results
print("Development companies:", len(development_data))
print("Test companies:", len(test_data))
print("Overlapping companies:", len(dev_ids & test_ids))
print("Dataset splitting completed successfully!")

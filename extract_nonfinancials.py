
import json
import csv
from pathlib import Path


# Step 1: Load the development dataset
input_file = Path("data/splits/development.jsonl")

with input_file.open("r", encoding="utf-8") as file:
    companies = [
        json.loads(line)
        for line in file
        if line.strip()
    ]

print("Development companies loaded:", len(companies))


# Step 2: Helper functions
def count_records(records):
    if isinstance(records, list):
        return len(records)
    return None


def to_json_text(value):
    return json.dumps(value, ensure_ascii=False)


# Step 3: Extract non-financial information
results = []

for company in companies:

    registration_number = company["registrationNumber"]

    profile = company.get("profile") or {}
    relationships = company.get("relationships") or {}
    litigation = company.get("litigation") or {}

    directors = relationships.get("directors")
    shareholders = relationships.get("shareholders")
    cases = litigation.get("cases")

    result = {
        "Registration Number": registration_number,
        "Company": profile.get("companyName"),
        "Status": profile.get("status"),
        "Company Type": profile.get("companyType"),
        "Incorporation Date": profile.get("incorporationDate"),
        "Industry": profile.get("industry"),
        "State": profile.get("state"),
        "Nature of Business": profile.get("natureOfBusiness"),
        "Share Capital (RM)": profile.get("shareCapital"),
        "Former Names": to_json_text(
            profile.get("formerNames")
        ),

        "Number of Directors": count_records(directors),
        "Number of Shareholders": count_records(shareholders),
        "Number of Litigation Cases": count_records(cases),

        "Director Details": to_json_text(directors),
        "Shareholder Details": to_json_text(shareholders),
        "Litigation Details": to_json_text(cases)
    }

    results.append(result)


# Step 4: Save results to CSV
output_dir = Path("outputs")
output_dir.mkdir(exist_ok=True)

output_file = output_dir / "development_nonfinancials.csv"

with output_file.open(
    "w", encoding="utf-8-sig", newline=""
) as file:

    writer = csv.DictWriter(
        file,
        fieldnames=list(results[0].keys())
    )

    writer.writeheader()
    writer.writerows(results)


# Step 5: Display the results
print("\nCompanies processed:", len(results))
print("Output saved to:", output_file)

print("\n=== First 5 Companies ===")

for row in results[:5]:

    print("\nCompany:", row["Company"])
    print("Registration:", row["Registration Number"])
    print("Status:", row["Status"])
    print("Industry:", row["Industry"])
    print("Nature of Business:", row["Nature of Business"])
    print("Directors:", row["Number of Directors"])
    print("Shareholders:", row["Number of Shareholders"])
    print("Litigation Cases:", row["Number of Litigation Cases"])


# Step 6: Inspect examples of nested records
print("\n=== Nested Record Examples ===")

for category in ["directors", "shareholders", "cases"]:

    for company in companies:

        if category == "cases":
            records = (company.get("litigation") or {}).get(
                "cases"
            )
        else:
            records = (
                company.get("relationships") or {}
            ).get(category)

        if isinstance(records, list) and records:
            print(f"\nExample {category} record:")

            print(json.dumps(
                records[0],
                indent=2,
                ensure_ascii=False
            ))
            break

    else:
        print(f"\nNo non-empty {category} lists found.")

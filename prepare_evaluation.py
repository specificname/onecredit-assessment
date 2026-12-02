
import csv
import json
from pathlib import Path


# Step 1: Select 10 development companies
selected_companies = {
    "SYN-000923": "Declining revenue and negative cash flow",
    "SYN-001203": "Missing financials and plaintiff case",
    "SYN-000545": "Winding-up status and litigation",
    "SYN-000785": "Net loss and negative cash flow",
    "SYN-001158": "Only one financial year",
    "SYN-000397": "Multiple litigation cases",
    "SYN-001645": "No financial flags or litigation",
    "SYN-000029": "Negative free cash flow",
    "SYN-000451": "Financial flags and litigation",
    "SYN-000333": "Missing financial statements"
}


# Step 2: Load development companies
with open(
    "data/splits/development.jsonl",
    "r",
    encoding="utf-8"
) as file:
    companies = {
        record["registrationNumber"]: record
        for line in file
        if line.strip()
        for record in [json.loads(line)]
    }


# Step 3: Load baseline summaries
with open(
    "summaries/baseline_dev.jsonl",
    "r",
    encoding="utf-8"
) as file:
    summaries = {
        record["registrationNumber"]: record["summary"]
        for line in file
        if line.strip()
        for record in [json.loads(line)]
    }


# Step 4: Create the evaluation rows
results = []

for registration_number, reason in selected_companies.items():

    if registration_number not in companies:
        raise ValueError(
            f"Company not in development set: {registration_number}"
        )

    if registration_number not in summaries:
        raise ValueError(
            f"Missing summary: {registration_number}"
        )

    company = companies[registration_number]

    results.append({
        "Registration Number": registration_number,
        "Company": company["profile"]["companyName"],
        "Selection Reason": reason,
        "Factual Accuracy (1-5)": "",
        "Coverage (1-5)": "",
        "Relevance (1-5)": "",
        "Readability (1-5)": "",
        "Errors or Missing Facts": "",
        "Evaluation Notes": ""
    })


# Step 5: Save evaluation template
output_file = Path("outputs/baseline_evaluation.csv")
output_file.parent.mkdir(exist_ok=True)

with output_file.open(
    "w",
    encoding="utf-8-sig",
    newline=""
) as file:

    writer = csv.DictWriter(
        file,
        fieldnames=list(results[0].keys())
    )

    writer.writeheader()
    writer.writerows(results)


print("Evaluation companies selected:", len(results))
print("Template saved to:", output_file)
print("\nCompanies selected:")

for result in results:
    print(result["Registration Number"], "-", result["Company"])

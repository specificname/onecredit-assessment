import json

# Load the company records
companies = []

with open("data/companies.jsonl", "r", encoding="utf-8") as file:
    for line in file:
        company = json.loads(line)
        companies.append(company)

# Display the number of records
print("Total number of companies:", len(companies))

# Display the available fields
print("\nAvailable fields:")
print(list(companies[0].keys()))

# Display the first company record
print("\nFirst company record:")
print(json.dumps(companies[0], indent=2, ensure_ascii=False))

# Explore the structure of the first company
print("\n=== Company Record Structure ===")

first_company = companies[0]

for key, value in first_company.items():

    if isinstance(value, dict):
        print(f"\n{key}: Dictionary")
        print("Fields:", list(value.keys()))

    elif isinstance(value, list):
        print(f"\n{key}: List")
        print("Number of items:", len(value))

        if value and isinstance(value[0], dict):
            print("Fields in first item:", list(value[0].keys()))

    else:
        print(f"\n{key}: {value}")


# Explore nested company information
first_company = companies[0]

print("\n=== Relationships ===")
print(json.dumps(
    first_company["relationships"],
    indent=2,
    ensure_ascii=False
))

print("\n=== Financials ===")
print(json.dumps(
    first_company["financials"],
    indent=2,
    ensure_ascii=False
))

print("\n=== Litigation ===")
print(json.dumps(
    first_company["litigation"],
    indent=2,
    ensure_ascii=False
))

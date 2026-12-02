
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


# Step 2: Define a function to calculate percentage change
def percentage_change(old_value, new_value):
    if old_value is None or new_value is None:
        return None

    # Avoid misleading growth percentages when the
    # starting amount is zero or negative.
    if old_value <= 0:
        return None

    return round(
        (new_value - old_value) / old_value * 100,
        2
    )


# Step 3: Extract financial information
results = []

for company in companies:

    registration_number = company["registrationNumber"]
    company_name = company["profile"]["companyName"]

    financial_years = company.get("financials", {}).get(
        "years", []
    )

    if not financial_years:
        print("No financial data:", registration_number)
        continue

    # Sort financial records chronologically
    financial_years = sorted(
        financial_years,
        key=lambda x: x["financialYear"]
    )

    earliest = financial_years[0]
    latest = financial_years[-1]
    
    earliest_statements = earliest.get("statements", {})
    latest_statements = latest.get("statements", {})

    latest_ratios = latest.get("ratiosAndMetrics", {})

    profitability = latest_ratios.get("profitability", {})
    liquidity = latest_ratios.get(
        "liquidityAndCashFlow", {}
    )
    capital = latest_ratios.get("capitalStructure", {})

    # Extract values used for trend calculations
    earliest_revenue = earliest_statements.get("revenue")
    latest_revenue = latest_statements.get("revenue")

    earliest_profit = earliest_statements.get(
        "profitAfterTax"
    )
    latest_profit = latest_statements.get(
        "profitAfterTax"
    )

    if earliest["financialYear"] == latest["financialYear"]:
        earliest_revenue = None
        earliest_profit = None

    net_margin = profitability.get("netProfitMargin")

    # Store the extracted financial metrics
    result = {
        "Registration Number": registration_number,
        "Company": company_name,
        "Earliest FY": earliest["financialYear"],
        "Latest FY": latest["financialYear"],

        "Revenue (RM)": latest_revenue,
        "Revenue Change (%)": percentage_change(
            earliest_revenue, latest_revenue
        ),

        "Profit After Tax (RM)": latest_profit,
        "Profit Change (%)": percentage_change(
            earliest_profit, latest_profit
        ),

        "Net Profit Margin (%)": (
            round(net_margin * 100, 2)
            if net_margin is not None else None
        ),

        "Operating Cash Flow (RM)": latest_statements.get(
            "operatingCashFlow"
        ),

        "Free Cash Flow (RM)": liquidity.get(
            "freeCashFlow"
        ),

        "Quick Ratio": liquidity.get("quickRatio"),

        "Interest Coverage Ratio": capital.get(
            "interestCoverageRatio"
        ),

        "Debt Service Coverage Ratio": capital.get(
            "debtServiceCoverageRatio"
        ),

        "Leverage Ratio": capital.get("leverageRatio"),

        "Audit Opinion": latest.get(
            "audit", {}
        ).get("opinion")
    }

    results.append(result)


# Step 4: Save the extracted metrics to CSV
output_dir = Path("outputs")
output_dir.mkdir(exist_ok=True)

output_file = output_dir / "development_financials.csv"

if results:
    with output_file.open(
        "w", newline="", encoding="utf-8-sig"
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
    print("Latest financial year:", row["Latest FY"])
    print("Revenue (RM):", row["Revenue (RM)"])
    print("Revenue change (%):", row["Revenue Change (%)"])
    print("Profit after tax (RM):", row["Profit After Tax (RM)"])
    print("Net profit margin (%):", row["Net Profit Margin (%)"])
    print("Free cash flow (RM):", row["Free Cash Flow (RM)"])
    print("Debt service coverage:", row["Debt Service Coverage Ratio"])

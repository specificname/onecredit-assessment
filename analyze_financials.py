
import csv
from collections import Counter
from pathlib import Path

# Step 1: Load the financial metrics
input_file = Path("outputs/development_financials.csv")

with input_file.open("r", encoding="utf-8-sig", newline="") as file:
    companies = list(csv.DictReader(file))

print("Companies loaded:", len(companies))


# Step 2: Convert CSV values into numbers
def to_number(value):
    if value is None or value.strip() == "":
        return None
    return float(value)


# Step 3: Identify financial indicators
results = []

for company in companies:
    flags = []
    flagged_values = []

    revenue_change = to_number(
        company["Revenue Change (%)"]
    )
    profit = to_number(
        company["Profit After Tax (RM)"]
    )
    operating_cash = to_number(
        company["Operating Cash Flow (RM)"]
    )
    free_cash = to_number(
        company["Free Cash Flow (RM)"]
    )
    quick_ratio = to_number(
        company["Quick Ratio"]
    )
    debt_coverage = to_number(
        company["Debt Service Coverage Ratio"]
    )

    # Check for declining revenue
    if revenue_change is not None and revenue_change < 0:
        flags.append("Revenue declined")
        flagged_values.append(f"{revenue_change:.2f}%")

    # Check for a net loss
    if profit is not None and profit < 0:
        flags.append("Net loss")
        flagged_values.append(f"-RM{abs(profit):,.0f}")

    # Check operating cash flow
    if operating_cash is not None and operating_cash < 0:
        flags.append("Negative operating cash flow")
        flagged_values.append(f"-RM{abs(operating_cash):,.0f}")

    # Check free cash flow
    if free_cash is not None and free_cash < 0:
        flags.append("Negative free cash flow")
        flagged_values.append(f"-RM{abs(free_cash):,.0f}")

    # Check short-term liquidity
    if quick_ratio is not None and quick_ratio < 1:
        flags.append("Quick ratio below 1")
        flagged_values.append(f"{quick_ratio:.4f}")

    # Check debt service coverage
    if debt_coverage is not None and debt_coverage < 1:
        flags.append("Debt service coverage below 1")
        flagged_values.append(f"{debt_coverage:.4f}")

    results.append({
        "Registration Number": company["Registration Number"],
        "Company": company["Company"],
        "Number of Flags": len(flags),
        "Financial Indicators": "; ".join(flags),
        "Flagged Values": "; ".join(flagged_values)
    })


# Step 4: Save the results to CSV
output_file = Path("outputs/financial_indicators.csv")

with output_file.open(
    "w", encoding="utf-8-sig", newline=""
) as file:
    writer = csv.DictWriter(
        file,
        fieldnames=[
            "Registration Number",
            "Company",
            "Number of Flags",
            "Financial Indicators",
            "Flagged Values"
        ]
    )

    writer.writeheader()
    writer.writerows(results)


# Step 5: Count each indicator
indicator_counts = Counter()

for result in results:
    if result["Financial Indicators"]:
        for flag in result["Financial Indicators"].split("; "):
            indicator_counts[flag] += 1


print("\n=== Financial Indicator Counts ===")

for indicator, count in indicator_counts.most_common():
    print(f"{indicator}: {count}")


# Step 6: Display companies with multiple flags
print("\n=== Companies With Multiple Flags ===")

for result in results:
    if result["Number of Flags"] >= 2:
        print(f"\n{result['Company']}")
        print("Registration:", result["Registration Number"])
        print("Number of flags:", result["Number of Flags"])
        print("Indicators:", result["Financial Indicators"])


print("\nAnalysis completed!")
print("Results saved to:", output_file)

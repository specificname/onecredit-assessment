
import json
from pathlib import Path


def format_money(value):
    if value is None:
        return "Not available"

    if value < 0:
        return f"Negative RM{abs(value):,.0f}"

    return f"RM{value:,.0f}"


def format_profit(value):
    if value is None:
        return "Not available"

    if value < 0:
        return f"Net loss of RM{abs(value):,.0f}"

    return f"Profit after tax of RM{value:,.0f}"


def describe_change(label, old_value, new_value, old_year, new_year):
    if old_value is None or new_value is None:
        return "Not available"

    if old_year == new_year:
        return "Only one financial year available"

    if new_value > old_value:
        direction = "increased"
    elif new_value < old_value:
        direction = "decreased"
    else:
        direction = "remained unchanged"

    return (
        f"{label} {direction} from "
        f"{format_money(old_value)} in FY{old_year} "
        f"to {format_money(new_value)} in FY{new_year}."
    )


def prepare_financial_facts(company):
    financial_years = (
        company.get("financials") or {}
    ).get("years", [])

    if not financial_years:
        return {
            "financial_data_available": False,
            "note": "No financial statements in the supplied record."
        }

    years = sorted(
        financial_years,
        key=lambda x: x["financialYear"]
    )

    earliest = years[0]
    latest = years[-1]

    old_year = earliest["financialYear"]
    new_year = latest["financialYear"]

    old_statements = earliest.get("statements") or {}
    new_statements = latest.get("statements") or {}

    old_ratios = earliest.get("ratiosAndMetrics") or {}
    new_ratios = latest.get("ratiosAndMetrics") or {}

    old_capital = old_ratios.get("capitalStructure") or {}
    new_capital = new_ratios.get("capitalStructure") or {}

    cash_metrics = (
        new_ratios.get("liquidityAndCashFlow") or {}
    )

    # Prepare the financial facts
    facts = {
        "financial_data_available": True,
        "earliest_year": old_year,
        "latest_year": new_year,

        "revenue_trend": describe_change(
            "Revenue",
            old_statements.get("revenue"),
            new_statements.get("revenue"),
            old_year,
            new_year
        ),

        "earliest_profit": format_profit(
            old_statements.get("profitAfterTax")
        ),

        "latest_profit": format_profit(
            new_statements.get("profitAfterTax")
        ),

        "latest_operating_cash_flow": format_money(
            new_statements.get("operatingCashFlow")
        ),

        "latest_free_cash_flow": format_money(
            cash_metrics.get("freeCashFlow")
        ),

        "latest_debt_service_coverage_ratio": (
            new_capital.get("debtServiceCoverageRatio")
        ),

        "latest_leverage_ratio": (
            new_capital.get("leverageRatio")
        )
    }

    # Add a comparison of debt service coverage
    old_dscr = old_capital.get("debtServiceCoverageRatio")
    new_dscr = new_capital.get("debtServiceCoverageRatio")

    if (
        old_dscr is not None
        and new_dscr is not None
        and old_year != new_year
    ):
        direction = (
            "increased" if new_dscr > old_dscr
            else "decreased" if new_dscr < old_dscr
            else "remained unchanged"
        )

        facts["dscr_trend"] = (
            f"Debt service coverage ratio {direction} "
            f"from {old_dscr:.4f} in FY{old_year} "
            f"to {new_dscr:.4f} in FY{new_year}."
        )
    else:
        facts["dscr_trend"] = "Not available"

    return facts



if __name__ == "__main__":

    # Test on one development company
    input_file = Path("data/splits/development.jsonl")

    with input_file.open("r", encoding="utf-8") as file:
        companies = [
            json.loads(line)
            for line in file
            if line.strip()
        ]

    target_id = "SYN-000785"

    company = next(
        c for c in companies
        if c["registrationNumber"] == target_id
    )

    # Prepare the financial facts
    financial_facts = prepare_financial_facts(company)

    # Display the results
    print("\n=== Structured Financial Facts ===\n")

    print(json.dumps(
        financial_facts,
        indent=2,
        ensure_ascii=False
    ))

    # Save for inspection
    output_dir = Path("outputs")
    output_dir.mkdir(exist_ok=True)

    output_file = output_dir / "structured_financial_facts.json"

    with output_file.open("w", encoding="utf-8") as file:
        json.dump(
            financial_facts,
            file,
            indent=2,
            ensure_ascii=False
        )

    print("\nSaved to:", output_file)

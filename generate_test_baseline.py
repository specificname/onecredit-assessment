"""Generate holdout baseline summaries with the same rules as baseline_summarizer.py.

Run from the ds-take-home project root:
    uv run python generate_test_baseline.py

Reads data/splits/test.jsonl. Never modifies the development CSVs or summaries.
"""

import json
from pathlib import Path

TEST_PATH = Path("data/splits/test.jsonl")
DEV_PATH = Path("data/splits/development.jsonl")
OUTPUT_PATH = Path("summaries/baseline_test.jsonl")


def rm(value):
    if value is None or str(value).strip() == "":
        return None
    amount = float(value)
    if amount < 0:
        return f"-RM{abs(amount):,.0f}"
    return f"RM{amount:,.0f}"


def item_count(n, word):
    return f"{n} {word}" if n == 1 else f"{n} {word}s"


# This function is copied from the original baseline_summarizer.py.
# Keep its selection rules unchanged for the held-out comparison.
def make_summary(profile, financial, flagged):
    name = profile["Company"]
    reg = profile["Registration Number"]
    state = profile["State"]
    status = profile["Status"].lower()
    activity = profile["Nature of Business"].strip().rstrip(".")

    sentences = [
        f"{name} ({reg}) is recorded as {status}, with {state} listed as its state. "
        f"Its business activity is described as {activity}."
    ]

    directors = json.loads(profile["Director Details"])
    shareholders = json.loads(profile["Shareholder Details"])
    ownership = (
        f"The records list {item_count(len(directors), 'director')} and "
        f"{item_count(len(shareholders), 'shareholder')}"
    )
    if shareholders:
        largest = max(shareholders, key=lambda sh: float(sh.get("percentage") or 0))
        ownership += (
            f"; the largest reported shareholder is {largest['name']} "
            f"({float(largest['percentage']):.2f}%)"
        )
    sentences.append(ownership + ".")

    if financial is None:
        sentences.append("No financial statements are available in the supplied record.")
    else:
        fy = financial["Latest FY"]
        revenue = rm(financial["Revenue (RM)"])
        pat = rm(financial["Profit After Tax (RM)"])
        figures = []
        if revenue:
            figures.append(f"revenue of {revenue}")
        if pat:
            figures.append(f"profit after tax of {pat}")
        if figures:
            sentences.append(f"In FY{fy}, the company reported " + " and ".join(figures) + ".")

        old_year = financial["Earliest FY"]
        change = financial["Revenue Change (%)"].strip()
        if change and old_year != fy:
            delta = float(change)
            if delta < 0:
                sentences.append(f"Revenue declined by {abs(delta):.2f}% from FY{old_year} to FY{fy}.")
            elif delta > 0:
                sentences.append(f"Revenue increased by {delta:.2f}% from FY{old_year} to FY{fy}.")
            else:
                sentences.append(f"Revenue was unchanged between FY{old_year} and FY{fy}.")

        if flagged and flagged["Financial Indicators"]:
            names = flagged["Financial Indicators"].split("; ")
            values = flagged["Flagged Values"].split("; ")
            # Revenue changes and net losses are already described above.
            watch = [
                f"{label.lower()} ({value})"
                for label, value in zip(names, values)
                if label not in {"Revenue declined", "Net loss"}
            ]
            if watch:
                sentences.append("Other financial indicators include " + ", ".join(watch[:3]) + ".")

    cases = json.loads(profile["Litigation Details"])
    if not cases:
        sentences.append("No litigation cases are recorded in the supplied data.")
    else:
        pending = sum(c.get("status") == "Pending" for c in cases)
        legal = f"The data lists {item_count(len(cases), 'litigation case')}"
        if pending:
            legal += f", including {pending} marked pending"
        sentences.append(legal + ".")

        # Prefer a pending case with the company as defendant; otherwise the latest case.
        example = max(
            cases,
            key=lambda c: (
                c.get("role") == "defendant" and c.get("status") == "Pending",
                c.get("status") == "Pending",
                c.get("filedOn", ""),
            ),
        )
        claim = rm(example.get("claimAmount"))
        case_sentence = (
            f"For example, {example['caseNumber']} is a {example['caseType'].lower()} "
            f"case listing the company as {example['role']} "
            f"(status: {example['status'].lower()}"
        )
        if claim:
            case_sentence += f"; stated claim amount: {claim}"
        sentences.append(case_sentence + ").")

    return " ".join(sentences)


def profile_row(company):
    profile = company.get("profile") or {}
    relationships = company.get("relationships") or {}
    litigation = company.get("litigation") or {}
    # Normalize absent collections: source examples use arrays for each collection.
    directors = relationships.get("directors") or []
    shareholders = relationships.get("shareholders") or []
    cases = litigation.get("cases") or []
    if not all(isinstance(items, list) for items in (directors, shareholders, cases)):
        raise ValueError(f"Invalid relationship/litigation collection: {company['registrationNumber']}")
    return {
        "Company": profile.get("companyName") or "",
        "Registration Number": company["registrationNumber"],
        "State": profile.get("state") or "Not specified",
        "Status": profile.get("status") or "Not specified",
        "Nature of Business": profile.get("natureOfBusiness") or "Not specified",
        "Director Details": json.dumps(directors, ensure_ascii=False),
        "Shareholder Details": json.dumps(shareholders, ensure_ascii=False),
        "Litigation Details": json.dumps(cases, ensure_ascii=False),
    }


def financial_row(company):
    years = (company.get("financials") or {}).get("years") or []
    if not years:
        return None
    years = sorted(years, key=lambda y: y["financialYear"])
    earliest, latest = years[0], years[-1]
    old_statements = earliest.get("statements") or {}
    new_statements = latest.get("statements") or {}
    old_revenue = old_statements.get("revenue")
    new_revenue = new_statements.get("revenue")
    # Match the original extract_financials.py: only compute a change
    # with two distinct financial years and positive starting revenue.
    if (earliest["financialYear"] == latest["financialYear"]
            or old_revenue is None or new_revenue is None
            or old_revenue <= 0):
        revenue_change = ""
    else:
        revenue_change = str(round((new_revenue - old_revenue) / old_revenue * 100, 2))
    return {
        "Earliest FY": str(earliest["financialYear"]),
        "Latest FY": str(latest["financialYear"]),
        "Revenue (RM)": new_revenue,
        "Revenue Change (%)": revenue_change,
        "Profit After Tax (RM)": new_statements.get("profitAfterTax"),
        "Operating Cash Flow (RM)": new_statements.get("operatingCashFlow"),
        "Free Cash Flow (RM)": ((latest.get("ratiosAndMetrics") or {})
                               .get("liquidityAndCashFlow") or {}).get("freeCashFlow"),
        "Quick Ratio": ((latest.get("ratiosAndMetrics") or {})
                        .get("liquidityAndCashFlow") or {}).get("quickRatio"),
        "Debt Service Coverage Ratio": ((latest.get("ratiosAndMetrics") or {})
                                        .get("capitalStructure") or {}).get("debtServiceCoverageRatio"),
    }


def flagged_row(financial):
    if financial is None:
        return None
    flags, values = [], []
    change = financial["Revenue Change (%)"]
    if change != "" and float(change) < 0:
        flags.append("Revenue declined")
        values.append(f"{float(change):.2f}%")
    profit = financial["Profit After Tax (RM)"]
    if profit is not None and profit < 0:
        flags.append("Net loss")
        values.append(f"-RM{abs(profit):,.0f}")
    operating_cash = financial["Operating Cash Flow (RM)"]
    if operating_cash is not None and operating_cash < 0:
        flags.append("Negative operating cash flow")
        values.append(f"-RM{abs(operating_cash):,.0f}")
    free_cash = financial["Free Cash Flow (RM)"]
    if free_cash is not None and free_cash < 0:
        flags.append("Negative free cash flow")
        values.append(f"-RM{abs(free_cash):,.0f}")
    quick = financial["Quick Ratio"]
    if quick is not None and quick < 1:
        flags.append("Quick ratio below 1")
        values.append(f"{quick:.4f}")
    dscr = financial["Debt Service Coverage Ratio"]
    if dscr is not None and dscr < 1:
        flags.append("Debt service coverage below 1")
        values.append(f"{dscr:.4f}")
    return {
        "Financial Indicators": "; ".join(flags),
        "Flagged Values": "; ".join(values),
    }


def load_jsonl(path):
    with path.open("r", encoding="utf-8") as file:
        return [json.loads(line) for line in file if line.strip()]


def main():
    test = load_jsonl(TEST_PATH)
    dev = load_jsonl(DEV_PATH)
    test_ids = [c["registrationNumber"] for c in test]
    dev_ids = {c["registrationNumber"] for c in dev}
    if len(test) != 20 or len(set(test_ids)) != 20:
        raise ValueError("Expected exactly 20 test companies with unique registration numbers")
    if any(reg in dev_ids for reg in test_ids):
        raise ValueError("Development/test overlap detected")

    results = []
    for company in test:
        financial = financial_row(company)
        result = {
            "registrationNumber": company["registrationNumber"],
            "summary": make_summary(
                profile_row(company), financial, flagged_row(financial)
            ),
        }
        results.append(result)

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    temp_path = OUTPUT_PATH.with_suffix(".jsonl.tmp")
    with temp_path.open("w", encoding="utf-8") as file:
        for record in results:
            file.write(json.dumps(record, ensure_ascii=False) + "\n")
    temp_path.replace(OUTPUT_PATH)
    print(f"Held-out companies: {len(test)}")
    print(f"Baseline summaries generated: {len(results)}")
    print(f"Output: {OUTPUT_PATH}")
    print("No development summary files were changed.")


if __name__ == "__main__":
    main()

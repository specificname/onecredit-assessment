import csv
import json
from pathlib import Path


# Step 1: Load our prepared development files

def load_csv(path):
    with path.open("r", encoding="utf-8-sig", newline="") as file:
        return {
            row["Registration Number"]: row
            for row in csv.DictReader(file)
        }


nonfinancial = load_csv(Path("outputs/development_nonfinancials.csv"))
financials = load_csv(Path("outputs/development_financials.csv"))
indicators = load_csv(Path("outputs/financial_indicators.csv"))


# Step 2: Helpers for formatting

def rm(value):
    if value is None or str(value).strip() == "":
        return None
    amount = float(value)
    if amount < 0:
        return f"-RM{abs(amount):,.0f}"
    return f"RM{amount:,.0f}"


def item_count(n, word):
    return f"{n} {word}" if n == 1 else f"{n} {word}s"


# Step 3: Summarise a company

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


# Step 4: Produce JSONL for the viewer
output = Path("summaries/baseline_dev.jsonl")
output.parent.mkdir(parents=True, exist_ok=True)

with output.open("w", encoding="utf-8") as file:
    for reg, company in nonfinancial.items():
        summary = make_summary(company, financials.get(reg), indicators.get(reg))
        file.write(json.dumps({"registrationNumber": reg, "summary": summary}, ensure_ascii=False) + "\n")

print(f"Generated {len(nonfinancial)} summaries.")
print(f"Output saved to: {output}")
print("\nSample summary:\n")
first_reg = next(iter(nonfinancial))
print(make_summary(nonfinancial[first_reg], financials.get(first_reg), indicators.get(first_reg)))

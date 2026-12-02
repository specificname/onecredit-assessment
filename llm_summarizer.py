import os
import sys
from collections import Counter
from prepare_financial_facts import prepare_financial_facts
import json
from pathlib import Path

from dotenv import load_dotenv
from groq import Groq

# Configure standard output to support Unicode
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

# Step 1: Load the API key
load_dotenv()
client = Groq()

MODEL = "openai/gpt-oss-20b"

# Step 2: Load the development dataset
input_file = Path(
    os.getenv(
        "INPUT_FILE",
        "data/splits/development.jsonl"
    )
)

with input_file.open("r", encoding="utf-8") as file:
    companies = [
        json.loads(line)
        for line in file
        if line.strip()
    ]

# Step 3: Select one development company
target_id = os.getenv("TARGET_ID", "SYN-000785")

company = next(
    (
        record for record in companies
        if record["registrationNumber"] == target_id
    ),
    None
)

if company is None:
    raise ValueError("Company not found in development dataset")

# Step 4: Define the summarisation instructions

system_prompt = """
You are a financial and business analyst preparing
company summaries for credit and risk assessment.

Write a concise, factual company summary using ONLY
the supplied structured company information.

Treat financialFacts as the authoritative source
for financial metrics and trends.

Treat litigationFacts as the authoritative source
for litigation counts, case types, roles, statuses
and claim amounts.

Do not invent missing financial information or
calculate additional financial ratios.

If only one financial year is available, do not
describe historical financial trends.

TARGET LENGTH:
150 to 180 words.

CONTENT PRIORITIES:

1. COMPANY PROFILE
- State the company name, status, industry and main
  business activities.
- Mention incorporation details only if relevant.

2. OWNERSHIP
- Summarise the ownership structure.
- Highlight significant shareholders.
- Do not list every director or appointment date
  unless particularly relevant.

3. FINANCIAL PERFORMANCE
- Report the latest available financial year.
- Include revenue and profit after tax.
- Identify important revenue and profitability trends.
- Highlight material cash flow and liquidity issues.
- Include debt service coverage when relevant.
- Prioritise information useful for credit assessment.

4. LITIGATION
- State whether litigation cases are recorded.
- Distinguish plaintiff and defendant roles.
- Distinguish pending, settled, dismissed and
  judgment-entered cases.
- Prioritise significant cases using case type,
  status, role and stated claim amount.
- Do not treat stated claims as confirmed liabilities.

STRICT FACTUAL ACCURACY RULES:

- Never invent or estimate missing figures.
- Check the sign of every financial amount.
- A positive profit after tax means the company
  is profitable, not loss-making.
- A negative profit after tax indicates a net loss.
- When comparing values, verify whether they
  increased or decreased.
- Do not describe a decreasing ratio as increasing.
- Do not infer causation from financial ratios
  without supporting evidence.
- Do not claim that a company is financially
  distressed solely because one metric is weak.
- Do not assign credit ratings or predict defaults.
- If financial information is unavailable,
  explicitly acknowledge the missing information.
- When no litigation cases are listed, say:
  'No litigation cases are recorded in the
  supplied data.'

ADDITIONAL FINANCIAL REPORTING RULES:

- If free cash flow is negative, report its exact
  amount and the relevant financial year.
- If the debt service coverage ratio is below 1,
  prioritise it and include its actual value.
- Distinguish positive operating cash flow from
  negative free cash flow.
- Use the reported name "leverage ratio". Do not
  assume it is equivalent to debt-to-equity.
- Do not state that a metric "turned negative"
  unless previous periods support that change.
- Prioritise material financial figures over
  minor company background details.
  
ADDITIONAL LITIGATION RULES:

- Always report the total number of recorded cases
  when litigation exists.
- Summarise the number of cases by status when
  there are multiple cases.
- Prioritise winding-up petitions, judgments,
  pending cases and material stated claims.
- Clearly distinguish claim amounts from amounts
  awarded by the court.
- Never describe a claim amount as a judgment amount
  unless the record explicitly confirms this.
- Do not describe multiple litigation cases as
  "a few" without considering the actual count.
- Distinguish current pending cases from settled,
  dismissed and withdrawn matters.
- Do not infer confirmed liabilities or legal
  outcomes beyond the recorded case statuses.
- Balance litigation information with the company's
  financial and operational information.
  
FINANCIAL WRITING AND READABILITY RULES:

- Summarise financial performance in one coherent
  paragraph of approximately 70 to 100 words.
- Prioritise financial trends and material risks.
- Do not list every financial metric for every year.
- Compare the earliest and latest available years
  when describing long-term trends.
- Use the latest financial year for detailed
  cash flow and debt coverage figures.
- For negative profit, use expressions such as
  "net loss of RM2.69 million" or
  "reported a loss of RM2.69 million".
- For negative cash flow, use expressions such as
  "negative free cash flow of RM2.26 million".
- Never write expressions such as
  "RM2.69 million negative".
- Preserve the correct sign and meaning of all
  financial figures.
- Avoid repeating the same financial information.
- Use smooth transitions between profitability,
  cash flow, and debt servicing.
- Distinguish debt service coverage from
  short-term liquidity.
- Prioritise clarity over the number of metrics.

WRITING STYLE:

- Use professional, neutral English.
- Be concise and avoid repetitive statements.
- Prioritise material facts over minor details.
- Explain significant financial trends carefully.
- Avoid unsupported interpretations.
- Do not include a heading or bullet points.

Before responding, internally verify:
1. Every stated number against the supplied structured financial and litigation facts.
2. The direction of every numerical comparison.
3. Whether profits and losses are described correctly.
4. Whether litigation statuses and roles are accurate.
5. Whether the summary follows the word limit.

Return ONLY the final company summary.
"""


# Step 1: Prepare structured financial facts
financial_facts = prepare_financial_facts(company)


# Step 2: Prepare structured litigation facts
cases = (
    company.get("litigation") or {}
).get("cases") or []

litigation_facts = {
    "total_cases": len(cases),

    "cases_by_status": dict(
        Counter(
            case.get("status", "Unknown")
            for case in cases
        )
    ),

    "cases_by_role": dict(
        Counter(
            case.get("role", "Unknown")
            for case in cases
        )
    ),

    "cases": [
        {
            "caseNumber": case.get("caseNumber"),
            "caseType": case.get("caseType"),
            "role": case.get("role"),
            "status": case.get("status"),
            "filedOn": case.get("filedOn"),
            "claimAmountRM": case.get("claimAmount")
        }
        for case in cases
    ]
}


# Step 3: Combine company information
structured_input = {
    "registrationNumber": company["registrationNumber"],

    "profile": company.get("profile") or {},

    "relationships": company.get("relationships") or {},

    "financialFacts": financial_facts,

    "litigationFacts": litigation_facts
}


# Step 4: Prepare the LLM input
user_prompt = (
    "Write a concise, factual company summary using "
    "only the following structured information.\n\n"

    "Use the supplied financial facts rather than "
    "recalculating financial values.\n"

    "Preserve the meaning of positive and negative "
    "amounts, and describe losses naturally.\n"

    "Discuss the earliest-to-latest financial trends, "
    "rather than listing every year's figures.\n"

    "For litigation, preserve case types, roles, "
    "statuses and stated claim amounts accurately.\n"

    "Do not infer confirmed liabilities from claims.\n"

    "Do not infer a headquarters or place of "
    "incorporation from the company's state alone.\n"

    "Prioritise important facts and avoid repetition.\n"

    "Aim for 150 to 180 words.\n\n"

    "STRUCTURED COMPANY INFORMATION:\n"
    + json.dumps(
        structured_input,
        indent=2,
        ensure_ascii=False
    )
)



# Step 6: Generate the summary
response = client.chat.completions.create(
    model=MODEL,
    messages=[
        {
            "role": "system",
            "content": system_prompt
        },
        {
            "role": "user",
            "content": user_prompt
        }
    ],
    temperature=0.2,
    reasoning_effort="low",
    include_reasoning=False,
    max_completion_tokens=1200
)



# Step 7: Extract and validate the generated text

choice = response.choices[0]

# Check whether the model finished generating
if choice.finish_reason != "stop":
    raise RuntimeError(
        f"Model generation did not finish normally: "
        f"{choice.finish_reason}"
    )

summary = choice.message.content

# Check for empty output
if not summary or not summary.strip():
    raise ValueError("The model returned an empty summary")

summary = summary.strip()

# Display word count
word_count = len(summary.split())

print("Summary word count:", word_count)

if word_count > 180:
    print("Warning: Summary exceeds the target word count.")



# Step 8: Save output for the OneCredit viewer
output_file = Path("summaries") / (
    f"llm_trial_v8_{target_id.lower().replace('-', '_')}.jsonl"
)

output_file.parent.mkdir(parents=True, exist_ok=True)

with output_file.open("w", encoding="utf-8") as file:
    file.write(
        json.dumps({
            "registrationNumber": target_id,
            "summary": summary
        }, ensure_ascii=False) + "\n"
    )


# Step 9: Display results
print("Company:", company["profile"]["companyName"])
print("Model:", MODEL)
print("\n=== LLM Generated Summary ===\n")
print(summary)
print("\nSaved to:", output_file)

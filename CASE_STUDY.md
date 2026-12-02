# Company Record Summarisation — Data Scientist Take-Home Case Study

**Assessment:** OneCredit — Data Scientist  
**Approach:** Rule-based baseline versus an LLM summariser with deterministic financial and litigation preprocessing  
**LLM:** `openai/gpt-oss-20b` accessed through the Groq API  
**Data:** 50 synthetic company records, supplied in `data/companies.jsonl`


## What a good summary is for this team, and why


## 1. Problem and objective

The task was to build a system that converts structured company records into useful, readable summaries. Each record may contain company profile information, directors and shareholders, multiple years of financial statements and ratios, and litigation cases. A useful summary should communicate the most **material, verifiable information** without turning a stated legal claim into a confirmed liability or a financial indicator into an unsupported credit rating.

I used four quality criteria: **factual accuracy, information coverage, relevance, and readability**. Because these criteria can conflict, I implemented two methods: a deterministic baseline to establish a reproducible reference point, and an LLM-based method to improve selection and presentation of the source facts.

**Outcome:** Both approaches generated summaries for all 50 companies. On a 20-company held-out test set, the LLM received a mean reviewer score of **4.89/5**, compared with **3.74/5** for the rule-based baseline. These are **subjective reviewer scores**, not independently certified accuracy rates. 


## What I built


## 2. Data inspection and sampling

The supplied JSONL contains 50 company records, keyed by `registrationNumber`, with the following top-level structure:

| Section | Content |
|---|---|
| `profile` | Company name, status, company type, incorporation date, industry, state and business activity |
| `relationships` | Directors, their designations and appointments; shareholders and ownership percentages |
| `financials.years` | Annual statements, audit details, and profitability, liquidity, efficiency and capital-structure metrics |
| `litigation.cases` | Case number, company role, case type, court, filing date, status and stated claim amount |

I used a reproducible **30/20 development–test split** (60%/40%) with random seed `42` and unique registration numbers. The split was made at the **company level**, so no company appears in both sets. The original `data/companies.jsonl` file was not modified. This split was a deliberate evaluation choice; the assessment permits a justified sample rather than requiring every record.

The 30-company development set was used for field exploration, extraction logic, baseline construction and prompt refinement. Two development companies had no financial-year records, and the system had to summarise them without inventing figures. For a more detailed development review, I selected **10 companies in different situations** based on the contents in the sections mentioned above. The **20 remaining companies** were held out until the summarisation approach was finalized. Both methods ultimately produced outputs for all 50 records, even though a smaller submission sample was permitted.

The split was not stratified by industry or risk profile. Consequently, the 10-company development review is diagnostic rather than representative, and the held-out results should not be extrapolated to real-world credit data without more testing.

## 3. System design

```text
Original companies.jsonl
           |
           +--> Reproducible development / test company IDs
                          |
          +---------------+------------------+
          |                                  |
   Rule-based baseline                 LLM Version 8
          |                                  |
   Structured field extraction       Python financial facts
   + financial flags                 + exact litigation facts
          |                                  |
   Sentence templates                Groq API: gpt-oss-20b
          |                                  |
   baseline_{dev,test}.jsonl         llm_v8_{dev,test}.jsonl
          +------------------+---------------+
                             |
             Viewer and common evaluation rubric
```

### 3.1 Deterministic baseline

The baseline parses company records, extracts profile and ownership details, and reports the latest financial results with relevant changes from the earliest available financial year. Financial indicators are flagged using six descriptive conditions: declining revenue, a net loss, negative operating cash flow, negative free cash flow, quick ratio below 1, and debt service coverage ratio (DSCR) below 1. These are **screening indicators, not a credit score**. Missing financial data is explicitly acknowledged.

The baseline also reports recorded litigation counts and selects one example case, prioritising a pending defendant-side case and otherwise considering recency. The fixed selection rule makes the results explainable and repeatable, but can miss more consequential legal events, such as a winding-up petition marked *Judgment entered*.

For the held-out set, the baseline used the same sentence-generation and case-selection rules, with source fields extracted directly from `test.jsonl`; this avoided using the development CSVs as test input.

### 3.2 LLM summariser with Python preprocessing

The second method uses a Groq-hosted `openai/gpt-oss-20b` model via Python. Development calls used `temperature=0.2`, `reasoning_effort="low"`, and a 1,200-token completion limit. The intended summary length was approximately 150–180 words. The model was **not fine-tuned**.

Rather than ask the model to perform all financial comparisons itself, I moved critical operations into deterministic Python functions:

- **Financial preprocessing (`prepare_financial_facts.py`):** selects earliest/latest financial years; formats revenue changes, profit versus net loss, operating and free cash flow; supplies the latest DSCR and reported leverage ratio; and labels the DSCR trend using exact source values.
- **Litigation preprocessing (`llm_summarizer.py`):** counts cases by status and by plaintiff/defendant role, and passes case identifiers, types, statuses and stated claim amounts without changing their meanings.
- **LLM composition:** receives the structured profile, ownership, financial and litigation facts and writes a concise summary. It is told to avoid unsupported causal statements, credit ratings, invented figures and treating legal claims as court awards.

Outputs are saved as JSONL records with keys `registrationNumber` and `summary`, compatible with the provided viewer at `http://localhost:8000`. The Groq API key is read from a local `.env` file and should not be committed.

## 4. Experiments and iteration

I began with a full-record LLM prompt and iteratively tested several development companies with different edge cases. The observations below were **qualitative, company-level prompt experiments**, not a controlled quantitative comparison across all eight versions.

| Iteration | Observed issue or change | Lesson |
|---|---|---|
| V1 | A positive profit was described as negative, and a falling leverage ratio was described as rising | Fluent prose does not guarantee correct numerical interpretation |
| V2–V3 | More explicit financial instructions improved trend direction and inclusion of free cash flow/DSCR | Relevant facts need to be prioritised rather than merely listed |
| V4 | More litigation detail was produced, but a debt-recovery case was misclassified and effectively counted twice | Prompting alone did not reliably prevent case-classification errors |
| V5 | Litigation counts, roles and case details were prepared by Python | Deterministic classification provides a more trustworthy reference |
| V6–V7 | Explicit negative-value wording reduced sign ambiguity but produced repetitive prose and an incorrect comparison of negative DSCR values | Greater numerical explicitness can harm readability and still fail on comparisons |
| **V8** | Compact Python-generated financial facts plus structured litigation facts were supplied to the LLM | Improved readability and selected factual reporting; independent checking remains necessary |

Specific development tests included Everbright Mega Kopi (declining revenue and free cash flow), Pacific Seri Freight (missing financial statements and plaintiff-side litigation), Cahaya Golden Systems (winding-up status and complex case history), and Sejahtera Cahaya Technologies (multiple years of net losses and negative cash flow). Once V8 was selected, its prompt and core preprocessing were **frozen before the 20-company holdout run**.


## How I know whetehr it's good


## 5. Evaluation protocol

Both approaches were reviewed against the supplied company records using four **equally weighted, manually scored** criteria on a 1–5 scale:

| Criterion | What the reviewer checked |
|---|---|
| Factual accuracy | Support for reported facts, amounts, signs, ownership and legal status; absence of misleading assertions |
| Coverage | Inclusion of material business, financial, ownership and litigation information available in the record |
| Relevance | Prioritisation of facts material to a company/credit-risk reader rather than arbitrary details |
| Readability | Clarity, concision, organisation and natural wording |

A score of 1 denotes very poor performance and 5 denotes excellent performance. Criterion means were calculated across reviewed companies; the **overall score is the equally weighted average** of the four criterion means. No automated ground-truth gold summaries were available. The 10 development cases were used for diagnostic evaluation after prompt experimentation, while all 20 held-out companies were evaluated once using the frozen approaches.

Separately, an output validator checked registration-number alignment, duplicates, missing and empty summaries, and development/test overlap. **Passing these checks establishes output completeness, not semantic accuracy.** The numerical results below reflect the final manual rating CSVs.

## 6. Results

### 6.1 Development evaluation (10 selected companies)

| Criterion | Rule-based baseline | LLM V8 |
|---|---:|---:|
| Factual accuracy | 5.00 | 4.90 |
| Information coverage | 3.80 | 5.00 |
| Relevance | 3.70 | 4.70 |
| Readability | 4.00 | 5.00 |
| **Overall mean** | **4.13** | **4.90** |

### 6.2 Held-out test evaluation (20 companies)

| Criterion | Rule-based baseline | LLM V8 | Difference |
|---|---:|---:|---:|
| Factual accuracy | 4.40 | 4.90 | +0.50 |
| Information coverage | 3.75 | 4.85 | +1.10 |
| Relevance | 3.75 | 4.85 | +1.10 |
| Readability | 3.05 | 4.95 | +1.90 |
| **Overall mean** | **3.74** | **4.89** | **+1.15** |

Unrounded held-out means are **3.7375** for the baseline and **4.8875** for the LLM, a difference of **1.15 points on a five-point rating scale**. Both methods generated **20/20 nonempty** holdout summaries with matching company IDs and no duplicates. These are descriptive results from one manually rated synthetic sample, **not** an accuracy percentage, statistical significance test, or evidence of production readiness.

The LLM's held-out ratings were similar to its development ratings (4.90 versus 4.89 overall), while the baseline scored lower on the held-out set (4.13 versus 3.74). Because the datasets and review samples differ in composition, this comparison is suggestive rather than a formal estimate of generalisation error.

## 7. Failure analysis and lessons

Another round of review found that high ratings **did not imply perfect factual reliability**. Representative issues include:

| Company / case | Source-checked finding | Why it matters |
|---|---|---|
| **Murni Bestari Tech** (`SYN-001829`) | The LLM reversed the Managing Director and Executive Director designations for Directors 1 and 2 | Incorrect ownership/management attribution is a factual error |
| **Sinar Sinar Pelancongan** (`SYN-001212`) | Both approaches omitted `CASE-2021-3977`, a winding-up petition marked *Judgment entered* with a **stated claim** of RM9,468,400 | A highly material legal event can be missed even when case counts are correct; the claim is **not** a confirmed court award |
| **Maju Jaya Management** (`SYN-001294`) | The LLM omitted FY2024 revenue of RM10,153,873 and used inconsistent wording about whether litigation information was available | Correct financial data may be omitted; absence of recorded cases is different from absence of information |
| **Global Pacific Perunding** (`SYN-000302`) | The LLM inferred that the company had not provided audited statements, when the dataset simply lacked financial records | Missing dataset fields do not prove an external filing or reporting failure |
| **Everbright Murni Plastik** (`SYN-001472`) | Positive FY2024 free cash flow of RM996,074 was used to imply healthy liquidity, despite a quick ratio of **0.7690** and current assets below current liabilities | A favourable individual metric does not establish overall financial health |

Further issues included describing the dataset's `state` field as the **legal place of incorporation**, labelling leverage as debt-to-equity without a documented definition, and presenting ratio-based implications without clear benchmarks. These cases show that deterministic preprocessing reduces one class of errors but does not eliminate **unsupported interpretation, case-selection bias or omissions**.

The baseline has complementary weaknesses. Its fixed templates are concise and traceable, but can be mechanical and fail to prioritise litigation beyond a simple pending/recency heuristic. In particular, **omission is usually a coverage/relevance issue rather than a factual error**, provided the facts actually included are correct. 

No model was retuned after viewing the held-out test cases. I preserve these issues as observed limitations rather than claiming that they were fixed on the same test set.


## What I'd do next, and how I'd keep improving it


## 8. Limitations and potential improvements

1. **Small, synthetic dataset:** 50 records and 20 held-out cases do not establish performance on real filings, noisy OCR, multilingual legal documents or real credit decisions.
2. **Subjective rubric:** A single manual reviewer and a 1–5 rating scale can create ceiling effects, especially when many LLM summaries receive a score of 5. A second blinded reviewer and claim-level agreement checks would strengthen the evidence.
3. **No claim-level verification:** Output structure and selected numbers were checked, but there is no exhaustive automated entailment test for each sentence. A production pipeline should map generated claims to record fields and fail closed on unsupported numbers or case statuses.
4. **Source semantics:** Definitions for certain financial ratios are not documented in the record; litigation claim amounts are not court awards; and company `state` does not confirm incorporation jurisdiction. These should be enforced by schema-aware constraints, not prompt wording alone.
5. **Selection and cost:** Materiality ranking of legal cases remains imperfect; free-tier API quotas and latency were not systematically benchmarked. Future work should log request/token counts, cost, error rates and retries without storing secrets.
6. **Robustness:** Add automated tests for missing years, negative-to-positive profit transitions, one-year histories, non-English business descriptions, case-status conflicts and extreme financial values.

A practical next version would combine **deterministic fact selection, an LLM writing pass, and a second source-grounded validation pass**. It should return both a concise summary and structured evidence linking each important statement to its source field.

## 9. Reproduction and deliverables

Run from the project root. The repository requires Python/`uv` for data scripts and Docker for the supplied viewer. The Groq SDK and `python-dotenv` are included as project dependencies. Keep `GROQ_API_KEY` in an untracked `.env` file; **do not submit the key**.

```powershell
# Prepare dependencies and start the supplied viewer
uv sync
docker compose up -d

# Create the reproducible split and development outputs
uv run python split_data.py
uv run python extract_financials.py
uv run python analyze_financials.py
uv run python extract_nonfinancials.py
uv run python baseline_summarizer.py
uv run python generate_development_summaries.py

# Generate and validate held-out outputs with frozen rules/prompt
uv run python generate_test_baseline.py
uv run python generate_test_llm.py
uv run python validate_test_summaries.py

# Prepare a blank manual review template, if needed
uv run python prepare_holdout_evaluation.py
```

**Note:** The development and held-out generation scripts may reuse existing files and require the local Groq API key. Commands are included for reproducibility, not as a request to regenerate and overwrite final scored outputs. The viewer can be accessed at `http://localhost:8000` on the machine running Docker.

Key outputs:

| File | Purpose |
|---|---|
| `summaries/baseline_dev.jsonl`, `summaries/baseline_test.jsonl` | Rule-based outputs |
| `summaries/llm_v8_dev.jsonl`, `summaries/llm_v8_test.jsonl` | LLM Version 8 outputs |
| `outputs/development_financials.csv`, `outputs/financial_indicators.csv`, `outputs/development_nonfinancials.csv` | Reproducible extraction and diagnostic data |
| `outputs/llm_evaluation.csv`, `outputs/holdout_evaluation.csv` | Manual rating evidence; the revised development baseline rating file is retained separately |
| `prepare_financial_facts.py`, `llm_summarizer.py`, generation and validation scripts | Implementation |

## 10. Conclusion

The main result is not that an LLM can produce a longer summary. It is that **structured preprocessing plus LLM composition produced summaries that the reviewer judged more complete, relevant and readable** than a fixed sentence-template baseline on this synthetic test. The held-out mean improved by **1.15 points** on the five-point rubric, with the largest gain in readability.

The source audit also demonstrates the critical limitation: **an LLM can preserve most figures and still make misleading claims or miss material litigation**. For a credit-facing application, factual attribution and calibrated uncertainty should be explicit design requirements. I would retain the deterministic extraction layer, add evidence-linked validation, and require human review before relying on summaries for consequential decisions.

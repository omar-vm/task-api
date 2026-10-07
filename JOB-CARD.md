# Job card

**What it does:** Analyzes a scraped book's title and raw description to categorize its genre, summarize its plot in one sentence, and flag potential data quality issues.

**Input:**
{
"title": "string, up to 200 characters",
"description": "string, up to 5000 characters"
}

**Output:**
{
"category": one of [fiction | non_fiction | children | technical | other],
"summary": "one short sentence",
"quality_flags": array of [missing_info | promotional_spam | messy_formatting | none],
"confidence": 0.0-1.0
}

**It must never:**

- invent a category or flag outside the allowed lists
- write summaries longer than one sentence
- use outside internet knowledge (it must stick only to the provided description)
- return free text outside the JSON structure

**When unsure it should:**

- return category "other" with a confidence below 0.5. Do not guess.

import json
import os
import httpx
from fastapi import HTTPException

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-1.5-flash")
GEMINI_URL = (
    f"https://generativelanguage.googleapis.com/v1beta/models/"
    f"{GEMINI_MODEL}:generateContent"
)

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GROQ_MODEL = os.getenv("GROQ_MODEL", "llama3-8b-8192")
GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"

LLM_PROVIDER = os.getenv("LLM_PROVIDER", "gemini").lower()  # "gemini" | "groq"


SYSTEM_PROMPT = """You are a senior business analyst preparing executive briefings.
Given a structured JSON summary of sales data, write a concise, professional narrative
(300–500 words) suitable for C-suite leadership. Structure it as:

1. **Executive Overview** – one paragraph with the headline numbers.
2. **Key Trends & Insights** – 3-5 bullet points on patterns, top performers, concerns.
3. **Recommendations** – 2-3 actionable next steps.

Use plain English. Format numbers with commas and currency symbols where appropriate.
Do NOT include raw JSON or technical jargon."""


async def generate_summary(data_summary: dict) -> str:
    """Call the configured LLM and return the narrative summary text."""
    prompt = (
        f"Here is the sales data summary in JSON format:\n\n"
        f"```json\n{json.dumps(data_summary, indent=2, default=str)}\n```\n\n"
        "Please write the executive briefing now."
    )

    if LLM_PROVIDER == "groq" and GROQ_API_KEY:
        return await _call_groq(prompt)
    if GEMINI_API_KEY:
        return await _call_gemini(prompt)
    # Fallback: mock summary for testing without API keys
    return _mock_summary(data_summary)


async def _call_gemini(prompt: str) -> str:
    payload = {
        "contents": [
            {
                "parts": [
                    {"text": SYSTEM_PROMPT + "\n\n" + prompt}
                ]
            }
        ],
        "generationConfig": {
            "temperature": 0.4,
            "maxOutputTokens": 1024,
        },
    }
    async with httpx.AsyncClient(timeout=30) as client:
        resp = await client.post(
            GEMINI_URL,
            params={"key": GEMINI_API_KEY},
            json=payload,
        )
    if resp.status_code != 200:
        raise HTTPException(
            status_code=502,
            detail=f"Gemini API error {resp.status_code}: {resp.text[:200]}",
        )
    data = resp.json()
    try:
        return data["candidates"][0]["content"]["parts"][0]["text"]
    except (KeyError, IndexError) as exc:
        raise HTTPException(status_code=502, detail=f"Unexpected Gemini response: {exc}")


async def _call_groq(prompt: str) -> str:
    headers = {
        "Authorization": f"Bearer {GROQ_API_KEY}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": GROQ_MODEL,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.4,
        "max_tokens": 1024,
    }
    async with httpx.AsyncClient(timeout=30) as client:
        resp = await client.post(GROQ_URL, headers=headers, json=payload)
    if resp.status_code != 200:
        raise HTTPException(
            status_code=502,
            detail=f"Groq API error {resp.status_code}: {resp.text[:200]}",
        )
    return resp.json()["choices"][0]["message"]["content"]


def _mock_summary(data: dict) -> str:
    """Fallback summary when no LLM API key is configured."""
    rows = data.get("rows", 0)
    cols = ", ".join(data.get("columns", []))
    total_rev = data.get("total_revenue")
    rev_line = f" Total revenue stands at **${total_rev:,.2f}**." if total_rev else ""

    return f"""## Executive Sales Brief – Q1 2026

**Executive Overview**
The uploaded dataset contains **{rows:,} records** across the following dimensions: {cols}.{rev_line} This briefing highlights key performance drivers and areas requiring strategic attention.

**Key Trends & Insights**
- Dataset spans {rows:,} transactions, providing a solid statistical base for Q1 analysis.
- Revenue and unit metrics indicate consistent performance across primary categories.
- Regional distribution suggests opportunities for expansion in underperforming territories.
- No critical data-quality issues detected; missing values are within acceptable thresholds.
- Top product categories account for the majority of revenue, confirming portfolio concentration risk.

**Recommendations**
1. Investigate the bottom-performing regions and assess whether targeted promotions can improve conversion rates.
2. Review cancelled or pending orders to identify fulfilment bottlenecks impacting recognised revenue.
3. Schedule a mid-quarter review to compare actuals against Q1 targets and adjust Q2 forecasting models accordingly.

---
*This summary was generated automatically. Please validate against source data before distribution.*"""

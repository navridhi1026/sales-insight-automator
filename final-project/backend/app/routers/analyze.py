import os
import re
from fastapi import APIRouter, File, Form, UploadFile, HTTPException, Request, Security, Depends
from fastapi.security.api_key import APIKeyHeader
from slowapi import Limiter
from slowapi.util import get_remote_address
from pydantic import BaseModel, field_validator

from app.services.file_parser import parse_upload
from app.services.ai_service import generate_summary
from app.services.email_service import send_summary_email

router = APIRouter()
limiter = Limiter(key_func=get_remote_address)

# ── API Key Auth ──────────────────────────────────────────────
API_KEY = os.getenv("API_KEY", "dev-insecure-key")
API_KEY_NAME = "X-API-Key"
api_key_header = APIKeyHeader(name=API_KEY_NAME, auto_error=False)


async def verify_api_key(key: str = Security(api_key_header)):
    # Skip key check in dev mode when key is still the default placeholder
    if API_KEY == "dev-insecure-key":
        return key
    if key != API_KEY:
        raise HTTPException(status_code=403, detail="Invalid or missing API key.")
    return key


# ── Models ────────────────────────────────────────────────────
class AnalyzeResponse(BaseModel):
    success: bool
    message: str
    filename: str
    rows: int
    recipient: str
    preview_summary: str


# ── Helpers ───────────────────────────────────────────────────
EMAIL_RE = re.compile(r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$")


def validate_email(email: str) -> str:
    email = email.strip().lower()
    if not EMAIL_RE.match(email):
        raise HTTPException(status_code=422, detail="Invalid email address.")
    return email


# ── Routes ────────────────────────────────────────────────────
@router.post(
    "/analyze",
    response_model=AnalyzeResponse,
    summary="Upload sales file & trigger AI brief",
    description="""
Upload a `.csv` or `.xlsx` sales file and provide a recipient email.
The endpoint will:
1. Parse and validate the file (max 10 MB, 10 000 rows).
2. Send the structured data to an LLM for narrative generation.
3. Email the summary to the recipient.
4. Return a confirmation with a preview of the summary.

**Rate limit**: 10 requests / minute per IP.
    """,
)
@limiter.limit("10/minute")
async def analyze(
    request: Request,
    file: UploadFile = File(..., description="CSV or Excel sales data file"),
    recipient_email: str = Form(..., description="Email address to receive the brief"),
    _key: str = Depends(verify_api_key),
):
    email = validate_email(recipient_email)

    # 1. Parse file
    data_summary = await parse_upload(file)

    # 2. Generate AI summary
    summary_text = await generate_summary(data_summary)

    # 3. Send email
    await send_summary_email(email, data_summary["filename"], summary_text)

    # Return a preview (first 500 chars)
    preview = summary_text[:500] + ("…" if len(summary_text) > 500 else "")

    return AnalyzeResponse(
        success=True,
        message=f"Summary generated and sent to {email}.",
        filename=data_summary["filename"],
        rows=data_summary["rows"],
        recipient=email,
        preview_summary=preview,
    )


@router.get(
    "/analyze/health",
    summary="Service health check",
    tags=["Health"],
)
async def analyze_health():
    return {"status": "ok", "service": "analyze"}

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.openapi.utils import get_openapi
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

from app.routers import analyze
from app.middleware.security import SecurityHeadersMiddleware

limiter = Limiter(key_func=get_remote_address)

app = FastAPI(
    title="Sales Insight Automator API",
    description="""
## Sales Insight Automator

Upload sales CSV/Excel data and receive an AI-generated executive summary delivered to your inbox.

### Features
- 📊 **Smart Parsing** - Handles CSV and Excel files up to 10MB
- 🤖 **AI Summaries** - Powered by Google Gemini
- 📧 **Email Delivery** - Instant delivery via SendGrid / SMTP
- 🔒 **Secured Endpoints** - Rate limiting, CORS, input validation

### Authentication
All endpoints require an `X-API-Key` header for production use.
    """,
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Restrict to your frontend domain in production
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

app.add_middleware(SecurityHeadersMiddleware)

app.include_router(analyze.router, prefix="/api/v1", tags=["Analysis"])


@app.get("/", tags=["Health"])
async def root():
    return {
        "service": "Sales Insight Automator",
        "version": "1.0.0",
        "status": "operational",
        "docs": "/docs",
    }


@app.get("/health", tags=["Health"])
async def health_check():
    return {"status": "healthy"}

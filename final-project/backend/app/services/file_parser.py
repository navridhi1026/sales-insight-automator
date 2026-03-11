import io
import pandas as pd
from fastapi import UploadFile, HTTPException


ALLOWED_EXTENSIONS = {".csv", ".xlsx", ".xls"}
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB
MAX_ROWS = 10_000


async def parse_upload(file: UploadFile) -> dict:
    """Read an uploaded CSV or Excel file and return a structured summary dict."""
    filename = file.filename or ""
    ext = _get_extension(filename)

    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=415,
            detail=f"Unsupported file type '{ext}'. Allowed: {', '.join(ALLOWED_EXTENSIONS)}",
        )

    content = await file.read()
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(status_code=413, detail="File exceeds the 10 MB limit.")

    try:
        df = _load_dataframe(content, ext)
    except Exception as exc:
        raise HTTPException(status_code=422, detail=f"Could not parse file: {exc}")

    if len(df) > MAX_ROWS:
        raise HTTPException(
            status_code=422, detail=f"File has {len(df):,} rows; max allowed is {MAX_ROWS:,}."
        )

    return _summarise(df, filename)


def _get_extension(filename: str) -> str:
    import os
    _, ext = os.path.splitext(filename.lower())
    return ext


def _load_dataframe(content: bytes, ext: str) -> pd.DataFrame:
    if ext == ".csv":
        return pd.read_csv(io.BytesIO(content))
    return pd.read_excel(io.BytesIO(content))


def _summarise(df: pd.DataFrame, filename: str) -> dict:
    """Build a rich summary object that the AI service can use."""
    summary: dict = {
        "filename": filename,
        "rows": len(df),
        "columns": list(df.columns),
        "dtypes": {col: str(dtype) for col, dtype in df.dtypes.items()},
        "preview": df.head(10).to_dict(orient="records"),
        "numeric_stats": {},
        "categorical_insights": {},
        "missing_values": df.isnull().sum().to_dict(),
    }

    # Numeric columns
    numeric_cols = df.select_dtypes(include="number").columns.tolist()
    if numeric_cols:
        stats = df[numeric_cols].describe().to_dict()
        summary["numeric_stats"] = stats

    # Categorical columns – top value counts
    cat_cols = df.select_dtypes(include=["object", "category"]).columns.tolist()
    for col in cat_cols[:5]:  # limit to first 5
        vc = df[col].value_counts().head(10).to_dict()
        summary["categorical_insights"][col] = vc

    # Revenue / sales heuristics
    revenue_cols = [c for c in df.columns if any(kw in c.lower() for kw in ("revenue", "sales", "amount", "total"))]
    unit_cols = [c for c in df.columns if any(kw in c.lower() for kw in ("unit", "qty", "quantity", "count"))]

    if revenue_cols:
        col = revenue_cols[0]
        summary["total_revenue"] = float(df[col].sum())
        summary["avg_revenue"] = float(df[col].mean())
        summary["revenue_column"] = col

    if unit_cols:
        col = unit_cols[0]
        summary["total_units"] = float(df[col].sum())
        summary["units_column"] = col

    return summary

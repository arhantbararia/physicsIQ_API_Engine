import logging
import json
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException
from sqlalchemy.exc import SQLAlchemyError

from src.api.rules import router as rules_router
from src.api.validate import router as validate_router
from src.config import settings

# Configure structured logging
logging.basicConfig(level=logging.INFO, format="%(message)s")
logger = logging.getLogger(__name__)

app = FastAPI(title="PhysicsIQ API Engine")

app.include_router(rules_router)
app.include_router(validate_router)

@app.on_event("startup")
async def startup_event():
    # Mask database password
    db_url = settings.DATABASE_URL
    if "@" in db_url:
        parts = db_url.split("@")
        cred_parts = parts[0].split(":")
        if len(cred_parts) > 2:
            cred_parts[2] = "*****"
        masked_url = ":".join(cred_parts) + "@" + parts[1]
    else:
        masked_url = "*****"
        
    logger.info(json.dumps({
        "event": "Service startup",
        "database_url": masked_url
    }))

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    # FR-5.3 for invalid asset type - extract custom message if possible
    errors = exc.errors()
    if errors and errors[0].get("loc", [])[-1] == "asset_type":
        asset_type_val = "INVALID"
        try:
            if hasattr(exc, "body") and isinstance(exc.body, dict):
                asset_type_val = exc.body.get("asset_type", "INVALID")
        except:
            pass
        return JSONResponse(
            status_code=422,
            content={"detail": f"Asset type {asset_type_val} is not supported"}
        )
    return JSONResponse(
        status_code=422,
        content={"detail": exc.errors()}
    )

@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail}
    )

@app.exception_handler(SQLAlchemyError)
async def sqlalchemy_exception_handler(request: Request, exc: SQLAlchemyError):
    logger.error(json.dumps({
        "event": "Database error",
        "error": str(exc)
    }))
    return JSONResponse(
        status_code=503,
        content={"detail": "Validation service temporarily unavailable"}
    )

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(json.dumps({
        "event": "Internal error",
        "error": str(exc)
    }))
    return JSONResponse(
        status_code=500,
        content={"detail": "An internal validation error occurred"}
    )

@app.get("/health")
def health_check():
    return {"status": "ok"}

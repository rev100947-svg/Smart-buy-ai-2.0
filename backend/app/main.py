from contextlib import asynccontextmanager
import logging
import time
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.v1 import admin, auth, intelligence, localization, multimedia_support, products, scan_voice, user_actions
from app.core.config import get_settings
from app.core.database import Base, SessionLocal, engine
from app.middleware.auth import api_rate_limiter
from app.utils.seed import seed_database

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s [%(name)s] %(message)s")
logger = logging.getLogger("smartbuy")
settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_database(db)
        logger.info("SmartBuy AI V2 database ready (mode=%s).", settings.DATA_MODE)
    finally:
        db.close()
    yield


app = FastAPI(
    title="SmartBuy AI API",
    description="Multilingual, Camera- and Voice-enabled AI Shopping Intelligence Platform for India (INR).",
    version="2.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def request_middleware(request: Request, call_next):
    client_ip = request.client.host if request.client else "unknown"
    try:
        api_rate_limiter.check(client_ip)
    except HTTPException as exc:
        return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})
    start = time.perf_counter()
    try:
        response = await call_next(request)
        elapsed_ms = (time.perf_counter() - start) * 1000
        response.headers["X-Process-Time-Ms"] = f"{elapsed_ms:.1f}"
        return response
    except Exception:
        logger.exception("Unhandled error processing %s %s", request.method, request.url.path)
        return JSONResponse(status_code=500, content={"detail": "Internal server error"})


@app.get("/health")
def health():
    return {"status": "ok", "app": settings.APP_NAME, "version": "2.0.0", "data_mode": settings.DATA_MODE}


API_PREFIX = "/api/v1"
app.include_router(auth.router, prefix=API_PREFIX)
app.include_router(products.router, prefix=API_PREFIX)
app.include_router(intelligence.router, prefix=API_PREFIX)
app.include_router(user_actions.router, prefix=API_PREFIX)
app.include_router(localization.router, prefix=API_PREFIX)
app.include_router(multimedia_support.router, prefix=API_PREFIX)
app.include_router(scan_voice.router, prefix=API_PREFIX)
app.include_router(admin.router, prefix=API_PREFIX)

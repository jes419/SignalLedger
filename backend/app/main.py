import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.app.api.routes import router as market_data_router


frontend_origins = [
    origin.strip().rstrip("/")
    for origin in os.getenv(
        "FRONTEND_ORIGINS",
        "http://localhost:5173,https://signalledger-rouge.vercel.app",
    ).split(",")
    if origin.strip()
]

app = FastAPI(
    title="SignalLedger API",
    description="Market data integrity and verification platform.",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=frontend_origins,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(market_data_router)


@app.get("/", tags=["system"])
async def root():
    return {
        "name": "SignalLedger",
        "version": "0.1.0",
        "message": "SignalLedger API is running.",
    }


@app.get("/health", tags=["system"])
async def health_check():
    return {
        "status": "ok",
        "service": "signalledger-api",
    }

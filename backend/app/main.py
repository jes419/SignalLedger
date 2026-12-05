
from fastapi import FastAPI

from backend.app.api.routes import router as market_data_router


app = FastAPI(
    title="SignalLedger API",
    description="Market data integrity and verification platform.",
    version="0.1.0",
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

# api/server.py
from typing import Literal
from fastapi import FastAPI, Query
import main as scheduler_module

app = FastAPI(title="IPO Tracker API")


@app.get("/health")
def health():
    return {
        "status": "ok",
        "scheduler_running": True,
        "active_ipos": list(scheduler_module._ACTIVE_IPOS.keys()),
    }


@app.post("/trigger/{stage}")
def trigger(
    stage: Literal["OPEN", "CLOSE", "ALLOTMENT", "LISTING"],
    ipo_id: str = Query(..., description="IPO ID to trigger for"),
):
    if stage == "OPEN":
        scheduler_module.run_daily_scan()
    elif stage == "CLOSE":
        scheduler_module.run_close_reminder()
    elif stage == "ALLOTMENT":
        scheduler_module.run_allotment_check()
    elif stage == "LISTING":
        ticker = ipo_id.replace("_", "") + ".NS"
        scheduler_module.run_listing_day(ipo_id, ticker)
    return {"message": f"{stage} triggered for {ipo_id}"}

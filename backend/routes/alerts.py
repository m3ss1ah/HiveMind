"""
/api/alerts — CRUD for the persistent alert history stored in PostgreSQL.
"""
from fastapi import APIRouter, HTTPException, Query
from loguru import logger
from sqlalchemy import desc

from backend.storage.postgres import db_manager, Alert

router = APIRouter(prefix="/api/alerts", tags=["alerts"])


@router.get("/")
async def list_alerts(
    ticker: str | None = Query(None, description="Filter by ticker"),
    limit: int = Query(20, ge=1, le=100, description="Max results"),
):
    """
    Return the most recent alerts, optionally filtered by ticker.
    """
    session = db_manager.SessionLocal()
    try:
        query = session.query(Alert).order_by(desc(Alert.timestamp))
        if ticker:
            query = query.filter(Alert.ticker == ticker.upper())
        rows = query.limit(limit).all()

        alerts = []
        for r in rows:
            alerts.append({
                "id": r.id,
                "ticker": r.ticker,
                "timestamp": str(r.timestamp) if r.timestamp else None,
                "trigger_type": r.trigger_type,
                "priority": r.priority,
                "z_score": r.z_score,
                "primary_driver": r.primary_driver,
                "news_summary": r.news_summary,
                "bull_thesis": r.bull_thesis,
                "bear_thesis": r.bear_thesis,
                "verdict": r.verdict,
            })
        return {"alerts": alerts, "count": len(alerts)}
    finally:
        session.close()


@router.get("/{alert_id}")
async def get_alert(alert_id: int):
    """Fetch a single alert by ID with full agent outputs."""
    session = db_manager.SessionLocal()
    try:
        alert = session.query(Alert).filter(Alert.id == alert_id).first()
        if not alert:
            raise HTTPException(status_code=404, detail=f"Alert {alert_id} not found.")

        return {
            "id": alert.id,
            "ticker": alert.ticker,
            "timestamp": str(alert.timestamp) if alert.timestamp else None,
            "trigger_type": alert.trigger_type,
            "priority": alert.priority,
            "z_score": alert.z_score,
            "primary_driver": alert.primary_driver,
            "news_summary": alert.news_summary,
            "bull_thesis": alert.bull_thesis,
            "bear_thesis": alert.bear_thesis,
            "verdict": alert.verdict,
            "risk_flags": alert.risk_flags,
            "sources": alert.sources,
        }
    finally:
        session.close()


@router.delete("/{alert_id}")
async def delete_alert(alert_id: int):
    """Delete a single alert by ID."""
    session = db_manager.SessionLocal()
    try:
        alert = session.query(Alert).filter(Alert.id == alert_id).first()
        if not alert:
            raise HTTPException(status_code=404, detail=f"Alert {alert_id} not found.")
        session.delete(alert)
        session.commit()
        return {"deleted": alert_id}
    finally:
        session.close()

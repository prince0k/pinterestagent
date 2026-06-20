from app.core.celery_app import celery_app
from app.database import SessionLocal
from app.models import Opportunity, Pin
from app.services.publisher import PinterestPublisher
from app.services.scheduler_and_analytics import AnalyticsEngine
from app.services.email_service import send_system_failure_email
import asyncio
import traceback

def get_async_loop():
    try:
        return asyncio.get_event_loop()
    except RuntimeError:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        return loop

@celery_app.task
def run_niche_curation_task():
    db = SessionLocal()
    loop = get_async_loop()
    try:
        from app.services.niche_curator import run_niche_curation_loop
        loop.run_until_complete(run_niche_curation_loop(db))
    except Exception as e:
        error_msg = f"Exception in Niche Curation Background Loop:\n\n{traceback.format_exc()}"
        print(error_msg)
        send_system_failure_email("Niche Curation Background Loop", error_msg)
    finally:
        db.close()

@celery_app.task
def publish_scheduled_pins():
    db = SessionLocal()
    publisher = PinterestPublisher()
    loop = get_async_loop()
    try:
        from datetime import datetime
        now = datetime.utcnow()
        scheduled_pins = db.query(Pin).filter(Pin.status == "SCHEDULED", Pin.scheduled_at <= now).all()
        for pin in scheduled_pins:
            try:
                loop.run_until_complete(publisher.publish_pin(db, pin))
            except Exception as inner_e:
                error_msg = f"Failed to publish Pin ID={pin.id}:\n\n{traceback.format_exc()}"
                print(error_msg)
                send_system_failure_email("Pinterest Publisher (Publish Pin)", error_msg)
    except Exception as e:
        error_msg = f"Exception in Pinterest Publisher Loop:\n\n{traceback.format_exc()}"
        print(error_msg)
        send_system_failure_email("Pinterest Publisher Loop", error_msg)
    finally:
        db.close()

@celery_app.task
def run_analytics_snapshot():
    db = SessionLocal()
    try:
        engine = AnalyticsEngine(db)
        engine.run_daily_snapshot()
    except Exception as e:
        error_msg = f"Exception in Analytics Engine Snapshot:\n\n{traceback.format_exc()}"
        print(error_msg)
        send_system_failure_email("Analytics Engine Snapshot", error_msg)
    finally:
        db.close()

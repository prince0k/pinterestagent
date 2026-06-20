import os
from celery import Celery
from celery.schedules import crontab

redis_url = os.getenv("REDIS_URL", "redis://localhost:6379/0")

celery_app = Celery(
    "pinterest_platform",
    broker=redis_url,
    backend=redis_url,
    include=["app.core.tasks"]
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
)

# Setup Celery Beat Periodic Tasks
celery_app.conf.beat_schedule = {
    # Run the niche curation loop every day at 8:00 AM UTC
    "daily-niche-curation": {
        "task": "app.core.tasks.run_niche_curation_task",
        "schedule": crontab(hour=8, minute=0),
    },
    # Check for pins that need to be published every 15 minutes
    "publish-scheduled-pins": {
        "task": "app.core.tasks.publish_scheduled_pins",
        "schedule": crontab(minute="*/15"),
    },
    # Run analytics snapshot every day at 11:30 PM UTC
    "daily-analytics-snapshot": {
        "task": "app.core.tasks.run_analytics_snapshot",
        "schedule": crontab(hour=23, minute=30),
    },
}

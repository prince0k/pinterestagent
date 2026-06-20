from sqlalchemy.orm import Session
from sqlalchemy import func
from app.models import Pin
from datetime import datetime, timedelta
import random

class SmartScheduler:
    """
    Determines the best time to publish a pin based on historical performance.
    Schedules pins at US peak times (8:00 AM & 8:00 PM EST) at least 12 hours apart.
    """
    def __init__(self, db: Session):
        self.db = db

    def get_next_peak_slot(self, min_time: datetime) -> datetime:
        """
        Finds the next 8:00 AM or 8:00 PM EST slot after min_time.
        EST is UTC - 5 hours.
        """
        # Convert min_time (UTC) to EST
        est_time = min_time - timedelta(hours=5)
        
        # Candidate slots in EST
        # Candidate 1: Today at 8:00 AM EST (8:00)
        slot1 = est_time.replace(hour=8, minute=0, second=0, microsecond=0)
        if slot1 < est_time:
            slot1 += timedelta(days=1)
            
        # Candidate 2: Today at 8:00 PM EST (20:00)
        slot2 = est_time.replace(hour=20, minute=0, second=0, microsecond=0)
        if slot2 < est_time:
            slot2 += timedelta(days=1)
            
        # Select the earliest valid EST slot
        next_est = min(slot1, slot2)
        
        # Convert back to UTC (UTC = EST + 5 hours)
        return next_est + timedelta(hours=5)

    def calculate_optimal_time(self) -> datetime:
        """
        Schedules the pin at the next US peak publishing slot (8:00 AM / 8:00 PM EST)
        that is at least 12 hours after the most recently scheduled pin.
        """
        # Get the latest scheduled pin
        latest_pin = (
            self.db.query(Pin)
            .filter(Pin.status == "SCHEDULED")
            .order_by(Pin.scheduled_at.desc())
            .first()
        )
        
        now_utc = datetime.utcnow()
        if latest_pin and latest_pin.scheduled_at:
            min_time = latest_pin.scheduled_at + timedelta(hours=12)
        else:
            min_time = now_utc + timedelta(hours=1)  # At least 1 hour from now
            
        return self.get_next_peak_slot(min_time)

    def schedule_pin(self, pin: Pin):
        """
        Assigns the optimal time to a pin and marks it as scheduled.
        """
        pin.scheduled_at = self.calculate_optimal_time()
        pin.status = "SCHEDULED"
        self.db.commit()
        return pin.scheduled_at

class AnalyticsEngine:
    """
    Pulls performance data from Pinterest and updates the database to drive the Learning Engine.
    """
    def __init__(self, db: Session):
        self.db = db

    def run_daily_snapshot(self):
        """
        Connects to Pinterest Analytics API to fetch Impressions, Saves, and Clicks for the account
        and individual published pins.
        """
        # Placeholder for Pinterest Analytics API integration
        # Updates the models.performance_history and models.analytics tables
        print("Running daily analytics snapshot...")
        
        # Example logic: Find all published pins and update their stats
        published_pins = self.db.query(Pin).filter(Pin.status == "PUBLISHED").all()
        for pin in published_pins:
            # fetch pin metrics...
            pass
            
        self.db.commit()
        return True

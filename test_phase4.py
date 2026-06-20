"""
Phase 4 Test: Smart Scheduling & Pin Generation
-----------------------------------------------
This script:
1. Picks all PENDING opportunities (generated during Phase 3).
2. Generates 3 Pin variants for each opportunity (via Content Generator).
3. Schedules each generated Pin (via SmartScheduler).
4. Verifies that scheduled times are exactly 8:00 AM or 8:00 PM EST (13:00 or 01:00 UTC).
5. Verifies that consecutive pins are scheduled at least 12 hours apart.
"""
import os
import asyncio
from datetime import datetime, timedelta

from app.database import SessionLocal
from app.models import Opportunity, Pin
from app.services.content_generator import process_opportunity_and_create_pins
from app.services.scheduler_and_analytics import SmartScheduler

def run_phase4_test():
    db = SessionLocal()
    try:
        # Step 1: Fetch PENDING opportunities
        opps = db.query(Opportunity).filter_by(status="PENDING").all()
        print(f"\n{'='*60}")
        print("PHASE 4 TEST: Smart Scheduling & Pin Generation")
        print(f"{'='*60}")
        print(f"Found {len(opps)} PENDING opportunities in DB.")
        
        if not opps:
            print("⚠️ No PENDING opportunities found. Please run test_phase3.py first!")
            return

        # Step 2: Generate Pin variants for each opportunity
        print("\n--- Generating Pin Variants for Opportunities ---")
        for opp in opps:
            print(f"  → Generating pins for opportunity: '{opp.topic}'...")
            success = process_opportunity_and_create_pins(db, opp)
            if success:
                print("    ✅ Generated 3 Pin variants.")
            else:
                print("    ❌ Failed to generate pins.")

        # Step 3: Fetch all PENDING pins and schedule them
        pending_pins = db.query(Pin).filter_by(status="PENDING").all()
        print(f"\n--- Scheduling {len(pending_pins)} Pending Pins ---")
        
        scheduler = SmartScheduler(db)
        scheduled_pins = []
        
        for pin in pending_pins:
            scheduled_at = scheduler.schedule_pin(pin)
            scheduled_pins.append(pin)
            print(f"  ✅ Scheduled: ID={pin.id} | Title: '{pin.title[:40]}...'")
            print(f"     at {scheduled_at.strftime('%Y-%m-%d %H:%M:%S UTC')}")

        # Step 4: Verification of scheduling constraints
        print(f"\n--- Verifying Scheduling Constraints ---")
        all_ok = True
        
        # Sort by scheduled time to check separation
        scheduled_pins.sort(key=lambda p: p.scheduled_at)
        
        last_time = None
        for i, pin in enumerate(scheduled_pins):
            utc_time = pin.scheduled_at
            est_time = utc_time - timedelta(hours=5)
            est_hour = est_time.hour
            
            # Constraint 1: Check if peak time (8:00 AM/PM EST)
            is_peak = est_hour in [8, 20] and est_time.minute == 0
            peak_status = "PASS" if is_peak else "FAIL"
            if not is_peak:
                all_ok = False
                
            # Constraint 2: Check separation from last pin
            sep_status = "N/A"
            if last_time:
                diff = utc_time - last_time
                is_separated = diff >= timedelta(hours=12)
                sep_status = f"PASS ({diff.total_seconds() / 3600:.1f} hours)" if is_separated else f"FAIL ({diff.total_seconds() / 3600:.1f} hours)"
                if not is_separated:
                    all_ok = False
            
            print(f"  Pin #{i+1} (ID={pin.id}):")
            print(f"    - UTC:  {utc_time.strftime('%Y-%m-%d %H:%M:%S')}")
            print(f"    - EST:  {est_time.strftime('%Y-%m-%d %H:%M:%S')} (Hour: {est_hour}) -> Peak Check: {peak_status}")
            print(f"    - Spacing from last pin: {sep_status}")
            
            last_time = utc_time
            
        print(f"\n{'='*60}")
        if all_ok:
            print("🎉 ALL SCHEDULING CONSTRAINTS VERIFIED SUCCESSFULLY!")
        else:
            print("❌ SCHEDULING CONSTRAINTS VERIFICATION FAILED!")
        print(f"{'='*60}\n")

    except Exception as e:
        print(f"\n❌ Phase 4 test failed: {e}")
        import traceback
        traceback.print_exc()
    finally:
        db.close()

if __name__ == "__main__":
    run_phase4_test()

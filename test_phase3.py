"""
Phase 3 Test: Idea Generation & Email Notification
---------------------------------------------------
This script:
1. Picks 2 Core + 2 Expansion niches (for fast testing)
2. Scrapes top pins for each niche (Playwright)
3. Selects the best Core and best Expansion pin (Gemini)
4. Generates 1 content idea per selection (Gemini)
5. Saves the ideas as PENDING Opportunities in DB
6. Sends an approval email with links to approve/reject
"""
import os
import sys
import asyncio
import json

# Don't load .env — docker-compose provides the correct DATABASE_URL
# from dotenv import load_dotenv
# load_dotenv()

from app.database import SessionLocal, engine
from app.models import Base, Niche, Opportunity, Pin
from app.services.niche_curator import (
    curate_single_niche,
    select_best_pin,
    generate_idea_from_pin,
)
from app.services.email_service import send_opportunity_approval_email

# Create tables if missing
Base.metadata.create_all(bind=engine)


async def run_phase3_test():
    db = SessionLocal()
    try:
        # --- Step 1: Get 2 Core and 2 Expansion niches ---
        core_niches = (
            db.query(Niche)
            .filter_by(niche_type="core")
            .order_by(Niche.last_processed_at.asc().nullsfirst())
            .limit(2)
            .all()
        )
        expansion_niches = (
            db.query(Niche)
            .filter_by(niche_type="expansion")
            .order_by(Niche.last_processed_at.asc().nullsfirst())
            .limit(2)
            .all()
        )

        print(f"\n{'='*60}")
        print("PHASE 3 TEST: Idea Generation & Email Notification")
        print(f"{'='*60}")
        print(f"Core niches:      {[n.name for n in core_niches]}")
        print(f"Expansion niches: {[n.name for n in expansion_niches]}")

        # --- Step 2: Curate pins for each niche ---
        all_core_pins = []
        all_expansion_pins = []

        print(f"\n--- Curating Core Niches ---")
        for niche in core_niches:
            print(f"  → Processing '{niche.name}'...")
            pins = await curate_single_niche(db, niche)
            all_core_pins.extend(pins)
            print(f"    Curated {len(pins)} pins")

        print(f"\n--- Curating Expansion Niches ---")
        for niche in expansion_niches:
            print(f"  → Processing '{niche.name}'...")
            pins = await curate_single_niche(db, niche)
            all_expansion_pins.extend(pins)
            print(f"    Curated {len(pins)} pins")

        print(f"\nTotal Core Pins:      {len(all_core_pins)}")
        print(f"Total Expansion Pins: {len(all_expansion_pins)}")

        # --- Step 3: Select Best Pins (Gemini) ---
        new_ideas = []

        if all_core_pins:
            print(f"\n--- Selecting Best Core Pin (Gemini) ---")
            best_core = select_best_pin(all_core_pins)
            print(f"  🏆 Best Core Pin: {best_core.get('title', 'N/A')}")

            # --- Step 4: Generate Idea from Best Core Pin ---
            print(f"  💡 Generating content idea...")
            core_idea = generate_idea_from_pin(db, best_core)
            new_ideas.append(core_idea)
            print(f"  ✅ Idea: {core_idea.topic} (Score: {core_idea.final_score})")
        else:
            print("⚠️ No core pins curated — skipping core idea generation")

        if all_expansion_pins:
            print(f"\n--- Selecting Best Expansion Pin (Gemini) ---")
            best_expansion = select_best_pin(all_expansion_pins)
            print(f"  🏆 Best Expansion Pin: {best_expansion.get('title', 'N/A')}")

            print(f"  💡 Generating content idea...")
            expansion_idea = generate_idea_from_pin(db, best_expansion)
            new_ideas.append(expansion_idea)
            print(f"  ✅ Idea: {expansion_idea.topic} (Score: {expansion_idea.final_score})")
        else:
            print("⚠️ No expansion pins curated — skipping expansion idea generation")

        # --- Step 5: Send Email ---
        if new_ideas:
            print(f"\n--- Sending Approval Email ({len(new_ideas)} ideas) ---")
            send_opportunity_approval_email(new_ideas)
            print("✅ Email sent!")
        else:
            print("⚠️ No ideas generated — email not sent")

        # --- Summary ---
        print(f"\n{'='*60}")
        print("PHASE 3 SUMMARY")
        print(f"{'='*60}")
        pending_opps = db.query(Opportunity).filter_by(status="PENDING").count()
        print(f"Total PENDING Opportunities in DB: {pending_opps}")
        for idea in new_ideas:
            print(f"  ID={idea.id} | Topic: {idea.topic}")
            print(f"          Score: {idea.final_score}")
            print(f"          Source: {idea.source_pin_url}")
        print(f"{'='*60}")

    except Exception as e:
        print(f"\n❌ Phase 3 test failed: {e}")
        import traceback
        traceback.print_exc()
    finally:
        db.close()


if __name__ == "__main__":
    asyncio.run(run_phase3_test())

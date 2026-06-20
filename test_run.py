import asyncio
import os
from app.database import SessionLocal, engine, Base
from app.models import Website, WebsitePage, Opportunity, Pin
from app.services.crawler import extract_page_data, save_crawled_page
from app.services.opportunity_scoring import score_all_pages_and_create_opportunities
from app.services.content_generator import process_opportunity_and_create_pins

# 1. Create DB tables
Base.metadata.create_all(bind=engine)
db = SessionLocal()

async def run_test():
    print("🚀 Starting End-to-End Platform Test...\n")
    
    # 2. Setup Test Website
    website = db.query(Website).filter_by(domain="stewartlucas.com").first()
    if not website:
        website = Website(domain="stewartlucas.com", url="https://stewartlucas.com")
        db.add(website)
        db.commit()
        db.refresh(website)
    
    print("1️⃣ Testing Playwright Crawler...")
    test_url = "https://stewartlucas.com/recipe/smoky-tandoori-chicken" # Using a known path from the old agent
    
    # Fallback to homepage if the recipe path is wrong, but Playwright should handle 404s gracefully
    page_data = await extract_page_data(test_url)
    if not page_data or not page_data['title']:
        print("Crawler failed or returned empty on specific recipe, trying homepage...")
        page_data = await extract_page_data("https://stewartlucas.com")
        
    if page_data:
        print(f"✅ Crawler Success! Extracted Title: {page_data['title']}")
        saved_page = save_crawled_page(db, website.id, page_data)
        
        print("\n2️⃣ Testing Opportunity Scoring Engine...")
        new_opps = score_all_pages_and_create_opportunities(db)
        print(f"✅ Created {new_opps} new opportunities!")
        
        opp = db.query(Opportunity).filter_by(page_id=saved_page.id).first()
        if not opp:
            print("Forcing opportunity creation for testing purposes...")
            opp = Opportunity(
                page_id=saved_page.id,
                topic=saved_page.title,
                relevance_score=10.0,
                traffic_score=10.0,
                engagement_score=10.0,
                trend_score=10.0,
                competition_score=10.0,
                final_score=10.0,
                status="PENDING"
            )
            db.add(opp)
            db.commit()
            db.refresh(opp)

        print(f"✅ Opportunity Score: {opp.final_score}")
        
        print("\n3️⃣ Testing Gemini Content Generator...")
        success = process_opportunity_and_create_pins(db, opp)
        if success:
            pins = db.query(Pin).filter_by(url=opp.page.url).all()
            print(f"✅ Successfully generated {len(pins)} Pin variants!")
            for i, pin in enumerate(pins):
                print(f"\n--- Variant {i+1} ---")
                print(f"Title: {pin.title}")
                print(f"Desc:  {pin.description[:50]}...")
                print(f"Image: {pin.image_url}")
        else:
            print("❌ Gemini Content Generation failed.")
    else:
        print("❌ Crawler completely failed.")

if __name__ == "__main__":
    asyncio.run(run_test())

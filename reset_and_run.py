import os
import asyncio
from app.database import SessionLocal
from app.models import Pin, Opportunity, WebsitePage, Website
from app.services.crawler import extract_page_data, save_crawled_page
from app.services.opportunity_scoring import score_all_pages_and_create_opportunities
from app.services.content_generator import process_opportunity_and_create_pins
from app.services.email_service import send_pin_approval_email

# Force the SMTP host to the local network because API runs on host mode
os.environ["SMTP_HOST"] = "127.0.0.1"
os.environ["SMTP_PORT"] = "2525"

async def run_fresh_generation():
    db = SessionLocal()
    
    print("🗑️ Deleting all existing Pins and Opportunities...")
    db.query(Pin).delete()
    db.query(Opportunity).delete()
    db.query(WebsitePage).delete()
    db.commit()
    print("✅ Database cleared.")

    website = db.query(Website).filter_by(domain="stewartlucas.com").first()
    if not website:
        website = Website(domain="stewartlucas.com", url="https://stewartlucas.com")
        db.add(website)
        db.commit()
        db.refresh(website)

    print("🚀 Running crawler...")
    page_data = await extract_page_data("https://stewartlucas.com/")
    if page_data:
        saved_page = save_crawled_page(db, website.id, page_data)
        
        print("🧠 Scoring opportunities...")
        score_all_pages_and_create_opportunities(db)
        
        opportunities = db.query(Opportunity).filter(Opportunity.status == "PENDING").all()
        print(f"✅ Found {len(opportunities)} new opportunities.")
        
        for opp in opportunities:
            print(f"🎨 Generating content for: {opp.topic}...")
            process_opportunity_and_create_pins(db, opp)
            
        pins = db.query(Pin).all()
        print(f"✅ Successfully generated {len(pins)} fresh Pin variants!")
        
        if pins:
            print("📧 Sending approval email...")
            send_pin_approval_email(pins)
            print("✅ Email sent.")

if __name__ == "__main__":
    asyncio.run(run_fresh_generation())

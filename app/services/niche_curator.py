import os
import json
import asyncio
from datetime import datetime, timedelta
from google import genai
from sqlalchemy.orm import Session
from app.models import Niche, Board, Opportunity
from app.services.pinterest_research import PinterestResearchEngine
from app.services.email_service import send_opportunity_approval_email

# Initialize Gemini Client
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

async def get_or_create_niche_board(db: Session, board_name: str) -> Board:
    """
    Get board from DB, or create it on Pinterest (subject to rate-limits).
    Rate limit: At most 1 new board created in 3 days.
    """
    # 1. Check local DB
    board = db.query(Board).filter(Board.name.ilike(board_name)).first()
    if board:
        return board

    # 2. Check 3-day board creation rate limit
    three_days_ago = datetime.utcnow() - timedelta(days=3)
    recent_board = db.query(Board).filter(Board.created_at >= three_days_ago).first()
    
    if recent_board:
        fallback_name = "Healthy Lifestyle"
        fallback_board = db.query(Board).filter(Board.name.ilike(fallback_name)).first()
        if fallback_board:
            return fallback_board
        board_name = fallback_name

    # 3. Create board on Pinterest and DB
    print(f"Creating board '{board_name}' on Pinterest...")
    publisher = PinterestPublisher()
    
    try:
        pinterest_id = await publisher.get_or_create_board(board_name)
    except Exception as e:
        print(f"Error creating board on Pinterest: {e}")
        pinterest_id = f"dummy_{int(datetime.utcnow().timestamp())}"
        
    board = Board(
        board_id=pinterest_id,
        name=board_name,
        created_at=datetime.utcnow()
    )
    db.add(board)
    db.commit()
    db.refresh(board)
    return board

async def curate_single_niche(db: Session, niche: Niche) -> list:
    """
    Scrape top 5 pins for a niche. Does NOT save or repin them.
    Returns a list of dicts with pin data for analysis only.
    """
    research = PinterestResearchEngine()
    
    scraped_pins = await research.search_trending_pins(niche.name)
    if not scraped_pins:
        print(f"⚠️ No pins found for niche: {niche.name}")
        return []
    
    # Only keep top 5, mark niche as processed
    results = scraped_pins[:5]
    niche.last_processed_at = datetime.utcnow()
    db.commit()
    
    print(f"📌 Scraped {len(results)} pins for '{niche.name}' (no saving)")
    return results


def select_best_pin(pins: list) -> dict:
    """
    Use Gemini to select the single best pin from a list of scraped pin dicts.
    Each dict has keys: url, image_url, title, description.
    """
    if not pins:
        return None
    if len(pins) == 1:
        return pins[0]

    pin_list_data = []
    for i, p in enumerate(pins):
        pin_list_data.append({
            "index": i,
            "title": p.get("title", ""),
            "description": p.get("description", "")
        })

    prompt = f"""
    You are an expert Pinterest marketing analyst for a recipe & healthy living website.
    Below is a list of scraped Pinterest pins.
    Select the single best pin that is most relevant to recipes, food, or healthy living
    and has the highest potential for engagement and search popularity.
    
    Pins:
    {json.dumps(pin_list_data, indent=2)}
    
    Output strictly the selected index (0-based) as a single integer (e.g. 2). Do not include any other text.
    """

    try:
        response = client.models.generate_content(
            model='gemini-2.5-flash',
            contents=prompt,
        )
        text = response.text.strip()
        selected_idx = int(text)
        if 0 <= selected_idx < len(pins):
            return pins[selected_idx]
    except Exception as e:
        print(f"Gemini error selecting best pin: {e}")
        
    return pins[0]  # Fallback

def generate_idea_from_pin(db: Session, pin: dict) -> Opportunity:
    """
    Use Gemini to generate a recipe website content idea based on a scraped pin dict.
    Pin dict has keys: url, image_url, title, description.
    """
    pin_title = pin.get("title", "")
    pin_desc = pin.get("description", "")
    pin_url = pin.get("url", "")
    pin_image = pin.get("image_url", "")

    prompt = f"""
    You are a content strategist for a recipe & healthy living website.
    I found a trending Pinterest pin:
    Title: {pin_title}
    Description: {pin_desc}
    URL: {pin_url}
    
    Based on this trending pin, generate ONE original recipe blog post idea for our website.
    The idea should be:
    - A specific recipe or meal prep guide (e.g. "15-Minute Garlic Butter Shrimp Pasta")
    - SEO-optimized for Pinterest and Google search
    - Highly engaging for health-conscious home cooks
    - Unique — not a copy of the original pin
    
    Please also evaluate the idea on these metrics (scores from 0 to 100):
    1. relevance_score: how well it aligns with the trending topic
    2. traffic_score: search volume potential on Pinterest & Google
    3. engagement_score: click/save/share likelihood
    4. trend_score: how trendy the topic is right now
    5. competition_score: how low is the competition (100 = very low competition)
    
    Output strictly in JSON format with these keys:
    "topic" (the recipe blog post title),
    "relevance_score", "traffic_score", "engagement_score", "trend_score", "competition_score", "final_score"
    """

    try:
        response = client.models.generate_content(
            model='gemini-2.5-flash',
            contents=prompt,
        )
        text = response.text.strip()
        if text.startswith("```json"):
            text = text[7:-3]
        elif text.startswith("```"):
            text = text[3:-3]
            
        data = json.loads(text.strip())
        
        opp = Opportunity(
            topic=data.get("topic", pin_title),
            relevance_score=float(data.get("relevance_score", 70.0)),
            traffic_score=float(data.get("traffic_score", 70.0)),
            engagement_score=float(data.get("engagement_score", 70.0)),
            trend_score=float(data.get("trend_score", 70.0)),
            competition_score=float(data.get("competition_score", 70.0)),
            final_score=float(data.get("final_score", 70.0)),
            status="PENDING",
            source_pin_url=pin_url,
            source_pin_image=pin_image
        )
        db.add(opp)
        db.commit()
        db.refresh(opp)
        return opp
    except Exception as e:
        print(f"Error generating idea: {e}")
        # Fallback
        opp = Opportunity(
            topic=f"Recipe Idea Inspired By: {pin_title}",
            relevance_score=75.0,
            traffic_score=75.0,
            engagement_score=75.0,
            trend_score=75.0,
            competition_score=50.0,
            final_score=70.0,
            status="PENDING",
            source_pin_url=pin_url,
            source_pin_image=pin_image
        )
        db.add(opp)
        db.commit()
        db.refresh(opp)
        return opp

async def run_niche_curation_loop(db: Session) -> list:
    """
    Main loop to process 5 core & 5 expansion niches, curate top pins,
    select best core/expansion pins, generate ideas, and send email.
    """
    print("🔄 Running Niche Curation Loop...")
    
    # 1. Fetch next 5 Core and 5 Expansion niches
    core_niches = db.query(Niche).filter_by(niche_type="core").order_by(Niche.last_processed_at.asc().nullsfirst()).limit(5).all()
    expansion_niches = db.query(Niche).filter_by(niche_type="expansion").order_by(Niche.last_processed_at.asc().nullsfirst()).limit(5).all()
    
    print(f"Core Niches to process: {[n.name for n in core_niches]}")
    print(f"Expansion Niches to process: {[n.name for n in expansion_niches]}")
    
    all_core_pins = []
    all_expansion_pins = []
    
    # 2. Curate Core Niches
    for niche in core_niches:
        pins = await curate_single_niche(db, niche)
        all_core_pins.extend(pins)
        
    # 3. Curate Expansion Niches
    for niche in expansion_niches:
        pins = await curate_single_niche(db, niche)
        all_expansion_pins.extend(pins)
        
    new_ideas = []
    
    # 4. Generate Core Niche Idea
    best_core_pin = select_best_pin(all_core_pins)
    if best_core_pin:
        print(f"🏆 Best Core Pin: {best_core_pin.get('title', 'N/A')}")
        core_idea = generate_idea_from_pin(db, best_core_pin)
        new_ideas.append(core_idea)
        
    # 5. Generate Expansion Niche Idea
    best_expansion_pin = select_best_pin(all_expansion_pins)
    if best_expansion_pin:
        print(f"🏆 Best Expansion Pin: {best_expansion_pin.get('title', 'N/A')}")
        expansion_idea = generate_idea_from_pin(db, best_expansion_pin)
        new_ideas.append(expansion_idea)
        
    # 6. Send Approval Email
    if new_ideas:
        print("📧 Sending approval email for new ideas...")
        send_opportunity_approval_email(new_ideas)
        
    print(f"✅ Loop completed. Generated {len(new_ideas)} new ideas.")
    return new_ideas

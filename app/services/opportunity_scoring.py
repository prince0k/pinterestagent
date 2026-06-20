from sqlalchemy.orm import Session
from app.models import WebsitePage, Opportunity
import json

def calculate_opportunity_score(page: WebsitePage) -> float:
    """
    Calculates the final opportunity score (0-100) based on page data.
    This is a heuristic placeholder model that can be expanded with real Pinterest trends API data.
    """
    
    # 1. Relevance Score (Based on keyword density, headings length)
    headings = []
    if page.headings:
        try:
            headings = json.loads(page.headings)
        except:
            pass
    
    relevance_score = min(100.0, len(headings) * 10.0)
    
    # 2. Traffic / SEO Score (Proxy: length of meta description, keywords)
    traffic_score = 50.0
    if page.meta_description and len(page.meta_description) > 50:
        traffic_score += 25.0
    if page.keywords:
        traffic_score += 25.0
        
    # 3. Engagement / Visual Score (Proxy: presence of images)
    images = []
    if page.images:
        try:
            images = json.loads(page.images)
        except:
            pass
            
    engagement_score = min(100.0, len(images) * 20.0)
    
    # 4. Trend Score (Placeholder - would use Pinterest Trends API)
    trend_score = 75.0 
    
    # 5. Competition Score (Placeholder)
    competition_score = 50.0 
    
    # Weighted Final Score Calculation
    final_score = (
        (relevance_score * 0.25) +
        (traffic_score * 0.15) +
        (engagement_score * 0.30) +
        (trend_score * 0.20) +
        (competition_score * 0.10)
    )
    
    return round(min(100.0, final_score), 2)

def score_all_pages_and_create_opportunities(db: Session):
    pages = db.query(WebsitePage).all()
    created_count = 0
    
    for page in pages:
        # Check if opportunity already exists
        opp = db.query(Opportunity).filter(Opportunity.page_id == page.id).first()
        if opp:
            continue
            
        final_score = calculate_opportunity_score(page)
        
        # Create opportunity if score is above threshold
        if final_score > 40.0:
            opp = Opportunity(
                page_id=page.id,
                topic=page.title,
                relevance_score=60.0, # Replace with actual components in prod
                traffic_score=60.0,
                engagement_score=60.0,
                trend_score=75.0,
                competition_score=50.0,
                final_score=final_score,
                status="PENDING"
            )
            db.add(opp)
            created_count += 1
            
    db.commit()
    return created_count

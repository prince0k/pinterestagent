from fastapi import FastAPI, Depends, HTTPException, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import Pin, Opportunity, WebsitePage
import os

# Create static directories if they don't exist
os.makedirs("app/static/images", exist_ok=True)

app = FastAPI(
    title="Pinterest Growth Automation Platform",
    description="AI-powered system for analyzing website content and publishing to Pinterest",
    version="1.0.0"
)

app.mount("/static", StaticFiles(directory="app/static"), name="static")

templates = Jinja2Templates(directory="app/templates")

@app.get("/")
def read_root():
    return {"message": "Welcome to the Pinterest Growth Automation Platform API"}

@app.get("/health")
def health_check():
    return {"status": "ok"}

@app.get("/dashboard", response_class=HTMLResponse)
def view_dashboard(request: Request, db: Session = Depends(get_db)):
    pins = db.query(Pin).order_by(Pin.id.desc()).all()
    opportunities = db.query(Opportunity).order_by(Opportunity.final_score.desc()).all()
    pages = db.query(WebsitePage).all()
    return templates.TemplateResponse(
        request=request,
        name="dashboard.html",
        context={
            "pins": pins,
            "opportunities": opportunities,
            "pages": pages
        }
    )


@app.get("/api/pins/{pin_id}/approve", response_class=HTMLResponse)
def approve_pin(pin_id: int, title: str = None, description: str = None, url: str = None, db: Session = Depends(get_db)):
    pin = db.query(Pin).filter(Pin.id == pin_id).first()
    if not pin:
        raise HTTPException(status_code=404, detail="Pin not found")
    
    # Save overrides from dashboard if provided
    if title:
        pin.title = title
    if description:
        pin.description = description
    if url:
        pin.url = url
        
    # Use SmartScheduler to assign the optimal publication time
    from app.services.scheduler_and_analytics import SmartScheduler
    scheduler = SmartScheduler(db)
    scheduled_at = scheduler.schedule_pin(pin)
    
    return f"""
    <html>
        <body style="font-family: sans-serif; text-align: center; padding-top: 50px;">
            <h1 style="color: #10B981;">✅ Pin Approved & Scheduled!</h1>
            <p>The Pin "{pin.title}" is scheduled to be published at: <strong>{scheduled_at.strftime('%Y-%m-%d %H:%M:%S UTC')}</strong></p>
        </body>
    </html>
    """

@app.get("/api/pins/{pin_id}/reject", response_class=HTMLResponse)
def reject_pin(pin_id: int, db: Session = Depends(get_db)):
    pin = db.query(Pin).filter(Pin.id == pin_id).first()
    if not pin:
        raise HTTPException(status_code=404, detail="Pin not found")
    
    pin.status = "REJECTED"
    db.commit()
    
    return f"""
    <html>
        <body style="font-family: sans-serif; text-align: center; padding-top: 50px;">
            <h1 style="color: #EF4444;">❌ Pin Rejected</h1>
            <p>The Pin "{pin.title}" has been rejected and will not be published.</p>
        </body>
    </html>
    """

@app.get("/api/opportunities/{opp_id}/approve", response_class=HTMLResponse)
def approve_opportunity(opp_id: int, db: Session = Depends(get_db)):
    opp = db.query(Opportunity).filter(Opportunity.id == opp_id).first()
    if not opp:
        raise HTTPException(status_code=404, detail="Opportunity not found")
    
    # Trigger Pin variants generation via the Content Generator
    from app.services.content_generator import process_opportunity_and_create_pins
    process_opportunity_and_create_pins(db, opp)
    
    return f"""
    <html>
        <body style="font-family: sans-serif; text-align: center; padding-top: 50px;">
            <h1 style="color: #10B981;">✅ Opportunity Approved!</h1>
            <p>The content generation engine has generated Pins for "{opp.topic}".</p>
        </body>
    </html>
    """

@app.get("/api/opportunities/{opp_id}/reject", response_class=HTMLResponse)
def reject_opportunity(opp_id: int, db: Session = Depends(get_db)):
    opp = db.query(Opportunity).filter(Opportunity.id == opp_id).first()
    if not opp:
        raise HTTPException(status_code=404, detail="Opportunity not found")
    
    opp.status = "REJECTED"
    db.commit()
    
    return f"""
    <html>
        <body style="font-family: sans-serif; text-align: center; padding-top: 50px;">
            <h1 style="color: #EF4444;">❌ Opportunity Rejected</h1>
            <p>The opportunity "{opp.topic}" has been dismissed.</p>
        </body>
    </html>
    """

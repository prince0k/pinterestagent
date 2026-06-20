from sqlalchemy.orm import Session
from app.models import Niche

CORE_NICHES = [
    "Soy-free cooking",
    "High-protein meal prep",
    "Keto & low-carb recipes",
    "Gluten-free baking",
    "Anti-inflammatory diet",
    "Budget meal planning",
    "Diabetic-friendly recipes",
    "Vegan & plant-based meals",
    "PCOS diet & recipes",
    "Fertility nutrition",
    "Pregnancy-safe recipes",
    "Fatty liver diet",
    "Osteoporosis & bone health",
    "AIP (autoimmune protocol)",
    "Gut health & microbiome",
    "Thyroid-friendly eating",
    "Family weeknight dinners",
    "5-ingredient recipes",
    "One-pot & sheet-pan meals",
    "Healthy comfort food",
    "Smoothies & smoothie bowls",
    "Healthy desserts & baking",
    "Freezer meals & batch cooking",
    "Soup & stew season content",
    "Lunchbox & meal-prep-to-go",
    "Dairy-free recipes",
    "Macro & calorie tracking guides",
    "Healthy eating cheat sheets",
    "Grocery list & shopping guides",
    "Beginner home cooking basics"
]

EXPANSION_NICHES = [
    "Strength training for beginners",
    "Home workout routines (no equipment)",
    "Walking & step-count habits",
    "Sleep & recovery habits",
    "Stress management & cortisol",
    "Mindful eating practices",
    "Hydration habits & tips",
    "Supplement basics (vitamins/minerals)",
    "Meal planning for couples",
    "Healthy eating for college students",
    "Postpartum nutrition",
    "Healthy eating for menopause",
    "Kids' nutrition & picky eaters",
    "Healthy meal planning for seniors",
    "Intermittent fasting guidance",
    "Healthy meal planning on a time crunch",
    "Mental health & nutrition connection",
    "Sustainable & eco-friendly eating",
    "Travel-friendly healthy eating",
    "Healthy eating on shift work schedules"
]

def seed_niches(db: Session):
    print("🌱 Seeding Core and Expansion Niches...")
    added_count = 0
    
    # Core Niches
    for name in CORE_NICHES:
        niche = db.query(Niche).filter_by(name=name).first()
        if not niche:
            db.add(Niche(name=name, niche_type="core"))
            added_count += 1
            
    # Expansion Niches
    for name in EXPANSION_NICHES:
        niche = db.query(Niche).filter_by(name=name).first()
        if not niche:
            db.add(Niche(name=name, niche_type="expansion"))
            added_count += 1
            
    db.commit()
    print(f"✅ Seeding completed. Added {added_count} new niches.")
    return added_count

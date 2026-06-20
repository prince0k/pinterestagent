import os
import json
from google import genai
from sqlalchemy.orm import Session
from app.models import Opportunity, Pin

# Uses GEMINI_API_KEY from environment automatically by default
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

def generate_pin_content(opportunity: Opportunity):
    """
    Generates a single Pin Title, Description, and Image Prompt based on the opportunity.
    """
    prompt = f"""
    You are an expert Pinterest Growth Marketer.
    I have a content opportunity for the topic: "{opportunity.topic}".
    
    Please generate one highly engaging Pinterest Pin.
    Provide:
    1. title: A catchy, click-worthy title (max 75 characters)
    2. description: A keyword-rich description with a strong CTA and hashtags (max 500 characters)
    3. alt_text: Descriptive alt text for accessibility
    4. image_prompt: A highly detailed text-to-image prompt to generate a 2:3 aspect ratio (1000x1500) Pinterest-optimized background image for this topic. Do not include text in the prompt itself, just the visual scene.
    
    Output strictly in JSON format as a dictionary with the keys: "title", "description", "alt_text", "image_prompt".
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
        return data
    except Exception as e:
        print(f"Failed to generate content: {e}")
        return {}

def generate_pin_image(prompt: str) -> str:
    """
    Generates a Pinterest image (1000x1500) using Gemini's Nano Banana Image endpoint.
    Saves it locally to the filesystem and returns a static file relative URL.
    """
    try:
        response = client.models.generate_content(
            model="gemini-2.5-flash-image",
            contents=[f"Create a Pinterest-optimized background image in a 2:3 aspect ratio (1000x1500). {prompt}"],
        )
        import uuid
        import io
        from PIL import Image
        os.makedirs("app/static/images", exist_ok=True)
        for part in response.parts:
            if part.inline_data is not None:
                image_bytes = part.inline_data.data
                filename = f"pin_{uuid.uuid4().hex}.jpg"
                filepath = os.path.join("app/static/images", filename)
                
                # Compress and save image to resolve slow loading issues
                try:
                    image = Image.open(io.BytesIO(image_bytes))
                    # Resize to 600x900 to keep it very crisp but highly optimized
                    image = image.resize((600, 900), Image.Resampling.LANCZOS)
                    image.save(filepath, "JPEG", quality=65, optimize=True)
                except Exception as img_err:
                    print(f"Failed to compress image, writing raw bytes: {img_err}")
                    with open(filepath, "wb") as f:
                        f.write(image_bytes)
                return f"/static/images/{filename}"
                
        return f"https://via.placeholder.com/1000x1500.png?text={prompt[:20].replace(' ', '+')}"
    except Exception as e:
        print(f"Failed to generate image: {e}")
        # Fallback simulated URL
        return f"https://via.placeholder.com/1000x1500.png?text={prompt[:20].replace(' ', '+')}"

def process_opportunity_and_create_pins(db: Session, opportunity: Opportunity):
    """
    Takes an opportunity, generates content, generates a single image, and queues a single Pin for approval.
    """
    data = generate_pin_content(opportunity)
    if not data:
        return False
        
    image_url = generate_pin_image(data.get('image_prompt', ''))
    
    pin = Pin(
        board_id=None, # Will be assigned by Board Management System
        title=data.get('title', ''),
        description=data.get('description', ''),
        url=opportunity.page.url if opportunity.page else "https://stewartlucas.com",
        image_url=image_url,
        alt_text=data.get('alt_text', ''),
        status="PENDING"
    )
    db.add(pin)
    
    opportunity.status = "APPROVED"
    db.commit()
    return True

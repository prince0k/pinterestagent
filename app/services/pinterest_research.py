import httpx
import os

class PinterestResearchEngine:
    def __init__(self):
        self.token = os.getenv("PINTEREST_TOKEN")
        self.base_url = "https://api-sandbox.pinterest.com/v5" if os.getenv("PINTEREST_ENV") == "sandbox" else "https://api.pinterest.com/v5"
        self.headers = {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json"
        }

    async def get_board_trends(self, board_id: str):
        """
        Fetch pins from a board to analyze what is currently performing.
        """
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{self.base_url}/boards/{board_id}/pins",
                headers=self.headers
            )
            if response.status_code == 200:
                return response.json()
            else:
                print(f"Error fetching board {board_id}: {response.text}")
                return None

    async def analyze_pin_visuals(self, pin_image_url: str):
        """
        Placeholder for visual analysis of a pin.
        In a full implementation, this might pass the image to Google Cloud Vision
        or Gemini Vision to extract colors, typography, and composition.
        """
        # TODO: Implement Gemini Vision API integration for deep visual analysis
        return {
            "primary_color": "#E60023",
            "has_text_overlay": True,
            "composition": "center-focused"
        }

    async def search_trending_keywords(self, topic: str):
        """
        Search Pinterest for trending pins related to a topic to extract keywords.
        """
        async with httpx.AsyncClient() as client:
            # Note: Pinterest v5 API search endpoints are restricted for some apps,
            # this acts as a stub for where Playwright scraping might be necessary 
            # if the official API lacks search endpoints for the developer tier.
            pass
        return ["healthy", "quick recipe", "nutrition"]

    async def search_trending_pins(self, query: str):
        """
        Use Playwright to search Pinterest and extract top 5 pins.
        """
        from playwright.async_api import async_playwright
        from bs4 import BeautifulSoup
        
        url = f"https://www.pinterest.com/search/pins/?q={query.replace(' ', '%20')}"
        print(f"Scraping Pinterest search for: '{query}'...")
        
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            context = await browser.new_context(
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
            )
            page = await context.new_page()
            try:
                await page.goto(url, timeout=30000)
                await page.wait_for_timeout(5000) # Wait for page rendering
                content = await page.content()
            except Exception as e:
                print(f"Playwright error scraping '{query}': {e}")
                content = ""
            finally:
                await browser.close()
                
        if not content:
            return []
            
        soup = BeautifulSoup(content, 'html.parser')
        pins = []
        
        for a in soup.find_all('a', href=True):
            href = a['href']
            if href.startswith('/pin/'):
                pin_url = f"https://www.pinterest.com{href}"
                img = a.find('img')
                img_url = img.get('src') if img else None
                alt = img.get('alt') if img else ""
                
                # De-duplicate
                if img_url and not any(p['url'] == pin_url for p in pins):
                    pins.append({
                        "url": pin_url,
                        "image_url": img_url,
                        "title": alt or query,
                        "description": alt or ""
                    })
                    if len(pins) >= 5:
                        break
                        
        return pins


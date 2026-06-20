import asyncio
import json
from playwright.async_api import async_playwright
from bs4 import BeautifulSoup
from sqlalchemy.orm import Session
from app.models import WebsitePage, Website
from datetime import datetime

async def extract_page_data(url: str):
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()
        try:
            await page.goto(url, timeout=30000)
            content = await page.content()
            title = await page.title()
        except Exception as e:
            print(f"Error crawling {url}: {e}")
            await browser.close()
            return None
        
        await browser.close()

    soup = BeautifulSoup(content, 'html.parser')
    
    # Meta Description
    meta_desc = soup.find('meta', attrs={'name': 'description'})
    meta_description = meta_desc['content'] if meta_desc else ""
    
    # Headings
    headings = []
    for h in soup.find_all(['h1', 'h2', 'h3']):
        headings.append({"tag": h.name, "text": h.get_text(strip=True)})
        
    # Categories / Tags (Assuming standard WP or semantic classes, customize per site)
    # This is a generic extractor, looking for elements with 'category' or 'tag' in class
    categories = []
    tags = []
    for el in soup.find_all(class_=lambda c: c and 'category' in c.lower()):
        categories.append(el.get_text(strip=True))
    for el in soup.find_all(class_=lambda c: c and 'tag' in c.lower()):
        tags.append(el.get_text(strip=True))
        
    # Keywords (From meta)
    meta_keywords = soup.find('meta', attrs={'name': 'keywords'})
    keywords = meta_keywords['content'] if meta_keywords else ""
    
    # Images
    images = []
    for img in soup.find_all('img'):
        src = img.get('src')
        alt = img.get('alt', '')
        if src:
            images.append({"src": src, "alt": alt})
            
    # Publication Date (Generic extraction via meta tags)
    pub_date_meta = soup.find('meta', property='article:published_time')
    pub_date = None
    if pub_date_meta and pub_date_meta.get('content'):
        try:
            pub_date = datetime.fromisoformat(pub_date_meta['content'].replace('Z', '+00:00'))
        except ValueError:
            pass
            
    # Discover internal links
    internal_links = set()
    from urllib.parse import urlparse, urljoin
    base_domain = urlparse(url).netloc
    for a in soup.find_all('a', href=True):
        href = a['href']
        full_url = urljoin(url, href)
        if urlparse(full_url).netloc == base_domain and '#' not in href:
            internal_links.add(full_url)
            
    return {
        "url": url,
        "title": title,
        "meta_description": meta_description,
        "headings": json.dumps(headings),
        "categories": ",".join(set(categories)),
        "tags": ",".join(set(tags)),
        "keywords": keywords,
        "images": json.dumps(images),
        "publication_date": pub_date,
        "internal_links": list(internal_links)
    }

def save_crawled_page(db: Session, website_id: int, data: dict):
    # Check if page exists
    page = db.query(WebsitePage).filter(WebsitePage.url == data['url']).first()
    if not page:
        page = WebsitePage(website_id=website_id, url=data['url'])
        db.add(page)
        
    page.title = data['title']
    page.meta_description = data['meta_description']
    page.headings = data['headings']
    page.categories = data['categories']
    page.tags = data['tags']
    page.keywords = data['keywords']
    page.images = data['images']
    if data['publication_date']:
        page.publication_date = data['publication_date']
        
    db.commit()
    db.refresh(page)
    return page

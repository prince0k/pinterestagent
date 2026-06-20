import asyncio
import os
from app.services.crawler import extract_page_data

async def run_discovery_crawl():
    seed_url = "https://stewartlucas.com"
    print(f"🚀 Starting Discovery Crawl on {seed_url}...\n")
    
    page_data = await extract_page_data(seed_url)
    if page_data:
        print(f"✅ Successfully crawled: {page_data['title']}")
        print(f"🔗 Found {len(page_data.get('internal_links', []))} internal links!")
        
        # Categorize the links to show available content
        categories = {}
        for link in page_data.get('internal_links', []):
            parts = link.replace('https://stewartlucas.com', '').strip('/').split('/')
            if len(parts) > 0 and parts[0]:
                category = parts[0]
                if category not in categories:
                    categories[category] = 0
                categories[category] += 1
                
        print("\n📊 Available Content Areas Discovered:")
        for category, count in categories.items():
            print(f"  - /{category} : {count} links")
            
        print("\nSample URLs found:")
        for link in list(page_data.get('internal_links', []))[:10]:
            print(f"  - {link}")
    else:
        print("❌ Crawler completely failed.")

if __name__ == "__main__":
    asyncio.run(run_discovery_crawl())

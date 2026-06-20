import os
print("DATABASE_URL:", os.environ.get("DATABASE_URL", "NOT SET"))
print("GEMINI_API_KEY:", os.environ.get("GEMINI_API_KEY", "NOT SET")[:20] + "..." if os.environ.get("GEMINI_API_KEY") else "NOT SET")
print("PINTEREST_TOKEN:", os.environ.get("PINTEREST_TOKEN", "NOT SET")[:20] + "..." if os.environ.get("PINTEREST_TOKEN") else "NOT SET")

# Also check what load_dotenv does
from dotenv import load_dotenv
load_dotenv(override=False)
print("\nAfter load_dotenv(override=False):")
print("DATABASE_URL:", os.environ.get("DATABASE_URL", "NOT SET"))

from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Float, Boolean
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from .database import Base

class Website(Base):
    __tablename__ = "websites"
    id = Column(Integer, primary_key=True, index=True)
    domain = Column(String, unique=True, index=True)
    url = Column(String)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    pages = relationship("WebsitePage", back_populates="website")

class WebsitePage(Base):
    __tablename__ = "website_pages"
    id = Column(Integer, primary_key=True, index=True)
    website_id = Column(Integer, ForeignKey("websites.id"))
    url = Column(String, unique=True, index=True)
    title = Column(String)
    meta_description = Column(Text, nullable=True)
    headings = Column(Text, nullable=True) # JSON stored as Text
    categories = Column(String, nullable=True)
    tags = Column(String, nullable=True)
    keywords = Column(Text, nullable=True)
    images = Column(Text, nullable=True) # JSON stored as Text
    publication_date = Column(DateTime(timezone=True), nullable=True)
    last_crawled = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    website = relationship("Website", back_populates="pages")
    opportunities = relationship("Opportunity", back_populates="page")

class Board(Base):
    __tablename__ = "boards"
    id = Column(Integer, primary_key=True, index=True)
    board_id = Column(String, unique=True, index=True) # Pinterest Board ID
    name = Column(String)
    description = Column(Text, nullable=True)
    keywords = Column(Text, nullable=True)
    content_count = Column(Integer, default=0)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    pins = relationship("Pin", back_populates="board")

class Pin(Base):
    __tablename__ = "pins"
    id = Column(Integer, primary_key=True, index=True)
    pin_id = Column(String, unique=True, index=True, nullable=True)
    board_id = Column(Integer, ForeignKey("boards.id"))
    title = Column(String)
    description = Column(Text, nullable=True)
    url = Column(String)
    image_url = Column(String)
    alt_text = Column(String, nullable=True)
    status = Column(String, default="PENDING") # PENDING, SCHEDULED, PUBLISHED, FAILED
    scheduled_at = Column(DateTime(timezone=True), nullable=True)
    published_at = Column(DateTime(timezone=True), nullable=True)
    
    board = relationship("Board", back_populates="pins")

class Opportunity(Base):
    __tablename__ = "opportunities"
    id = Column(Integer, primary_key=True, index=True)
    page_id = Column(Integer, ForeignKey("website_pages.id"), nullable=True)
    topic = Column(String)
    relevance_score = Column(Float)
    traffic_score = Column(Float)
    engagement_score = Column(Float)
    trend_score = Column(Float)
    competition_score = Column(Float)
    final_score = Column(Float, index=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    status = Column(String, default="PENDING") # PENDING, APPROVED, REJECTED
    source_pin_url = Column(String, nullable=True)
    source_pin_image = Column(String, nullable=True)
    
    page = relationship("WebsitePage", back_populates="opportunities")

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True)
    role = Column(String, default="admin")
    created_at = Column(DateTime(timezone=True), server_default=func.now())

class Niche(Base):
    __tablename__ = "niches"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, index=True)
    niche_type = Column(String) # core, expansion
    last_processed_at = Column(DateTime(timezone=True), nullable=True)


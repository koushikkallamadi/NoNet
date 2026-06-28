from sqlalchemy import Column, Integer, String, DateTime
from datetime import datetime, timezone
from database import Base

class CachedSite(Base):
    __tablename__ = "cached_sites"

    id = Column(Integer, primary_key=True, index=True)
    url = Column(String, unique=True, index=True)
    domain = Column(String, index=True)
    title = Column(String, default="Untitled")
    local_path = Column(String)
    crawled_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

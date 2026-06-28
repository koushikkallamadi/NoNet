import os
import subprocess
from urllib.parse import urlparse
from fastapi import FastAPI, Depends, HTTPException, BackgroundTasks
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from pydantic import BaseModel
import models
from database import engine, get_db

# Create DB tables
models.Base.metadata.create_all(bind=engine)

app = FastAPI(title="NoNet API")

# Configure CORS for React frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount cache directory so frontend can load saved HTML/assets
cache_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "cache")
os.makedirs(cache_dir, exist_ok=True)
app.mount("/cache", StaticFiles(directory=cache_dir), name="cache")

class CrawlRequest(BaseModel):
    url: str

def run_spider(url: str, db: Session):
    try:
        # Run the Scrapy spider as a subprocess
        crawler_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "crawler")
        subprocess.run(
            ["python", "-m", "scrapy", "crawl", "basic", "-a", f"url={url}"],
            cwd=crawler_dir,
            check=True
        )
        
        parsed_url = urlparse(url)
        domain = parsed_url.netloc
        
        # After crawling, check if the site is in DB, if not, add it
        existing_site = db.query(models.CachedSite).filter(models.CachedSite.url == url).first()
        if not existing_site:
            path = parsed_url.path
            if not path or path == '/':
                file_name = 'index.html'
            else:
                file_name = path.strip('/').replace('/', '_') + '.html'
            
            local_path = f"/cache/{domain}/{file_name}"
            
            new_site = models.CachedSite(
                url=url,
                domain=domain,
                title=domain, # Simplification for V0.1
                local_path=local_path
            )
            db.add(new_site)
            db.commit()
    except Exception as e:
        print(f"Crawler failed for {url}: {e}")

@app.post("/api/crawl")
def crawl_url(request: CrawlRequest, background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    # Start crawling in background
    background_tasks.add_task(run_spider, request.url, db)
    return {"message": "Crawling started", "url": request.url}

@app.get("/api/sites")
def get_sites(db: Session = Depends(get_db)):
    sites = db.query(models.CachedSite).order_by(models.CachedSite.crawled_at.desc()).all()
    return sites

# Proxy Offline Toggle Management
PROXY_FLAG_FILE = os.path.join(os.path.dirname(os.path.dirname(__file__)), "proxy", ".offline")

@app.get("/api/proxy/status")
def get_proxy_status():
    is_offline = os.path.exists(PROXY_FLAG_FILE)
    return {"offline_mode": is_offline}

@app.post("/api/proxy/toggle")
def toggle_proxy_status():
    is_offline = os.path.exists(PROXY_FLAG_FILE)
    if is_offline:
        os.remove(PROXY_FLAG_FILE)
    else:
        # Create flag file
        os.makedirs(os.path.dirname(PROXY_FLAG_FILE), exist_ok=True)
        with open(PROXY_FLAG_FILE, 'w') as f:
            f.write("offline")
    return {"offline_mode": not is_offline}


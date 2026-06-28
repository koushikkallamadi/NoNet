import os
import json
import logging
from mitmproxy import http
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Setup DB Connection to the Backend's DB
DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "backend", "nonet.db")
engine = create_engine(f"sqlite:///{DB_PATH}", connect_args={"check_same_thread": False})
Session = sessionmaker(bind=engine)

# To interact with the models, we can either import them or just use raw SQL for speed.
# We will use raw SQL here to avoid circular dependencies and keep it lightweight.
from sqlalchemy import text

class NoNetProxy:
    def __init__(self):
        # We can toggle this via a file or an API later. For V0.2, we read a file flag.
        self.offline_flag_file = os.path.join(os.path.dirname(__file__), ".offline")
        
    @property
    def is_offline(self):
        return os.path.exists(self.offline_flag_file)

    def request(self, flow: http.HTTPFlow):
        """Intercepts outgoing requests."""
        if not self.is_offline:
            return # Let it go to the internet
            
        # We are offline. Try to find a cached response!
        url = flow.request.url
        method = flow.request.method
        
        logging.info(f"Offline Mode: Intercepting {method} {url}")
        
        with Session() as session:
            result = session.execute(
                text("SELECT response_body, response_headers, status_code FROM network_cache WHERE url = :url AND method = :method ORDER BY crawled_at DESC LIMIT 1"),
                {"url": url, "method": method}
            ).fetchone()
            
            if result:
                body, headers_json, status_code = result
                try:
                    headers_dict = json.loads(headers_json) if headers_json else {}
                except:
                    headers_dict = {}
                
                # Mock the response so it never hits the network
                flow.response = http.Response.make(
                    status_code,
                    body,
                    headers_dict
                )
                logging.info(f"Cache HIT for {url}")
            else:
                # Cache miss
                flow.response = http.Response.make(
                    503,
                    b"NoNet Offline: This resource was not cached.",
                    {"Content-Type": "text/plain"}
                )
                logging.warning(f"Cache MISS for {url}")

    def response(self, flow: http.HTTPFlow):
        """Records incoming responses from the internet."""
        if self.is_offline:
            return # Don't record what we just served from cache
            
        url = flow.request.url
        method = flow.request.method
        status_code = flow.response.status_code
        
        # Don't cache streaming or huge responses in this basic V0.2 version
        if "content-length" in flow.response.headers:
            try:
                if int(flow.response.headers["content-length"]) > 50_000_000: # 50MB max
                    return
            except:
                pass

        headers_dict = dict(flow.response.headers)
        headers_json = json.dumps(headers_dict)
        
        body = flow.response.get_content()
        
        # Save to database
        with Session() as session:
            # Upsert or insert depending on if we have it
            existing = session.execute(
                text("SELECT id FROM network_cache WHERE url = :url AND method = :method"),
                {"url": url, "method": method}
            ).fetchone()
            
            if existing:
                session.execute(
                    text("UPDATE network_cache SET response_body = :body, response_headers = :headers, status_code = :status, crawled_at = CURRENT_TIMESTAMP WHERE id = :id"),
                    {"body": body, "headers": headers_json, "status": status_code, "id": existing[0]}
                )
            else:
                session.execute(
                    text("INSERT INTO network_cache (url, method, status_code, response_headers, response_body, crawled_at) VALUES (:url, :method, :status, :headers, :body, CURRENT_TIMESTAMP)"),
                    {"url": url, "method": method, "status": status_code, "headers": headers_json, "body": body}
                )
            session.commit()
            logging.info(f"Recorded {method} {url}")

addons = [
    NoNetProxy()
]

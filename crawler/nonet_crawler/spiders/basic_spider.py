import scrapy
import os
import hashlib
from urllib.parse import urlparse, urljoin
from bs4 import BeautifulSoup

class BasicSpider(scrapy.Spider):
    name = "basic"
    
    def __init__(self, url=None, *args, **kwargs):
        super(BasicSpider, self).__init__(*args, **kwargs)
        self.start_urls = [url] if url else []
        self.base_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__)))), 'cache')
        self.custom_settings = {
            'ROBOTSTXT_OBEY': False,
        }

    def parse(self, response):
        parsed_url = urlparse(response.url)
        domain = parsed_url.netloc
        
        # Create directory for the domain
        domain_dir = os.path.join(self.base_dir, domain)
        assets_dir = os.path.join(domain_dir, 'assets')
        os.makedirs(assets_dir, exist_ok=True)
        
        soup = BeautifulSoup(response.body, 'html.parser', from_encoding=response.encoding)
        
        # Tags to process: (tag_name, attribute)
        tags_to_process = [
            ('img', 'src'),
            ('script', 'src'),
            ('link', 'href')
        ]
        
        for tag_name, attr in tags_to_process:
            for tag in soup.find_all(tag_name):
                url = tag.get(attr)
                if not url:
                    continue
                # Skip data URIs or empty
                if url.startswith('data:') or url.startswith('#'):
                    continue
                    
                # We need to process stylesheets specifically for link tags
                if tag_name == 'link':
                    rel = tag.get('rel', [])
                    if 'stylesheet' not in rel:
                        continue

                # Make URL absolute
                absolute_url = urljoin(response.url, url)
                
                # Generate local filename based on hash
                url_hash = hashlib.md5(absolute_url.encode('utf-8')).hexdigest()
                
                # Guess extension
                parsed_asset_url = urlparse(absolute_url)
                ext = os.path.splitext(parsed_asset_url.path)[1]
                if not ext:
                    if tag_name == 'img': ext = '.png'
                    elif tag_name == 'script': ext = '.js'
                    elif tag_name == 'link': ext = '.css'
                
                local_filename = f"{url_hash}{ext}"
                local_path = f"./assets/{local_filename}"
                
                # Rewrite HTML
                tag[attr] = local_path
                
                # Yield request to download asset
                yield scrapy.Request(
                    absolute_url,
                    callback=self.save_asset,
                    meta={'domain': domain, 'filename': local_filename}
                )
                
        # Save modified HTML
        path = parsed_url.path
        if not path or path == '/':
            file_name = 'index.html'
        else:
            file_name = path.strip('/').replace('/', '_') + '.html'
            
        file_path = os.path.join(domain_dir, file_name)
        
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(str(soup))
            
        self.log(f'Saved modified HTML to {file_path}')

    def save_asset(self, response):
        domain = response.meta['domain']
        filename = response.meta['filename']
        
        asset_path = os.path.join(self.base_dir, domain, 'assets', filename)
        
        with open(asset_path, 'wb') as f:
            f.write(response.body)
            
        self.log(f'Saved asset {filename}')

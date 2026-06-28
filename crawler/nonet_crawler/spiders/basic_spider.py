import scrapy
import os
from urllib.parse import urlparse

class BasicSpider(scrapy.Spider):
    name = "basic"
    
    def __init__(self, url=None, *args, **kwargs):
        super(BasicSpider, self).__init__(*args, **kwargs)
        self.start_urls = [url] if url else []
        self.base_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__)))), 'cache')

    def parse(self, response):
        parsed_url = urlparse(response.url)
        domain = parsed_url.netloc
        path = parsed_url.path
        
        # Determine the file path
        if not path or path == '/':
            file_name = 'index.html'
        else:
            file_name = path.strip('/').replace('/', '_') + '.html'
            
        # Create directory for the domain
        domain_dir = os.path.join(self.base_dir, domain)
        os.makedirs(domain_dir, exist_ok=True)
        
        file_path = os.path.join(domain_dir, file_name)
        
        with open(file_path, 'wb') as f:
            f.write(response.body)
            
        self.log(f'Saved file {file_path}')

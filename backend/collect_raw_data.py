import requests
import json
import os
import re
import time
import hashlib
import sys
import django
from typing import List, Dict, Any, Optional
from urllib.parse import urlparse, parse_qs, urlencode, urlunparse

# Initialize Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

from emergencies.models import ApiEndpoint
from emergencies.services.config_service import ConfigService

RAW_DATA_DIR = "datos_crudos"

class BaseScraper:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        })

    def save_to_json(self, filename: str, data: Any):
        if not os.path.exists(RAW_DATA_DIR):
            os.makedirs(RAW_DATA_DIR)
        
        safe_name = filename.replace("/", "_").replace("?", "_").replace(":", "_").replace(".", "_")
        if len(safe_name) > 200:
            url_hash = hashlib.sha256(filename.encode()).hexdigest()[:16]
            safe_name = f"{url_hash}_{safe_name[:150]}"
            
        path = os.path.join(RAW_DATA_DIR, f"{safe_name}.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=4)
        print(f"  [Saved] -> {path}")

    def fetch_with_retry(self, url: str, headers: Optional[Dict] = None, retries: int = 3) -> Optional[requests.Response]:
        for i in range(retries):
            try:
                response = self.session.get(url, headers=headers, timeout=20)
                if response.status_code == 200:
                    return response
                print(f"  [Error] {url} returned {response.status_code}. Retry {i+1}/{retries}")
            except Exception as e:
                print(f"  [Exception] {url}: {e}. Retry {i+1}/{retries}")
            time.sleep(3)
        return None

    def clean_js_to_json(self, text: str) -> str:
        text = re.sub(r'/\*[\s\S]*?\*/', '', text)
        text = re.sub(r'//.*', '', text)
        text = text.replace('`', '"')
        text = re.sub(r'(?<=[{\s,])(\w+)\s*:', r'"\1":', text)
        text = re.sub(r"'(.*?)'\s*:", r'"\1":', text)
        text = re.sub(r":\s*'(.*?)'", r': "\1"', text)
        text = re.sub(r",\s*'(.*?)'", r', "\1"', text)
        text = re.sub(r"\[\s*'(.*?)'", r'["\1"', text)
        text = re.sub(r',\s*([\]}])', r'\1', text)
        return text

class PaginatedScraper(BaseScraper):
    def collect(self, url: str, config: Dict):
        print(f"Processing Paginated: {url}")
        all_data = []
        parsed = urlparse(url)
        params = config.get('params', {}).copy()
        limit = params.get('limit', 100)
        offset = 0
        while True:
            current_params = params.copy()
            current_params['offset'] = offset
            query_string = urlencode(current_params, doseq=True)
            current_url = urlunparse(parsed._replace(query=query_string))
            headers = config.get('headers', {})
            response = self.fetch_with_retry(current_url, headers=headers)
            if not response:
                print(f"  [Critical] Stopped at offset {offset}. Saving partial data...")
                break
            try:
                data = response.json()
            except json.JSONDecodeError:
                print(f"  [Fail] Invalid JSON at offset {offset}")
                break
            if not data or (isinstance(data, list) and len(data) == 0): break
            page_items = data if isinstance(data, list) else data.get('data', [])
            if not page_items: break
            all_data.extend(page_items)
            print(f"  Fetched {len(page_items)} items (Total: {len(all_data)})")
            offset += limit
            time.sleep(1)
        self.save_to_json(url, all_data)

class LimitScraper(BaseScraper):
    def collect(self, url: str, config: Dict):
        print(f"Processing Limit-based: {url}")
        headers = config.get('headers', {})
        response = self.fetch_with_retry(url, headers=headers)
        if response:
            try:
                data = response.json()
                if not data: print(f"  [Warning] API returned empty list [].")
                self.save_to_json(url, data)
            except json.JSONDecodeError:
                print(f"  [Fail] Invalid JSON response")

class FlatScraper(BaseScraper):
    def collect(self, url: str, config: Dict):
        print(f"Processing Flat: {url}")
        headers = config.get('headers', {})
        response = self.fetch_with_retry(url, headers=headers)
        if response:
            try:
                self.save_to_json(url, response.json())
            except json.JSONDecodeError:
                print(f"  [Fail] Invalid JSON response")

class JsRegexScraper(BaseScraper):
    def collect(self, url: str, config: Dict):
        print(f"Processing JS/Script Regex: {url}")
        headers = config.get('headers', {})
        response = self.fetch_with_retry(url, headers=headers)
        if not response: return
        
        text = response.text
        
        if "macros/echo" in url:
            marker = "vrPoints_"
            start_marker_pos = text.find(marker)
            if start_marker_pos != -1:
                start = text.find('(', start_marker_pos)
                end = text.rfind(')')
                if start != -1 and end != -1 and end > start:
                    json_content = text[start+1:end]
                    try:
                        data = json.loads(json_content)
                        self.save_to_json(url, data)
                        return
                    except Exception as e:
                        print(f"  [Parse Fail] Google Script JSON error: {e}")
            print(f"  [Fail] Could not find vrPoints_ wrapper in Google Script")
            return

        pattern = r'(?:const|let|var)\s+(\w+)\s*=\s*(\[[\s\S]*?\])(?=\s*;|\s*[\n\r]|$)'
        matches = re.findall(pattern, text)
        
        if not matches:
            print(f"  [Fail] No arrays found in JS file")
            return

        extracted_data = {}
        for var_name, array_text in matches:
            try:
                cleaned = self.clean_js_to_json(array_text)
                extracted_data[var_name] = json.loads(cleaned)
                print(f"  Extracted {var_name} with {len(extracted_data[var_name])} items")
            except Exception as e:
                print(f"  [Var Fail] Could not parse {var_name}: {e}")

        if extracted_data:
            self.save_to_json(url, extracted_data)

def main():
    scrapers = {
        "OFFSET": PaginatedScraper(),
        "NONE": FlatScraper(),
        "LIMIT": LimitScraper(),
        "JS": JsRegexScraper()
    }
    
    print("Starting data collection from database config...")
    
    endpoints = ApiEndpoint.objects.filter(is_active=True)
    for endpoint in endpoints:
        config = ConfigService.get_endpoint_config(endpoint.provider_key, endpoint.endpoint_key)
        url = config['url']
        pagination = config['pagination']

        if '.js' in url or 'macros/echo' in url:
            scrapers["JS"].collect(url, config)
        elif pagination == 'OFFSET':
            scrapers["OFFSET"].collect(url, config)
        elif pagination == 'LIMIT':
            scrapers["LIMIT"].collect(url, config)
        else:
            scrapers["NONE"].collect(url, config)

    # Add specialized scrapers that don't fit the BaseScraper pattern
    try:
        from emergencies.services.playwright_scraper import realizar_barrido_inteligente
        print("Starting specialized Playwright scraper for missing persons...")
        realizar_barrido_inteligente()
    except Exception as e:
        print(f"Error running Playwright scraper: {e}")

    print("Data collection complete. Files are in /datos_crudos/")


if __name__ == "__main__":
    main()

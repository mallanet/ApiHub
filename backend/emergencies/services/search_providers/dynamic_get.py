import aiohttp
import asyncio
import logging
from typing import List, Dict, Any, Callable
from .base import BaseSearchProvider, NormalizedResult

logger = logging.getLogger(__name__)

class DynamicGetProvider(BaseSearchProvider):
    """
    Generic provider for APIs where search queries are passed via GET parameters.
    """

    def __init__(self, configs: List[Dict[str, Any]]):
        """
        Initialize the provider with a list of configurations.
        
        Args:
            configs: List of dicts containing:
                - 'url': Base API URL.
                - 'param_name': The query parameter key (e.g., 'q', 'nombre').
                - 'category': The normalized category for results from this API.
                - 'mapper': A function that maps raw API item to NormalizedResult.
                - 'additional_params': Optional dict of static parameters (e.g., {'status': 'all'}).
        """
        self.configs = configs

    async def search(self, query: str) -> List[NormalizedResult]:
        """
        Search across all configured GET APIs.
        """
        results = []
        
        async with aiohttp.ClientSession() as session:
            tasks = [self._fetch_from_config(session, config, query) for config in self.configs]
            # Use gather with return_exceptions=True to prevent one failing API from crashing all
            responses = await asyncio.gather(*tasks, return_exceptions=True)
            
            for response in responses:
                if isinstance(response, Exception):
                    logger.error(f"Provider request failed: {response}")
                    continue
                results.extend(response)
                
        return results

    async def _fetch_from_config(self, session: aiohttp.ClientSession, config: Dict[str, Any], query: str) -> List[NormalizedResult]:
        """
        Fetch and normalize data from a single API configuration.
        """
        url = config['url']
        param_name = config['param_name']
        category = config['category']
        mapper = config['mapper']
        additional_params = config.get('additional_params', {})
        is_html = config.get('is_html', False)
        
        params = {**additional_params, param_name: query}
        
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        }
        
        try:
            async with session.get(url, params=params, headers=headers, timeout=10) as response:
                if response.status != 200:
                    logger.warning(f"API {url} returned status {response.status} for query {query}")
                    return []
                
                if is_html:
                    text = await response.text()
                    # The mapper for HTML providers should return a list of NormalizedResult
                    results = mapper(text)
                    if isinstance(results, list):
                        return results
                    return []

                content_type = response.headers.get('Content-Type', '')
                if 'application/json' in content_type:
                    data = await response.json()
                else:
                    text = await response.text()
                    try:
                        import json
                        data = json.loads(text)
                    except json.JSONDecodeError:
                        logger.error(f"API {url} returned non-JSON content with type {content_type}")
                        return []
                
                items = self._extract_items(data)
                
                normalized_items = []
                for item in items:
                    def category_mapper(x):
                        res = mapper(x)
                        res['category'] = category
                        return res
                    
                    norm = self._normalize(item, category_mapper)
                    if norm:
                        normalized_items.append(norm)
                
                return normalized_items
                
        except asyncio.TimeoutError:
            logger.error(f"Timeout fetching from {url}")
        except aiohttp.ClientError as e:
            logger.error(f"Client error fetching from {url}: {e}")
        except Exception as e:
            logger.error(f"Unexpected error fetching from {url}: {e}")
            
        return []

    def _extract_items(self, data: Any) -> List[Any]:
        """
        Helper to extract a list of items from various API response formats.
        """
        if isinstance(data, list):
            return data
        if isinstance(data, dict):
            # Common keys for lists of results
            for key in ['people', 'results', 'data', 'items', 'hits']:
                if key in data and isinstance(data[key], list):
                    return data[key]
        return []

# --- Mapper Functions for Group 1 APIs ---

def map_terremoto_venezuela(item: Dict[str, Any]) -> NormalizedResult:
    """
    Mapper for https://api.terremotovenezuela.app/api/missing
    """
    return {
        "title": item.get("name", "Unknown Person"),
        "description": item.get("description") or "No description provided",
        "location": item.get("lastSeen", "Unknown Location"),
        "source_url": f"https://venezuelatebusca.com/missing/{item.get('id')}" if item.get('id') else "",
        "category": "Desaparecidos", # Overridden by provider config, but kept for type safety
        "metadata": {
            "id": item.get("id"),
            "age": item.get("age"),
            "photo_url": item.get("photoUrl"),
            "status": item.get("status"),
            "created_at": item.get("createdAt")
        }
    }

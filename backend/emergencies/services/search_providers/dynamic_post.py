import aiohttp
import asyncio
import logging
import json
from typing import List, Dict, Any, Callable, Union
from .base import BaseSearchProvider, NormalizedResult

logger = logging.getLogger(__name__)

class DynamicPostProvider(BaseSearchProvider):
    """
    Generic provider for APIs where search queries are passed via POST JSON payloads.
    """

    def __init__(self, configs: List[Dict[str, Any]]):
        """
        Initialize the provider with a list of configurations.
        
        Args:
            configs: List of dicts containing:
                - 'url': API endpoint.
                - 'payload_template': A dictionary or callable that returns a dict. 
                                     If it's a dict, keys/values are searched for '{query}' placeholder.
                - 'category': The normalized category for results from this API.
                - 'mapper': A function that maps raw API item to NormalizedResult.
        """
        self.configs = configs

    async def search(self, query: str) -> List[NormalizedResult]:
        """
        Search across all configured POST APIs.
        """
        results = []
        
        async with aiohttp.ClientSession() as session:
            tasks = [self._fetch_from_config(session, config, query) for config in self.configs]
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
        payload_template = config['payload_template']
        category = config['category']
        mapper = config['mapper']
        
        payload = self._prepare_payload(payload_template, query)
        
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        }
        # Add custom headers from config if present
        if 'headers' in config:
            headers.update(config['headers'])
        
        try:
            async with session.post(url, json=payload, headers=headers, timeout=10) as response:
                if response.status != 200:
                    logger.warning(f"API {url} returned status {response.status} for query {query}")
                    return []
                
                data = await response.json()
                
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

    def _prepare_payload(self, template: Union[Dict[str, Any], List[Any], Callable[[str], Any]], query: str) -> Any:
        """
        Prepare the JSON payload by replacing the {query} placeholder.
        """
        if callable(template):
            return template(query)
        
        if isinstance(template, dict):
            # Deep replace {query} in the dictionary
            return self._replace_query_in_dict(template, query)
        
        if isinstance(template, list):
            # Replace {query} in all strings within the list
            return [self._replace_query_in_dict(i, query) for i in template]
        
        raise ValueError("payload_template must be a dict, list, or a callable")

    def _replace_query_in_dict(self, data: Any, query: str) -> Any:
        """
        Recursively replace {query} placeholder in dictionaries and lists.
        """
        if isinstance(data, dict):
            return {k: self._replace_query_in_dict(v, query) for k, v in data.items()}
        elif isinstance(data, list):
            return [self._replace_query_in_dict(i, query) for i in data]
        elif isinstance(data, str):
            return data.replace("{query}", query)
        else:
            return data

    def _extract_items(self, data: Any) -> List[Any]:
        """
        Helper to extract a list of items from various API response formats.
        """
        if isinstance(data, list):
            return data
        if isinstance(data, dict):
            for key in ['people', 'results', 'data', 'items', 'hits']:
                if key in data and isinstance(data[key], list):
                    return data[key]
        return []

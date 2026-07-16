import asyncio
import logging
import aiohttp
from typing import List, Dict, Any, Callable, Optional
from django.core.cache import cache
from .base import BaseSearchProvider, NormalizedResult

logger = logging.getLogger(__name__)

class MassiveCacheProvider(BaseSearchProvider):
    """
    Provider for APIs that return a massive dataset. 
    Fetches the entire dataset once, caches it in Redis, and performs 
    in-memory filtering for search queries.
    """

    def __init__(self, source_id: str, url: Optional[str] = None, mapping_func: Optional[Callable[[Any], NormalizedResult]] = None):
        """
        Args:
            source_id (str): Unique identifier for the source (used for cache key).
            url (str, optional): URL to fetch the massive dataset from.
            mapping_func (Callable, optional): Function to normalize raw items into NormalizedResult.
        """
        self.source_id = source_id
        self.url = url
        self.mapping_func = mapping_func

    async def search(self, query: str) -> List[NormalizedResult]:
        """
        Search through the cached massive dataset.
        """
        cache_key = f"massive_cache_{self.source_id}"
        data = cache.get(cache_key)

        if data is None:
            logger.info(f"Cache miss for {self.source_id}. Fetching massive dataset...")
            data = await self.fetch_all()
            # Cache for 10 minutes (600 seconds)
            cache.set(cache_key, data, timeout=600)

        if not data:
            return []

        # In-memory case-insensitive filtering
        query_lower = query.lower()
        filtered_results = []

        for item in data:
            # Assume items are dicts. Check title and description.
            title = str(item.get('title', '')).lower()
            description = str(item.get('description', '')).lower()

            if query_lower in title or query_lower in description:
                # Normalize the result using the mapping function
                if self.mapping_func:
                    normalized = self._normalize(item, self.mapping_func)
                    if normalized:
                        filtered_results.append(normalized)
                else:
                    # If no mapping function, assume the item already follows NormalizedResult schema
                    filtered_results.append(item)

        return filtered_results

    async def fetch_all(self) -> List[Dict[str, Any]]:
        """
        Fetches the entire dataset from the configured URL.
        To be overridden by specific implementations if complex fetching is needed.
        """
        if not self.url:
            logger.error(f"No URL configured for MassiveCacheProvider {self.source_id}")
            return []

        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(self.url, timeout=30) as response:
                    response.raise_for_status()
                    data = await response.json()
                    
                    # Handle cases where the API wraps the list in a key like 'results' or 'items'
                    if isinstance(data, dict):
                        data = data.get('results') or data.get('items') or data.get('data') or []
                    
                    return data if isinstance(data, list) else []
        except Exception as e:
            logger.error(f"Error fetching massive dataset for {self.source_id} from {self.url}: {e}")
            return []

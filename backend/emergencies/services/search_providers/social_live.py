import asyncio
import logging
from typing import List, Dict, Any
from ..services.social_extractor import fetch_social_posts
from .base import BaseSearchProvider, NormalizedResult

logger = logging.getLogger(__name__)

class SocialMediaLiveProvider(BaseSearchProvider):
    """
    Provider that performs real-time searches on X, Instagram, and TikTok.
    """

    def __init__(self):
        self.category = "Social Media Live"

    async def search(self, query: str) -> List[NormalizedResult]:
        try:
            # fetch_social_posts is a synchronous function using 'requests', 
            # so we run it in a separate thread to avoid blocking the async loop.
            posts = await asyncio.to_thread(fetch_social_posts, [query])
            
            results = []
            for post in posts:
                results.append({
                    "title": f"{post['platform']} Post",
                    "description": post['text'],
                    "location": "Desconocida (Búsqueda en vivo)",
                    "source_url": post['url'],
                    "category": post['platform'],
                    "metadata": {
                        "platform": post['platform'],
                        "realtime": True
                    }
                })
            return results
        except Exception as e:
            logger.error(f"Real-time social search failed for query '{query}': {e}")
            return []

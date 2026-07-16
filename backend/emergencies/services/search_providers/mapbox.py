import logging
import aiohttp
from typing import List, Dict, Any, Optional
from .base import BaseSearchProvider, NormalizedResult

logger = logging.getLogger(__name__)

class MapboxProvider(BaseSearchProvider):
    """
    Provider that uses Mapbox Geocoding API to find locations and return 
    them as search results.
    """

    def __init__(self, token: str):
        self.token = token
        self.base_url = "https://api.mapbox.com/geocoding/v5/mapbox.places"

    async def search(self, query: str) -> List[NormalizedResult]:
        """
        Search for a location using Mapbox and return normalized results.
        """
        if not self.token:
            logger.error("Mapbox token is missing.")
            return []

        # Encode the query for the URL
        params = {
            "access_token": self.token,
            "limit": 5,
            "language": "es"
        }

        try:
            async with aiohttp.ClientSession() as session:
                # The query is part of the path in Mapbox API
                url = f"{self.base_url}/{query}.json"
                async with session.get(url, params=params, timeout=15) as response:
                    if response.status != 200:
                        logger.error(f"Mapbox API error: status {response.status}")
                        return []
                    
                    data = await response.json()
                    return self._normalize_features(data)
        except Exception as e:
            logger.error(f"Error searching Mapbox: {e}")
            return []

    def _normalize_features(self, data: Dict[str, Any]) -> List[NormalizedResult]:
        """
        Transforms Mapbox FeatureCollection to a list of NormalizedResults.
        """
        results = []
        features = data.get("features", [])
        
        for feature in features:
            # Extract coordinates from 'center' [lng, lat]
            center = feature.get("center", [])
            lng = center[0] if len(center) > 0 else None
            lat = center[1] if len(center) > 1 else None
            
            # Use place_name for title and location
            name = feature.get("place_name", "Unknown Location")
            
            # Create metadata for extra info
            metadata = {
                "coords": {"lng": lng, "lat": lat},
                "id": feature.get("id"),
                "type": feature.get("properties", {}).get("category", "place")
            }
            
            normalized: NormalizedResult = {
                "title": name,
                "description": f"Location found via Mapbox: {name}",
                "location": name,
                "source_url": f"https://www.mapbox.com/mapbox-gl-js/example/geocoding/",
                "category": "Ubicaciones",
                "metadata": metadata
            }
            results.append(normalized)
            
        return results

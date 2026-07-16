import aiohttp
import logging
from typing import List, Dict, Any, Optional
from .base import BaseSearchProvider, NormalizedResult

logger = logging.getLogger(__name__)

class SupabaseSearchProvider(BaseSearchProvider):
    """
    Provider for Supabase REST API using 'ilike' for text search.
    """

    def __init__(self, api_key: str, project_url: str, table: str, column: str, category: str, result_type: str = 'patient'):
        """
        Args:
            api_key (str): Supabase API Key.
            project_url (str): The base project URL (e.g., https://xyz.supabase.co).
            table (str): Table name to search in.
            column (str): Column name to apply the 'ilike' filter on.
            category (str): Normalized category for results from this table.
            result_type (str): The type of result (e.g., 'patient', 'pet', 'location').
        """
        self.api_key = api_key
        self.project_url = project_url.rstrip('/')
        self.table = table
        self.column = column
        self.category = category
        self.result_type = result_type

    async def search(self, query: str) -> List[NormalizedResult]:
        """
        Search using Supabase's PostgREST 'ilike' filter.
        """
        if not self.api_key:
            logger.error("Supabase API key is missing.")
            return []

        # Supabase 'ilike' filter syntax: column=ilike.*query*
        params = {
            f"{self.column}=ilike.*{query}*": "",
            "select": "*"
        }
        
        headers = {
            "apikey": self.api_key,
            "Authorization": f"Bearer {self.api_key}",
            "Accept": "application/json"
        }

        try:
            async with aiohttp.ClientSession() as session:
                url = f"{self.project_url}/rest/v1/{self.table}"
                async with session.get(url, params=params, headers=headers, timeout=15) as response:
                    if response.status != 200:
                        logger.error(f"Supabase API error: status {response.status} for table {self.table} at {url}")
                        return []
                    
                    data = await response.json()
                    return self._normalize_results(data)
        except Exception as e:
            logger.error(f"Error searching Supabase table {self.table}: {e}")
            return []

    def _normalize_results(self, data: List[Dict[str, Any]]) -> List[NormalizedResult]:
        """
        Simple normalization: uses a generic mapper since table schemas vary.
        """
        results = []
        if not isinstance(data, list):
            return []
            
        for item in data:
            # Try to find something that looks like a title or name
            title = item.get("name") or item.get("title") or item.get("description") or "Sin título"
            
            # Try to find a description
            desc = item.get("description") or item.get("info") or "Sin descripción"
            
            normalized: NormalizedResult = {
                "title": str(title),
                "description": str(desc),
                "location": item.get("address") or item.get("location") or "Desconocida",
                "source_url": f"supabase://{self.table}/{item.get('id', '')}",
                "category": self.category,
                "metadata": item
            }
            results.append(normalized)
            
        return results

import pytest
import asyncio
from emergencies.services.search_providers.base import BaseSearchProvider, NormalizedResult

class MockProvider(BaseSearchProvider):
    async def search(self, query: str):
        # Mock raw data
        raw_data = [{"name": "Test Site", "desc": "Test Description", "loc": "Caracas", "url": "http://test.com", "cat": "Otros"}]
        
        def mapping(item):
            return {
                "title": item["name"],
                "description": item["desc"],
                "location": item["loc"],
                "source_url": item["url"],
                "category": item["cat"],
                "metadata": {"raw_id": 123}
            }
        
        results = []
        for item in raw_data:
            normalized = self._normalize(item, mapping)
            if normalized:
                results.append(normalized)
        return results

@pytest.mark.asyncio
async def test_base_provider_normalization():
    provider = MockProvider()
    results = await provider.search("test")
    
    assert len(results) == 1
    assert results[0]["title"] == "Test Site"
    assert results[0]["category"] == "Otros"
    assert results[0]["metadata"]["raw_id"] == 123

@pytest.mark.asyncio
async def test_normalization_failure():
    class FailingProvider(BaseSearchProvider):
        async def search(self, query: str):
            raw_data = {"wrong": "format"}
            def mapping(item):
                return {
                    "title": item["name"], # This will fail
                    "description": item["desc"],
                    "location": item["loc"],
                    "source_url": item["url"],
                    "category": item["cat"],
                    "metadata": {}
                }
            return [self._normalize(raw_data, mapping)] if self._normalize(raw_data, mapping) else []

    provider = FailingProvider()
    results = await provider.search("test")
    assert len(results) == 0

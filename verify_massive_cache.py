import asyncio
from unittest.mock import patch, MagicMock
from typing import List, Dict, Any

# Mocking Django's cache since we are running outside the full Django environment
class MockCache:
    def __init__(self):
        self.store = {}
    def get(self, key):
        return self.store.get(key)
    def set(self, key, value, timeout=None):
        self.store[key] = value
    def clear(self):
        self.store = {}

# Inject the mock cache into the module we are testing
import backend.emergencies.services.search_providers.massive_cache as mc_module
mc_module.cache = MockCache()
cache = mc_module.cache

from backend.emergencies.services.search_providers.massive_cache import MassiveCacheProvider

async def test_massive_cache_miss_and_fetch():
    """
    Test that MassiveCacheProvider fetches data from API on cache miss,
    caches it, and filters it.
    """
    mock_data = [
        {"title": "Centro A", "description": "Help A", "location": "City A", "url": "urlA", "category": "Acopio"},
        {"title": "Centro B", "description": "Help B", "location": "City B", "url": "urlB", "category": "Acopio"},
    ]
    
    with patch.object(MassiveCacheProvider, 'fetch_all', new_callable=MagicMock) as mock_fetch:
        # Setup the mock to return a future that resolves to mock_data
        mock_fetch.return_value = asyncio.Future()
        mock_fetch.return_value.set_result(mock_data)
        
        provider = MassiveCacheProvider(source_id="test_source")
        results = await provider.search("Centro A")
        
        assert len(results) == 1
        assert results[0]['title'] == "Centro A"
        assert cache.get(f"massive_cache_{provider.source_id}") == mock_data

async def test_massive_cache_hit():
    """
    Test that MassiveCacheProvider returns cached data without calling the API.
    """
    source_id = "test_source_hit"
    mock_data = [
        {"title": "Centro A", "description": "Help A", "location": "City A", "url": "urlA", "category": "Acopio"},
    ]
    cache.set(f"massive_cache_{source_id}", mock_data)
    
    with patch.object(MassiveCacheProvider, 'fetch_all', new_callable=MagicMock) as mock_fetch:
        provider = MassiveCacheProvider(source_id=source_id)
        results = await provider.search("Centro A")
        
        mock_fetch.assert_not_called()
        assert len(results) == 1
        assert results[0]['title'] == "Centro A"

async def test_massive_cache_case_insensitive_filtering():
    """
    Test that filtering is case-insensitive across title and description.
    """
    mock_data = [
        {"title": "CENTRO DE AYUDA", "description": "Ayuda Urgente", "location": "City A", "url": "urlA", "category": "Acopio"},
        {"title": "Other", "description": "NOT MATCH", "location": "City B", "url": "urlB", "category": "Acopio"},
    ]
    cache.set("massive_cache_case_test", mock_data)
    
    provider = MassiveCacheProvider(source_id="case_test")
    results = await provider.search("centro")
    
    assert len(results) == 1
    assert results[0]['title'] == "CENTRO DE AYUDA"

if __name__ == "__main__":
    async def run_tests():
        cache.clear()
        print("Running MassiveCacheProvider tests...")
        try:
            await test_massive_cache_miss_and_fetch()
            print("✓ test_massive_cache_miss_and_fetch passed")
        except Exception as e:
            print(f"✗ test_massive_cache_miss_and_fetch failed: {e}")
            import traceback
            traceback.print_exc()
            
        try:
            cache.clear()
            await test_massive_cache_hit()
            print("✓ test_massive_cache_hit passed")
        except Exception as e:
            print(f"✗ test_massive_cache_hit failed: {e}")
            import traceback
            traceback.print_exc()

        try:
            cache.clear()
            await test_massive_cache_case_insensitive_filtering()
            print("✓ test_massive_cache_case_insensitive_filtering passed")
        except Exception as e:
            print(f"✗ test_massive_cache_case_insensitive_filtering failed: {e}")
            import traceback
            traceback.print_exc()

    asyncio.run(run_tests())

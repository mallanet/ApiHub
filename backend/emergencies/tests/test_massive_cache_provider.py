import pytest
from unittest.mock import patch, MagicMock
from django.core.cache import cache
from emergencies.services.search_providers.massive_cache import MassiveCacheProvider

@pytest.fixture(autouse=True)
def clear_cache():
    cache.clear()
    yield
    cache.clear()

@pytest.mark.asyncio
async def test_massive_cache_miss_and_fetch():
    """
    Test that MassiveCacheProvider fetches data from API on cache miss,
    caches it, and filters it.
    """
    # Mock config and data
    mock_data = [
        {"title": "Centro A", "description": "Help A", "location": "City A", "url": "urlA", "cat": "Acopio"},
        {"title": "Centro B", "description": "Help B", "location": "City B", "url": "urlB", "cat": "Acopio"},
    ]
    
    # We mock the 'fetch_all' method of the provider since the actual API call 
    # depends on the specific implementation of the massive fetch.
    with patch.object(MassiveCacheProvider, 'fetch_all', return_value=mock_data) as mock_fetch:
        provider = MassiveCacheProvider(source_id="test_source")
        
        # Search for "Centro A"
        results = await provider.search("Centro A")
        
        # Verify API was called
        mock_fetch.assert_called_once()
        
        # Verify results are filtered
        assert len(results) == 1
        assert results[0]['title'] == "Centro A"
        
        # Verify it's now in cache
        assert cache.get(f"massive_cache_{provider.source_id}") == mock_data

@pytest.mark.asyncio
async def test_massive_cache_hit():
    """
    Test that MassiveCacheProvider returns cached data without calling the API.
    """
    source_id = "test_source_hit"
    mock_data = [
        {"title": "Centro A", "description": "Help A", "location": "City A", "url": "urlA", "cat": "Acopio"},
    ]
    cache.set(f"massive_cache_{source_id}", mock_data)
    
    with patch.object(MassiveCacheProvider, 'fetch_all') as mock_fetch:
        provider = MassiveCacheProvider(source_id=source_id)
        
        results = await provider.search("Centro A")
        
        # Verify API was NOT called
        mock_fetch.assert_not_called()
        
        # Verify results
        assert len(results) == 1
        assert results[0]['title'] == "Centro A"

@pytest.mark.asyncio
async def test_massive_cache_case_insensitive_filtering():
    """
    Test that filtering is case-insensitive across title and description.
    """
    mock_data = [
        {"title": "CENTRO DE AYUDA", "description": "Ayuda Urgente", "location": "City A", "url": "urlA", "cat": "Acopio"},
        {"title": "Other", "description": "NOT MATCH", "location": "City B", "url": "urlB", "cat": "Acopio"},
    ]
    cache.set("massive_cache_case_test", mock_data)
    
    provider = MassiveCacheProvider(source_id="case_test")
    
    # Search for "centro" (lowercase)
    results = await provider.search("centro")
    
    assert len(results) == 1
    assert results[0]['title'] == "CENTRO DE AYUDA"

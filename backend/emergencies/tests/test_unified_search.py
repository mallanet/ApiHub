import pytest
import asyncio
from unittest.mock import patch, MagicMock, AsyncMock
from emergencies.services.unified_search import UnifiedSearchService

@pytest.mark.asyncio
async def test_unified_search_aggregation():
    """
    Test that UnifiedSearchService aggregates results from multiple providers
    and handles exceptions gracefully.
    """
    # Mock providers to return specific data
    mock_res1 = [{"title": "Result 1", "description": "Desc 1", "location": "Loc 1", "source_url": "url1", "category": "Cat 1", "metadata": {}}]
    mock_res2 = [{"title": "Result 2", "description": "Desc 2", "location": "Loc 2", "source_url": "url2", "category": "Cat 2", "metadata": {}}]
    
    with patch('emergencies.services.search_providers.dynamic_get.DynamicGetProvider.search', new_callable=AsyncMock) as mock_get, 
         patch('emergencies.services.search_providers.dynamic_post.DynamicPostProvider.search', new_callable=AsyncMock) as mock_post, 
         patch('emergencies.services.search_providers.supabase.SupabaseSearchProvider.search', new_callable=AsyncMock) as mock_supabase, 
         patch('emergencies.services.search_providers.massive_cache.MassiveCacheProvider.search', new_callable=AsyncMock) as mock_cache, 
         patch('emergencies.services.search_providers.mapbox.MapboxProvider.search', new_callable=AsyncMock) as mock_mapbox:
        
        # Setup mocks
        mock_get.return_value = mock_res1
        mock_post.return_value = mock_res2
        mock_supabase.side_effect = Exception("Supabase timeout")
        mock_cache.return_value = []
        mock_mapbox.return_value = []
        
        service = UnifiedSearchService()
        response = await service.search("test query")
        
        # Verify results are aggregated
        assert len(response['results']) == 2
        assert response['results'][0]['title'] == "Result 1"
        assert response['results'][1]['title'] == "Result 2"
        
        # Verify total and providers count
        assert response['total'] == 2
        assert response['providers_queried'] == 2
        
        # Verify the exception was handled and didn't crash the service
        assert response['query'] == "test query"

@pytest.mark.asyncio
async def test_unified_search_empty_query():
    """
    Test that searching for an empty query returns an empty response immediately.
    """
    service = UnifiedSearchService()
    response = await service.search("")
    
    assert response['results'] == []
    assert response['total'] == 0
    assert response['providers_queried'] == 0

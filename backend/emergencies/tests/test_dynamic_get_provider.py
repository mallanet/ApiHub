import pytest
import asyncio
from aiohttp import ClientSession
from unittest.mock import MagicMock, AsyncMock, patch
from emergencies.services.search_providers.dynamic_get import DynamicGetProvider, map_terremoto_venezuela

@pytest.fixture
def mock_config():
    return [{
        'url': 'https://api.test.com/search',
        'param_name': 'q',
        'category': 'Otros',
        'mapper': lambda x: {
            'title': x.get('name'),
            'description': x.get('desc'),
            'location': x.get('loc'),
            'source_url': x.get('url'),
            'category': 'Otros',
            'metadata': {}
        },
        'additional_params': {'status': 'active'}
    }]

@pytest.mark.asyncio
async def test_dynamic_get_provider_request_params(mock_config):
    provider = DynamicGetProvider(mock_config)
    
    with patch('aiohttp.ClientSession.get') as mock_get:
        # Mock the async context manager
        mock_response = AsyncMock()
        mock_response.status = 200
        mock_response.json = AsyncMock(return_value={'results': [{'name': 'Test', 'desc': 'Desc', 'loc': 'Loc', 'url': 'Url'}]})
        mock_get.return_value.__aenter__.return_value = mock_response
        
        await provider.search("query_term")
        
        # Verify the URL and params
        args, kwargs = mock_get.call_args
        assert args[0] == 'https://api.test.com/search'
        assert kwargs['params'] == {'status': 'active', 'q': 'query_term'}

@pytest.mark.asyncio
async def test_dynamic_get_provider_normalization(mock_config):
    provider = DynamicGetProvider(mock_config)
    
    with patch('aiohttp.ClientSession.get') as mock_get:
        mock_response = AsyncMock()
        mock_response.status = 200
        mock_response.json = AsyncMock(return_value={'results': [
            {'name': 'Item 1', 'desc': 'Desc 1', 'loc': 'Loc 1', 'url': 'Url 1'},
            {'name': 'Item 2', 'desc': 'Desc 2', 'loc': 'Loc 2', 'url': 'Url 2'},
        ]})
        mock_get.return_value.__aenter__.return_value = mock_response
        
        results = await provider.search("test")
        
        assert len(results) == 2
        assert results[0]['title'] == 'Item 1'
        assert results[0]['category'] == 'Otros'
        assert results[1]['title'] == 'Item 2'

@pytest.mark.asyncio
async def test_dynamic_get_provider_error_handling(mock_config):
    provider = DynamicGetProvider(mock_config)
    
    with patch('aiohttp.ClientSession.get') as mock_get:
        # Mock a 404 error
        mock_response = AsyncMock()
        mock_response.status = 404
        mock_get.return_value.__aenter__.return_value = mock_response
        
        results = await provider.search("test")
        assert len(results) == 0

@pytest.mark.asyncio
async def test_terremoto_venezuela_mapper():
    item = {
        "id": "123",
        "name": "John Doe",
        "description": "Lost person",
        "lastSeen": "Caracas",
        "photoUrl": "http://photo.jpg",
        "status": "active",
        "createdAt": 123456789
    }
    result = map_terremoto_venezuela(item)
    
    assert result['title'] == "John Doe"
    assert result['description'] == "Lost person"
    assert result['location'] == "Caracas"
    assert "123" in result['source_url']
    assert result['metadata']['id'] == "123"
    assert result['metadata']['photo_url'] == "http://photo.jpg"

@pytest.mark.asyncio
async def test_dynamic_get_integration_terremoto():
    # Real integration test with Terremoto Venezuela API
    config = [{
        'url': 'https://api.terremotovenezuela.app/api/missing',
        'param_name': 'q',
        'category': 'Desaparecidos',
        'mapper': map_terremoto_venezuela,
        'additional_params': {'status': 'all', 'pageSize': 5}
    }]
    provider = DynamicGetProvider(config)
    
    # Search for a common name to ensure results
    results = await provider.search("Pedro")
    
    # We don't assert the exact number of results as the API changes,
    # but we check if we got some results and they are normalized.
    if len(results) > 0:
        assert results[0]['category'] == 'Desaparecidos'
        assert 'title' in results[0]
        assert 'location' in results[0]
    else:
        # If no results for "Pedro", the test still passes as long as it doesn't crash
        # but in a real scenario we'd prefer it to return something.
        pytest.skip("No results found for query 'Pedro' in Terremoto Venezuela API")

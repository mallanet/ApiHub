import requests
import logging
from typing import List, Dict
from django.conf import settings

logger = logging.getLogger(__name__)

def fetch_social_posts(keywords: List[str]) -> List[Dict]:
    """
    Fetches emergency-related posts from X, TikTok, and Instagram using RapidAPI.
    Returns a list of dictionaries: [{'text': str, 'url': str, 'platform': str}, ...]
    """
    api_key = getattr(settings, 'RAPIDAPI_KEY', None)
    
    if not api_key:
        logger.info("No RapidAPI key found. Using mock social extractor.")
        return _mock_fetch_posts(keywords)

    all_posts = []
    
    # Configuration for different platform scrapers on RapidAPI
    platforms = {
        'X': {
            'url': 'https://twitter-api45.p.rapidapi.com/search.php',
            'host': 'twitter-api45.p.rapidapi.com',
            'method': 'GET',
            'params': {'query': ' '.join(keywords), 'search_type': 'Latest'}
        },
        'Instagram': {
            'url': 'https://instagram-media-api.p.rapidapi.com/search/top',
            'host': 'instagram-media-api.p.rapidapi.com',
            'method': 'POST',
            'body': {'keyword': ' '.join(keywords), 'proxy': ''}
        },
        'TikTok': {
            'url': 'https://tiktok-api23.p.rapidapi.com/api/live/stream',
            'host': 'tiktok-api23.p.rapidapi.com',
            'method': 'GET',
            'params': {'related_live_tag': ' '.join(keywords), 'load_more': 'true'}
        }
    }

    for platform, config in platforms.items():
        try:
            headers = {
                "X-RapidAPI-Key": api_key,
                "X-RapidAPI-Host": config['host'],
                "Content-Type": "application/json"
            }

            if config['method'] == 'POST':
                response = requests.post(
                    config['url'], 
                    headers=headers, 
                    json=config['body'], 
                    timeout=15
                )
            else:
                response = requests.get(
                    config['url'], 
                    headers=headers, 
                    params=config['params'], 
                    timeout=15
                )

            response.raise_for_status()
            data = response.json()

            # Normalized extraction based on typical RapidAPI scraper responses
            posts = _parse_platform_data(platform, data)
            all_posts.extend(posts)
        except Exception as e:
            logger.error(f"Error fetching posts from {platform}: {e}")
            continue

    return all_posts

def fetch_account_updates(accounts: List[str]) -> List[Dict]:
    """
    Fetches latest updates from a specific set of high-priority X accounts.
    """
    api_key = getattr(settings, 'RAPIDAPI_KEY', None)
    if not api_key:
        logger.info("No RapidAPI key found. Using mock social extractor for account updates.")
        return []

    all_posts = []
    config = {
        'url': 'https://twitter-api45.p.rapidapi.com/replies.php',
        'host': 'twitter-api45.p.rapidapi.com',
        'method': 'GET'
    }

    for account in accounts:
        try:
            headers = {
                "X-RapidAPI-Key": api_key,
                "X-RapidAPI-Host": config['host'],
                "Content-Type": "application/json"
            }
            params = {'screenname': account}
            
            response = requests.get(config['url'], headers=headers, params=params, timeout=15)
            response.raise_for_status()
            data = response.json()
            
            posts = _parse_platform_data('X', data)
            all_posts.extend(posts)
        except Exception as e:
            logger.error(f"Error fetching updates from account {account}: {e}")
            continue

    return all_posts

def _parse_platform_data(platform: str, data: Dict) -> List[Dict]:
    """
    Parses raw JSON response from RapidAPI scrapers into a normalized format.
    """
    parsed_posts = []
    
    # Handle X/Twitter specifically because it uses 'timeline'
    if platform == 'X':
        items = data.get('timeline', [])
        for item in items:
            try:
                text = item.get('text', '')
                # Construct URL if not present (typical for some X scrapers)
                tweet_id = item.get('tweet_id')
                url = f"https://x.com/i/web/status/{tweet_id}" if tweet_id else item.get('url', '')
                
                if text:
                    parsed_posts.append({
                        'text': text,
                        'url': url,
                        'platform': 'X'
                    })
            except Exception:
                continue
        return parsed_posts

    # Generic parsing for other platforms
    items = data.get('items') or data.get('data') or data.get('results') or []
    for item in items:
        try:
            text = item.get('text') or item.get('caption') or item.get('description', '')
            url = item.get('url') or item.get('permalink') or item.get('link', '')
            if text and url:
                parsed_posts.append({
                    'text': text,
                    'url': url,
                    'platform': platform
                })
        except Exception:
            continue
            
    return parsed_posts

def _mock_fetch_posts(keywords: List[str]) -> List[Dict]:
    """
    Simulates social media extraction for testing and development.
    """
    # Safely get keywords or use defaults
    k1 = keywords[0] if len(keywords) > 0 else "acopio"
    k2 = keywords[1] if len(keywords) > 1 else "terremoto"
    k3 = keywords[2] if len(keywords) > 2 else "la guaira"
    
    mock_data = [
        {
            'text': f"Centro de acopio activo en La Guaira para {k1}! Necesitamos mantas.",
            'url': "https://x.com/user1/status/123",
            'platform': 'X'
        },
        {
            'text': f"Video de los daños por el {k2} en la costa. Ayuda urgente.",
            'url': "https://tiktok.com/@user2/video/456",
            'platform': 'TikTok'
        },
        {
            'text': f"Información actualizada sobre {k3} y rutas de acceso.",
            'url': "https://instagram.com/p/789",
            'platform': 'Instagram'
        }
    ]
    return mock_data

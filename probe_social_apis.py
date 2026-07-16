import requests
import json
import os

def probe_api(name, config, api_key):
    print(f"--- Probing {name} ---")
    headers = {
        "X-RapidAPI-Key": api_key,
        "X-RapidAPI-Host": config['host'],
        "Content-Type": "application/json"
    }
    
    try:
        if config['method'] == 'POST':
            response = requests.post(
                config['url'], 
                headers=headers, 
                json=config.get('body'), 
                timeout=15
            )
        else:
            response = requests.get(
                config['url'], 
                headers=headers, 
                params=config.get('params'), 
                timeout=15
            )
        
        print(f"Status Code: {response.status_code}")
        
        try:
            data = response.json()
            print("Response Body (snippet):")
            print(json.dumps(data, indent=2)[:1000] + ("..." if len(str(data)) > 1000 else ""))
        except Exception as e:
            print(f"Could not parse JSON: {e}")
            print(f"Raw Response: {response.text[:500]}")
            
    except Exception as e:
        print(f"Request failed: {e}")
    print("\n")

def main():
    # Load API key from .env manually for the probe script
    api_key = None
    if os.path.exists('.env'):
        with open('.env', 'r') as f:
            for line in f:
                if line.startswith('RAPIDAPI_KEY='):
                    api_key = line.split('=')[1].strip()
    
    if not api_key:
        print("Error: RAPIDAPI_KEY not found in .env")
        return

    keywords = ["venezuela", "emergencia"]
    query_str = ' '.join(keywords)

    platforms = {
        'X': {
            'url': 'https://twitter-api45.p.rapidapi.com/search.php',
            'host': 'twitter-api45.p.rapidapi.com',
            'method': 'GET',
            'params': {'query': query_str, 'search_type': 'Latest'} # Using Latest as per new spec
        },
        'X_Account': {
            'url': 'https://twitter-api45.p.rapidapi.com/replies.php',
            'host': 'twitter-api45.p.rapidapi.com',
            'method': 'GET',
            'params': {'screenname': 'EscXdios'}
        },
        'Instagram': {
            'url': 'https://instagram-media-api.p.rapidapi.com/search/top',
            'host': 'instagram-media-api.p.rapidapi.com',
            'method': 'POST',
            'body': {'keyword': query_str, 'proxy': ''}
        },
        'TikTok': {
            'url': 'https://tiktok-api23.p.rapidapi.com/api/live/stream',
            'host': 'tiktok-api23.p.rapidapi.com',
            'method': 'GET',
            'params': {'related_live_tag': query_str, 'load_more': 'true'}
        }
    }

    for name, config in platforms.items():
        probe_api(name, config, api_key)

if __name__ == "__main__":
    main()

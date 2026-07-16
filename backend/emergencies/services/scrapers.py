import requests
import json
import re
from bs4 import BeautifulSoup
from django.contrib.gis.geos import Point
from ..models import Persona, Incidente, CentroAcopio
from .social_extractor import fetch_social_posts
from .cognitive_processor import process_post
from .geocoder import get_coordinates

class EmergencyScraper:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({'User-Agent': 'VeEarth-Emergency-Bot/1.0'})

    def scrape_desaparecidos(self, url):
        try:
            response = self.session.get(url, timeout=10)
            soup = BeautifulSoup(response.text, 'html.parser')
            cards = soup.find_all('div', class_='person-card')
            for card in cards:
                nombre = card.find('h3').text.strip()
                estado = 'desaparecido'
                fuente = url
                coords_div = card.find('span', class_='coords')
                point = None
                if coords_div:
                    lng, lat = map(float, coords_div.text.split(','))
                    point = Point(lng, lat)

                Persona.objects.update_or_create(
                    nombre_completo=nombre,
                    defaults={'estado': estado, 'ubicacion_actual': point, 'fuente_datos': fuente}
                )
        except Exception as e:
            print(f"Error scraping {url}: {e}")

    def consume_rest_api(self, api_url):
        try:
            response = self.session.get(api_url, timeout=10)
            response.raise_for_status()
            data = response.json()
            for item in data.get('results', []):
                Persona.objects.update_or_create(
                    nombre_completo=item.get('name', 'Desconocido'),
                    defaults={
                        'estado': item.get('status', 'desconocido'),
                        'ubicacion_actual': Point(item.get('lng', 0), item.get('lat', 0)) if 'lng' in item and 'lat' in item else None,
                        'fuente_datos': api_url
                    }
                )
        except Exception as e:
            print(f"Error consuming API {api_url}: {e}")

    def consume_paginated_api(self, base_url):
        page = 1
        limit = 100
        while True:
            try:
                params = {'page': page, 'limit': limit}
                response = self.session.get(base_url, params=params, timeout=10)
                response.raise_for_status()
                data = response.json()
                results = data.get('results', [])

                if not results:
                    break

                for item in results:
                    Persona.objects.update_or_create(
                        nombre_completo=item.get('name', 'Desconocido'),
                        defaults={
                            'estado': item.get('status', 'desconocido'),
                            'ubicacion_actual': Point(item.get('lng', 0), item.get('lat', 0)) if 'lng' in item and 'lat' in item else None,
                            'fuente_datos': base_url
                        }
                    )
                page += 1
            except Exception as e:
                print(f"Error consuming paginated API {base_url} page {page}: {e}")
                break

    def consume_ayuda_persons(self, url):
        try:
            response = self.session.get(url, timeout=20)
            response.raise_for_status()
            data = response.json()
            # If it's a list, iterate. If it's an object with 'results', use that.
            items = data if isinstance(data, list) else data.get('results', [])
            for item in items:
                full_name = f"{item.get('nombre', '')} {item.get('apellido', '')}".strip() or "Desconocido"
                status = item.get('status', 'desaparecido').lower()
                # Map status to model choices
                if 'localizado' in status:
                    mapped_status = 'localizado'
                elif 'hospital' in status:
                    mapped_status = 'en_hospital'
                else:
                    mapped_status = 'desaparecido'

                Persona.objects.update_or_create(
                    nombre_completo=full_name,
                    defaults={
                        'estado': mapped_status,
                        'fuente_datos': url
                    }
                )
        except Exception as e:
            print(f"Error consuming ayuda persons API {url}: {e}")

    def consume_ayuda_hospitals(self, url):
        try:
            response = self.session.get(url, timeout=20)
            response.raise_for_status()
            data = response.json()
            items = data.get('items', [])
            for item in items:
                full_name = item.get('nombre', 'Desconocido')
                Persona.objects.update_or_create(
                    nombre_completo=full_name,
                    defaults={
                        'estado': 'en_hospital',
                        'fuente_datos': url
                    }
                )
        except Exception as e:
            print(f"Error consuming ayuda hospitals API {url}: {e}")

    def consume_ayuda_centers(self, url):
        try:
            response = self.session.get(url, timeout=20)
            response.raise_for_status()
            data = response.json()
            items = data if isinstance(data, list) else data.get('results', [])
            for item in items:
                coords_data = item.get('coords')
                point = None
                if coords_data and isinstance(coords_data, dict):
                    # Assuming coords has lat/lng
                    lat = coords_data.get('lat')
                    lng = coords_data.get('lng')
                    if lat and lng:
                        point = Point(float(lng), float(lat))

                CentroAcopio.objects.update_or_create(
                    nombre=item.get('name', 'Centro Desconocido'),
                    defaults={
                        'coordenadas': point,
                        'necesidades_actuales': item.get('needsText', 'Sin información'),
                    }
                )
        except Exception as e:
            print(f"Error consuming ayuda centers API {url}: {e}")

    def consume_ayuda_buildings(self, url):
        try:
            response = self.session.get(url, timeout=20)
            response.raise_for_status()
            data = response.json()
            buildings = data.get('edificios', [])
            for b in buildings:
                lat = b.get('lat')
                lng = b.get('lng')
                point = Point(float(lng), float(lat)) if lat and lng else None
                
                Incidente.objects.update_or_create(
                    tipo="Edificio Dañado",
                    coordenadas=point,
                    defaults={
                        'descripcion': f"Edificio: {b.get('name')}. Daño: {b.get('damage')}. Notas: {b.get('notes', '')}",
                        'nivel_urgencia': 'Alta' if b.get('damage') == 'total' else 'Media'
                    }
                )
        except Exception as e:
            print(f"Error consuming ayuda buildings API {url}: {e}")

    def consume_info_js_centers(self, url):
        try:
            response = self.session.get(url, timeout=20)
            response.raise_for_status()
            text = response.text
            
            # The JS file contains a variable declaration: var e={...};
            # It uses backticks for strings and unquoted keys, which is not valid JSON.
            match = re.search(r'var e=({.*?});', text, re.DOTALL)
            if not match:
                print(f"Could not find JSON object in {url}")
                return
            
            json_like_text = match.group(1)
            
            # 1. Replace backticks with double quotes
            json_text = json_like_text.replace('`', '"')
            
            # 2. Quote unquoted keys: find words followed by a colon and wrap them in quotes
            # This looks for alphanumeric strings at the start of a key-value pair
            json_text = re.sub(r'([{,]\s*)([a-zA-Z_][a-zA-Z0-9_]*)\s*:', r'\1"\2":', json_text)
            
            # 3. Handle trailing commas
            json_text = re.sub(r',\s*([\]}])', r'\1', json_text)
            
            data = json.loads(json_text)
            centers_data = data.get('centros_acopio', [])
            for state_group in centers_data:
                for center in state_group.get('centros', []):
                    CentroAcopio.objects.update_or_create(
                        nombre=center.get('nombre', 'Centro Desconocido'),
                        defaults={
                            'coordenadas': None, # JS file doesn't seem to have coords
                            'necesidades_actuales': f"Acepta: {', '.join(center.get('acepta', []))}. Necesitan: {', '.join(center.get('necesitan', []))}",
                        }
                    )
        except Exception as e:
            print(f"Error consuming info js centers {url}: {e}")

    def consume_supabase_missing_persons(self, url, api_key):
        try:
            # Matching the exact working script: 'apikey' and 'Accept' headers
            headers = {
                'apikey': api_key,
                'Accept': 'application/json',
            }
            response = self.session.get(url, headers=headers, timeout=20)
            response.raise_for_status()
            data = response.json()
            for item in data:
                full_name = item.get('name', 'Desconocido')
                status = item.get('status', 'desaparecido').lower()
                
                mapped_status = 'desaparecido'
                if 'localizado' in status:
                    mapped_status = 'localizado'
                elif 'hospital' in status:
                    mapped_status = 'en_hospital'

                point = None
                lat = item.get('lat')
                lng = item.get('lng')
                if lat and lng:
                    point = Point(float(lng), float(lat))

                Persona.objects.update_or_create(
                    nombre_completo=full_name,
                    defaults={
                        'estado': mapped_status,
                        'ubicacion_actual': point,
                        'fuente_datos': url
                    }
                )
        except Exception as e:
            print(f"Error consuming Supabase missing persons API {url}: {e}")

    def consume_supabase_reports(self, url, api_key):
        try:
            # Matching the exact working script: 'apikey' and 'Accept' headers
            headers = {
                'apikey': api_key,
                'Accept': 'application/json',
            }
            response = self.session.get(url, headers=headers, timeout=20)
            response.raise_for_status()
            data = response.json()
            for item in data:
                tipo = (item.get('kind') or 'Reporte').capitalize()
                # Use 'or' instead of .get(key, default) because .get returns None if the key exists but is null
                desc = item.get('description') or 'Sin descripción'
                
                point = None
                lat = item.get('lat')
                lng = item.get('lng')
                if lat and lng:
                    point = Point(float(lng), float(lat))

                Incidente.objects.update_or_create(
                    tipo=tipo,
                    coordenadas=point,
                    defaults={
                        'descripcion': desc,
                        'nivel_urgencia': 'Media'
                    }
                )
        except Exception as e:
            print(f"Error consuming Supabase reports API {url}: {e}")

def run_social_pipeline():
    """
    Pipeline to extract, process, geocode and save social media emergency data.
    Integrates both keyword-based search and high-priority account monitoring.
    """
    from .social_extractor import fetch_social_posts, fetch_account_updates

    # 1. Define sources
    keywords = ["acopio", "terremoto", "la guaira"]
    priority_accounts = [
        "EscXdios", "theheiressbitch", "weplash", "metaverce", 
        "micheeeelle13", "ssstormzzz", "iamnotkimm"
    ]

    print(f"🚀 Starting Social Media Pipeline...")
    
    # 2. Extraction
    all_posts = []
    
    # Keyword search
    try:
        print(f"🔍 Searching keywords: {keywords}...")
        posts = fetch_social_posts(keywords)
        print(f"✅ Found {len(posts)} posts via keyword search.")
        all_posts.extend(posts)
    except Exception as e:
        print(f"❌ Error in general social extraction: {e}")
        
    # Account monitoring
    try:
        print(f"📡 Monitoring {len(priority_accounts)} priority accounts...")
        account_posts = fetch_account_updates(priority_accounts)
        print(f"✅ Found {len(account_posts)} posts via account monitoring.")
        all_posts.extend(account_posts)
    except Exception as e:
        print(f"❌ Error in account monitoring extraction: {e}")
    
    print(f"📦 Total posts to process: {len(all_posts)}")
    
    # 3. Processing and Persistence
    count_saved = 0
    for post in all_posts:
        try:
            # Cognitive Processing (IA)
            analysis = process_post(post['text'])
            
            # Confidence-Based Visibility Filter
            if analysis.get('confidence', 0) < 40:
                continue
            
            # Geocoding
            coords = get_coordinates(analysis.get('address'))
            
            # Persistence with Deduplication via fuente_url
            Incidente.objects.update_or_create(
                fuente_url=post['url'],
                defaults={
                    'tipo': analysis.get('category'),
                    'coordenadas': coords,
                    'descripcion': analysis.get('summary'),
                    'nivel_urgencia': analysis.get('urgency'),
                    'verificado': analysis.get('confidence', 0) > 70,
                    'fuente_tipo': post['platform']
                }
            )
            count_saved += 1
        except Exception as e:
            print(f"⚠️ Error processing social post {post.get('url')}: {e}")
            continue
    
    print(f"🏁 Social Pipeline finished. Saved/Updated {count_saved} incidents.")

def run_sync_job():
    from django.conf import settings
    scraper = EmergencyScraper()
    # 1. Paginated Localizados
    scraper.consume_paginated_api("https://localizadosvenezuela.com/api/v1/localizados")
    # 2. Simple Lugares
    scraper.consume_rest_api("https://localizadosvenezuela.com/api/v1/lugares")
    
    # 3. Ayuda Humanitaria Venezuela
    scraper.consume_ayuda_persons("https://ayudahumanitariavenezuela.com/api/persons?limit=400000")
    scraper.consume_ayuda_hospitals("https://ayudahumanitariavenezuela.com/api/hospitals?limit=400000")
    scraper.consume_ayuda_centers("https://ayudahumanitariavenezuela.com/api/centers")
    scraper.consume_ayuda_buildings("https://ayudahumanitariavenezuela.com/api/edificios")
    
    # 4. Info Ayuda JS
    scraper.consume_info_js_centers("https://www.infoayudavenezuela.site/_astro/centros.CAX0o1vz.js")
    
    # 5. Supabase Integrations
    supabase_key = getattr(settings, 'SUPABASE_API_KEY', None)
    if supabase_key:
        scraper.consume_supabase_missing_persons(
            "https://cpavwkdonvkvrwygfzfo.supabase.co/rest/v1/missing_persons?select=*&status=eq.active&order=ext_created.desc&offset=1&limit=4000000", 
            supabase_key
        )
        scraper.consume_supabase_reports(
            "https://cpavwkdonvkvrwygfzfo.supabase.co/rest/v1/reports?select=*&order=created_at.desc&limit=2000&kind=in.%28recurso%29", 
            supabase_key
        )
        scraper.consume_supabase_reports(
            "https://cpavwkdonvkvrwygfzfo.supabase.co/rest/v1/reports?select=*&order=created_at.desc&limit=5000&kind=in.%28mascota%29", 
            supabase_key
        )
    
    # 6. HTML Sources
    html_sources = [
        "https://terremoto.hazlohoy.org",
        "https://desaparecidosterremotovenezuela.com",
        "https://terremotove.netlify.app"
    ]
    for url in html_sources:
        scraper.scrape_desaparecidos(url)
        
    # 7. Social Media Pipeline
    run_social_pipeline()

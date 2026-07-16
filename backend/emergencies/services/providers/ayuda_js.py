import requests
import json
import re
import logging
from emergencies.services.providers.base import BaseDataProvider
from emergencies.models import CentroAcopio
from django.contrib.gis.geos import Point

logger = logging.getLogger(__name__)

class AyudaJSProvider(BaseDataProvider):
    def get_config(self, mapping_type=None):
        return {
            'url': 'https://www.veneconnect.com/ayuda.js?v=76',
            'pagination_type': None,
            'limit': None,
            'headers': {
                'User-Agent': 'VeEarth-Emergency-Bot/1.0'
            }
        }

    def map_to_model(self, item, mapping_type=None):
        # This is handled within the custom sync() method
        pass

    def _clean_js_object(self, text):
        """Converts a JS-like object string to valid JSON."""
        # 1. Replace backticks with double quotes
        json_text = text.replace('`', '"')
        # 2. Quote unquoted keys
        json_text = re.sub(r'([{,]\s*)([a-zA-Z_][a-zA-Z0-9_]*)\s*:', r'\1"\2":', json_text)
        # 3. Handle trailing commas
        json_text = re.sub(r',\s*([\]}])', r'\1', json_text)
        # 4. Remove JS comments
        json_text = re.sub(r'//.*', '', json_text)
        return json_text

    def sync(self, mapping_type=None):
        config = self.get_config(mapping_type)
        url = config['url']
        headers = config.get('headers', {})

        try:
            response = requests.get(url, headers=headers, timeout=20)
            response.raise_for_status()
            text = response.text

            # Extract ACOPIO_FALLBACK
            acopio_match = re.search(r'const ACOPIO_FALLBACK\s*=\s*(\[.*?\]);', text, re.DOTALL)
            if acopio_match:
                raw_data = acopio_match.group(1)
                cleaned_data = self._clean_js_object(raw_data)
                try:
                    centers = json.loads(cleaned_data)
                    for center in centers:
                        nombre = center.get('name', 'Centro Desconocido')
                        coords = None
                        lat, lng = center.get('lat'), center.get('lng')
                        if lat and lng:
                            coords = Point(float(lng), float(lat))
                        
                        desc = center.get('desc_es', 'Sin descripción')
                        CentroAcopio.objects.update_or_create(
                            nombre=nombre,
                            defaults={
                                'coordenadas': coords,
                                'necesidades_actuales': desc,
                            }
                        )
                except Exception as e:
                    logger.error(f"Error parsing ACOPIO_FALLBACK: {e}")

            # Extract FOUNDATIONS
            foundations_match = re.search(r'const FOUNDATIONS\s*=\s*(\[.*?\]);', text, re.DOTALL)
            if foundations_match:
                raw_data = foundations_match.group(1)
                cleaned_data = self._clean_js_object(raw_data)
                try:
                    foundations = json.loads(cleaned_data)
                    for f in foundations:
                        nombre = f.get('name', 'Fundación Desconocida')
                        desc = f.get('desc_es', 'Sin descripción')
                        CentroAcopio.objects.update_or_create(
                            nombre=nombre,
                            defaults={
                                'coordenadas': None,
                                'necesidades_actuales': f"Fundación: {desc}",
                            }
                        )
                except Exception as e:
                    logger.error(f"Error parsing FOUNDATIONS: {e}")

        except Exception as e:
            logger.error(f"Error in AyudaJSProvider sync at {url}: {e}")

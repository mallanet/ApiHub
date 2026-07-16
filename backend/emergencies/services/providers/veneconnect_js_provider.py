import logging
import requests
import re
from emergencies.models import CentroAcopio
from emergencies.services.providers.base import BaseDataProvider

logger = logging.getLogger(__name__)

class VeneConnectJSProvider(BaseDataProvider):
    def get_config(self, mapping_type=None):
        return {
            'url': 'https://www.veneconnect.com/ayuda.js?v=76',
            'pagination_type': 'NONE',
            'limit': 1,
            'headers': {},
        }

    def sync(self, mapping_type=None):
        # Override sync because this is a JS file, not a JSON API
        url = self.get_config()['url']
        try:
            response = requests.get(url, timeout=20)
            response.raise_for_status()
            content = response.text
            
            # Extract FOUNDATIONS array using regex
            # This is a naive extraction: looking for the array content between [ and ]
            match = re.search(r'const\s+FOUNDATIONS\s*=\s*(\[.*?\]);', content, re.DOTALL)
            if not match:
                # Try a more flexible pattern if the first one fails
                match = re.search(r'FOUNDATIONS\s*=\s*(\[.*?\]),', content, re.DOTALL)
            
            if match:
                js_array_str = match.group(1)
                # Convert JS-like object string to Python list/dict
                # Warning: eval() is dangerous, but for a trusted internal JS asset in a controlled env it's used as a quick hack.
                # In production, a proper JS parser like slimit or similar would be used.
                import ast
                # Clean the JS string to be more Python-compatible
                py_compatible = js_array_str.replace('true', 'True').replace('false', 'False').replace('null', 'None')
                # Handle trailing commas in arrays/objects
                py_compatible = re.sub(r',\s*([\]}])', r'\1', py_compatible)
                
                try:
                    data = ast.literal_eval(py_compatible)
                    for item in data:
                        self.map_to_model(item)
                except Exception as e:
                    logger.error(f"Error parsing JS array in VeneConnect: {e}")
            else:
                logger.error("Could not find FOUNDATIONS array in VeneConnect JS file")
        except Exception as e:
            logger.error(f"Error fetching VeneConnect JS: {e}")

    def map_to_model(self, item, mapping_type=None):
        try:
            from emergencies.services.geocoder import get_coordinates
            from django.contrib.gis.geos import Point
            
            nombre = item.get('id', 'Unknown') # JS often uses id as a shorthand for name
            # If there is a 'name' field, use it.
            nombre = item.get('name', nombre)
            
            # Look for address in any field (often in a description or a dedicated field)
            address = item.get('address') or item.get('direccion') or item.get('description', '')
            
            coords = get_coordinates(address) if address else None
            point = coords if coords else None
            
            CentroAcopio.objects.update_or_create(
                nombre=nombre,
                defaults={
                    'coordenadas': point,
                    'necesidades_actuales': 'Fundación de apoyo',
                    'ultima_actualizacion': None
                }
            )
        except Exception as e:
            logger.error(f"Error mapping VeneConnect item {item.get('id', 'Unknown')}: {e}")

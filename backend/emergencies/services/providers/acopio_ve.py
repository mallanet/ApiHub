import logging
from emergencies.models import CentroAcopio
from emergencies.services.providers.base import BaseDataProvider
from emergencies.services.geocoder import get_coordinates
from django.contrib.gis.geos import Point

logger = logging.getLogger(__name__)

class AcopioVEProvider(BaseDataProvider):
    def get_config(self, mapping_type=None):
        return {
            'url': 'https://acopiove.org/api/centros',
            'pagination_type': 'NONE',
            'limit': 1,
            'headers': {},
        }

    def map_to_model(self, item, mapping_type=None):
        try:
            # In the JSON, the fields are 'name' and 'address'
            name = item.get('name')
            address = item.get('address')
            lat = item.get('latitude')
            lon = item.get('longitude')
            
            if not name:
                return None

            # Use coordinates from JSON if present, otherwise geocode
            if lat and lon:
                point = self.parse_coordinates(lat, lon)
            else:
                coords = get_coordinates(address) if address else None
                point = coords if coords else None
            
            CentroAcopio.objects.update_or_create(
                nombre=name,
                defaults={
                    'coordenadas': point,
                    'necesidades_actuales': 'Ver sitio web para detalles',
                    'ultima_actualizacion': None
                }
            )
        except Exception as e:
            logger.error(f"Error mapping AcopioVE item {item.get('id', 'Unknown')}: {e}")

import logging
from emergencies.models import CentroAcopio
from emergencies.services.providers.base import BaseDataProvider
from emergencies.services.geocoder import get_coordinates
from django.contrib.gis.geos import Point

logger = logging.getLogger(__name__)

class Sheet2APIProvider(BaseDataProvider):
    def get_config(self, mapping_type=None):
        return {
            'url': 'https://sheet2api.com/v1/asiBQJjRTh2I/copia-de-centros-de-acopio-terremoto-venezuela',
            'pagination_type': 'NONE',
            'limit': 1,
            'headers': {},
        }

    def map_to_model(self, item, mapping_type=None):
        try:
            # Map fields: 'Quién' -> nombre, 'Dirección' -> coords, 'Qué reciben' -> necesidades
            nombre = item.get('Quién', 'Unknown')
            address = item.get('Dirección')
            necesidades = item.get('Qué reciben', '')
            
            coords = get_coordinates(address) if address else None
            point = coords if coords else None
            
            CentroAcopio.objects.update_or_create(
                nombre=nombre,
                defaults={
                    'coordenadas': point,
                    'necesidades_actuales': necesidades,
                    'ultima_actualizacion': None
                }
            )
        except Exception as e:
            logger.error(f"Error mapping Sheet2API item {item.get('id', 'Unknown')}: {e}")

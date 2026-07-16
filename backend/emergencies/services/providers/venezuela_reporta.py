import logging
import requests
from emergencies.models import CentroAcopio
from emergencies.services.providers.base import BaseDataProvider

logger = logging.getLogger(__name__)

class VenezuelaReportaProvider(BaseDataProvider):
    def get_config(self, mapping_type=None):
        return {
            'url': 'https://venezuelareporta.org/api/v1/sitios',
            'pagination_type': 'OFFSET', # The API uses 'limit', we'll use it as offset if needed, or just one big fetch
            'limit': 5000,
            'headers': {},
            'params': {'limit': 5000}
        }

    def map_to_model(self, item, mapping_type=None):
        try:
            from django.contrib.gis.geos import Point
            CentroAcopio.objects.update_or_create(
                nombre=item.get('nombre'),
                defaults={
                    'coordenadas': Point(float(item.get('lng')), float(item.get('lat'))) if item.get('lat') and item.get('lng') else None,
                    'necesidades_actuales': ", ".join(item.get('necesidades', [])) if isinstance(item.get('necesidades'), list) else item.get('necesidades', ''),
                    'ultima_actualizacion': None
                }
            )
        except Exception as e:
            logger.error(f"Error mapping Venezuela Reporta item {item.get('id')}: {e}")

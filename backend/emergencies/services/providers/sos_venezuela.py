import logging
from django.contrib.gis.geos import Point
from emergencies.models import Persona
from emergencies.services.providers.base import BaseDataProvider

logger = logging.getLogger(__name__)

class SOSVenezuelaProvider(BaseDataProvider):
    def get_config(self, mapping_type=None):
        return {
            'url': 'https://sosvenezuela2026.com/api/persons/list',
            'pagination_type': 'OFFSET',
            'limit': 100,
            'headers': {},
            'params': {'estado': 'seeking_info'}
        }

    def map_to_model(self, item, mapping_type=None):
        try:
            # SOS Venezuela: display_name -> nombre_completo, status -> estado
            # status is 'seeking_info', we map it to 'desaparecido'
            estado_mapping = {
                'seeking_info': 'desaparecido',
                'found': 'localizado',
                'hospitalized': 'en_hospital'
            }
            
            Persona.objects.update_or_create(
                fuente_datos=self.get_config()['url'],
                nombre_completo=item.get('display_name', 'Unknown'),
                defaults={
                    'estado': estado_mapping.get(item.get('status'), 'desaparecido'),
                    'fecha_actualizacion': None # update_or_create handles auto_now
                }
            )
        except Exception as e:
            logger.error(f"Error mapping SOS Venezuela item {item.get('id')}: {e}")

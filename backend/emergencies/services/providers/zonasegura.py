import logging
from django.contrib.gis.geos import Point
from emergencies.models import Persona, Incidente, CentroAcopio
from emergencies.services.providers.base import BaseDataProvider

logger = logging.getLogger(__name__)

class ZonasSeguraProvider(BaseDataProvider):
    def get_config(self, mapping_type=None):
        """
        mapping_type can be: 'patients', 'desaparecidos', 'mapa_puntos'
        """
        auth_header = {
            'Authorization': 'Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im5jdGdxc3Nhb3lubnR1aXdteW9wIiwicm9sZSI6ImFub24iLCJpYXQiOjE3ODIzODM4NTgsImV4cCI6MjA5Nzk1OTg1OH0.H9BvDBjDIweIn3X7MRocBXc7nVzrHgvlC9rL2ndGAKI'
        }
        
        configs = {
            'patients': {
                'url': 'https://zonasegura.up.railway.app/api/patients',
                'pagination_type': 'OFFSET',
                'limit': 40,
                'headers': auth_header,
                'params': {'q': '', 'hospital': ''}
            },
            'desaparecidos': {
                'url': 'https://zonasegura.up.railway.app/api/desaparecidos',
                'pagination_type': 'OFFSET',
                'limit': 60,
                'headers': auth_header,
                'params': {'q': '', 'estado': ''}
                },
            'mapa_puntos': {
                'url': 'https://zonasegura.up.railway.app/api/mapa-puntos',
                'pagination_type': 'NONE', # Bulk fetch
                'limit': 1,
                'headers': auth_header,
            }
        }
        
        return configs.get(mapping_type or 'mapa_puntos')

    def map_to_model(self, item, mapping_type=None):
        try:
            if mapping_type == 'patients':
                # ZonasSegura Patients -> Persona (estado: en_hospital)
                Persona.objects.update_or_create(
                    fuente_datos=self.get_config('patients')['url'],
                    nombre_completo=item.get('name', 'Unknown'),
                    defaults={
                        'estado': 'en_hospital',
                        'fecha_actualizacion': None
                    }
                )
            elif mapping_type == 'desaparecidos':
                # ZonasSegura Desaparecidos -> Persona
                estado_mapping = {
                    'buscando': 'desaparecido',
                    'localizado': 'localizado',
                    'hospitalizado': 'en_hospital'
                }
                Persona.objects.update_or_create(
                    fuente_datos=self.get_config('desaparecidos')['url'],
                    nombre_completo=item.get('nombre', 'Unknown'),
                    defaults={
                        'estado': estado_mapping.get(item.get('estado'), 'desaparecido'),
                        'fecha_actualizacion': None
                    }
                )
            elif mapping_type == 'mapa_puntos':
                # ZonasSegura Mapa Puntos -> Incidente or CentroAcopio
                kind = item.get('kind')
                if kind == 'edificio':
                    # Map to Incidente
                    # subtitle usually contains "Daño: total · ..."
                    subtitle = item.get('subtitle', '')
                    urgency_val = 'Media'
                    if 'total' in subtitle.lower(): urgency_val = 'Critica'
                    elif 'severo' in subtitle.lower(): urgency_val = 'Alta'
                    elif 'parcial' in subtitle.lower(): urgency_val = 'Media'
                    
                    Incidente.objects.update_or_create(
                        fuente_url=item.get('source_id'),
                        defaults={
                            'tipo': 'Edificio Dañado',
                            'descripcion': f"{item.get('title')} - {subtitle}",
                            'coordenadas': Point(float(item.get('lat')), float(item.get('lng'))),
                            'nivel_urgencia': urgency_val,
                            'verificado': True,
                            'fuente_tipo': 'zonasegura'
                        }
                    )
                elif kind == 'acopio':
                    # Map to CentroAcopio
                    CentroAcopio.objects.update_or_create(
                        nombre=item.get('title'),
                        defaults={
                            'coordenadas': Point(float(item.get('lat')), float(item.get('lng'))),
                            'necesidades_actuales': item.get('subtitle', ''),
                            'ultima_actualizacion': None
                        }
                    )
        except Exception as e:
            logger.error(f"Error mapping ZonasSegura item {item.get('source_id', item.get('id'))}: {e}")

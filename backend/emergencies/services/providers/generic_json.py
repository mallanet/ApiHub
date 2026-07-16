from emergencies.models import Persona, Incidente, CentroAcopio
from .base import BaseDataProvider

class GenericJSONProvider(BaseDataProvider):
    """
    A versatile provider for simple REST APIs that return a list of objects.
    """
    def __init__(self, name, url, model_type='incidente', mapping_fn=None, pagination_type='OFFSET', limit=100):
        self.name = name
        self.url = url
        self.model_type = model_type
        self.mapping_fn = mapping_fn
        self.pagination_type = pagination_type
        self.limit = limit

    def get_config(self, mapping_type=None):
        return {
            'url': self.url,
            'pagination_type': self.pagination_type,
            'limit': self.limit,
            'headers': {'User-Agent': 'VeEarth-Sync-Bot/1.0'}
        }

    def map_to_model(self, item, mapping_type=None):
        if self.mapping_fn:
            self.mapping_fn(item)
        else:
            # Default fallback mapping
            if self.model_type == 'persona':
                nombre = item.get('name') or item.get('nombre') or 'Desconocido'
                Persona.objects.update_or_create(
                    nombre_completo=nombre,
                    defaults={'estado': 'desaparecido', 'fuente_datos': self.url}
                )
            elif self.model_type == 'acopio':
                nombre = item.get('nombre') or item.get('name') or 'Centro Desconocido'
                CentroAcopio.objects.update_or_create(
                    nombre=nombre,
                    defaults={'necesidades_actuales': 'Información disponible en fuente', 'coordenadas': self._parse_point(item)}
                )
            else: # incidente
                tipo = item.get('tipo') or item.get('kind') or 'Reporte'
                desc = item.get('descripcion') or item.get('description') or 'Sin descripción'
                Incidente.objects.update_or_create(
                    fuente_url=self.url,
                    defaults={'tipo': tipo, 'descripcion': desc, 'coordenadas': self._parse_point(item), 'nivel_urgencia': 'Media'}
                )

    def _parse_point(self, item):
        try:
            lat = item.get('lat') or item.get('latitude')
            lng = item.get('lng') or item.get('longitude')
            if lat and lng:
                from django.contrib.gis.geos import Point
                return Point(float(lng), float(lat))
        except (ValueError, TypeError):
            pass
        return None

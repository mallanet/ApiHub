import logging
from django.contrib.gis.geos import Point
from emergencies.models import Incidente, CentroAcopio
from emergencies.services.providers.base import BaseDataProvider

logger = logging.getLogger(__name__)

class SupabaseProvider(BaseDataProvider):
    def get_config(self, mapping_type=None):
        """
        mapping_type can be: 'buildings', 'damage_reports', 'necesidades', 'refugios', 'centros_acopio'
        """
        # Keys for different Supabase projects
        keys = {
            'proj1': 'sb_publishable_i7iEDrCVZcSt0k3RGFrY4g_WrtZBB4w',
            'proj2': 'sb_publishable_toqOOpGxQob23Vnx5lP95Q_HojBJbqM'
        }
        
        configs = {
            'buildings': {
                'url': 'https://jckifxsdlnsvbztxydes.supabase.co/rest/v1/buildings',
                'pagination_type': 'OFFSET',
                'limit': 100,
                'headers': {'apikey': keys['proj1']},
                'params': {'select': 'id,name,address,city,zone,lat,lng,damage_level,status,main_photo_url,media_urls,last_updated_at,has_missing_persons', 'order': 'last_updated_at.desc'}
            },
            'damage_reports': {
                'url': 'https://nctgqssaoynntuiwmyop.supabase.co/rest/v1/damage_reports',
                'pagination_type': 'OFFSET',
                'limit': 100,
                'headers': {'apikey': keys['proj1']},
                'params': {'select': '*', 'order': 'created_at.desc'}
            },
            'necesidades': {
                'url': 'https://swdzwwtvzycndcwvruhs.supabase.co/rest/v1/necesidades_urgentes',
                'pagination_type': 'OFFSET',
                'limit': 100,
                'headers': {'apikey': keys['proj2']},
                'params': {'select': '*', 'verificado': 'eq.true', 'order': 'created_at.desc'}
            },
            'refugios': {
                'url': 'https://swdzwwtvzycndcwvruhs.supabase.co/rest/v1/refugios',
                'pagination_type': 'OFFSET',
                'limit': 100,
                'headers': {'apikey': keys['proj2']},
                'params': {'select': '*', 'verificado': 'eq.true', 'order': 'created_at.desc'}
            },
            'centros_acopio': {
                'url': 'https://swdzwwtvzycndcwvruhs.supabase.co/rest/v1/centros_acopio',
                'pagination_type': 'OFFSET',
                'limit': 100,
                'headers': {'apikey': keys['proj2']},
                'params': {'select': 'id,nombre,ciudad,estado,direccion,contacto,hora,acepta,necesitan,zelle,pago_movil,verificado', 'verificado': 'eq.true'}
            }
        }
        
        return configs.get(mapping_type or 'buildings')

    def map_to_model(self, item, mapping_type=None):
        try:
            if mapping_type == 'buildings':
                # Supabase Buildings -> Incidente
                source_id = item.get('id')
                if not source_id: return None
                return self.save_record(
                    Incidente,
                    source_id=source_id,
                    tipo='Edificio',
                    descripcion=f"{item.get('name')} - {item.get('address')}, {item.get('city')}",
                    coordenadas=self.parse_coordinates(item.get('lat'), item.get('lng')),
                    nivel_urgencia=self.map_urgency(item.get('damage_level')),
                    verificado=item.get('status') == 'verificado',
                    fuente_tipo='supabase'
                )
            elif mapping_type == 'damage_reports':
                # Supabase Damage Reports -> Incidente
                source_id = item.get('id')
                if not source_id: return None
                return self.save_record(
                    Incidente,
                    source_id=source_id,
                    tipo='Reporte de Daño',
                    descripcion=item.get('description', 'Sin descripción'),
                    coordenadas=self.parse_coordinates(item.get('lat'), item.get('lng')),
                    nivel_urgencia=self.map_urgency(item.get('level')),
                    verificado=True,
                    fuente_tipo='supabase'
                )
            elif mapping_type == 'necesidades':
                # Supabase Necesidades -> Incidente (Urgency: Alta)
                source_id = item.get('id')
                if not source_id: return None
                return self.save_record(
                    Incidente,
                    source_id=source_id,
                    tipo='Necesidad Urgente',
                    descripcion=f"{item.get('lugar')} - {item.get('que_necesitan')}",
                    nivel_urgencia='Alta',
                    verificado=True,
                    fuente_tipo='supabase'
                )
            elif mapping_type == 'refugios':
                # Supabase Refugios -> CentroAcopio
                nombre = item.get('nombre')
                if not nombre: return None
                return CentroAcopio.objects.update_or_create(
                    nombre=nombre,
                    defaults={
                        'necesidades_actuales': f"Refugio: {item.get('direccion')}, Contacto: {item.get('contacto')}",
                        'coordenadas': self.parse_coordinates(item.get('lat'), item.get('lng')),
                        'ultima_actualizacion': None
                    }
                )
            elif mapping_type == 'centros_acopio':
                # Supabase Centros Acopio -> CentroAcopio
                nombre = item.get('nombre')
                if not nombre: return None
                return CentroAcopio.objects.update_or_create(
                    nombre=nombre,
                    defaults={
                        'necesidades_actuales': item.get('necesitan') or 'Sin necesidades especificadas',
                        'coordenadas': self.parse_coordinates(item.get('lat'), item.get('lng')),
                        'ultima_actualizacion': None
                    }
                )
        except Exception as e:
            logger.error(f"Error mapping Supabase item {item.get('id') or item.get('nombre')}: {e}")
            return None

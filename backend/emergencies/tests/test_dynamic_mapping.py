from django.test import TestCase
from emergencies.models import ApiEndpoint, Incidente, Persona
from emergencies.services.providers.supabase import SupabaseProvider
from emergencies.services.providers.sos_venezuela import SOSVenezuelaProvider

class TestDynamicMapping(TestCase):
    def setUp(self):
        # Create basic endpoints for testing
        self.supabase_endpoint = ApiEndpoint.objects.create(
            provider_key='supabase',
            endpoint_key='buildings',
            url='https://test-supabase.co/buildings',
            field_mapping={
                'id': 'id',
                'name': 'nombre_en_api',
                'address': 'dir_en_api',
                'city': 'ciudad_en_api',
                'lat': 'latitude',
                'lng': 'longitude',
                'damage_level': 'nivel_daño',
                'status': 'estado_api'
            }
        )
        self.sos_endpoint = ApiEndpoint.objects.create(
            provider_key='sosvenezuela',
            endpoint_key='default',
            url='https://test-sos.com/api',
            field_mapping={
                'nombre_completo': 'full_name_field',
                'status': 'status_field'
            }
        )

    def test_supabase_dynamic_mapping(self):
        provider = SupabaseProvider()
        item = {
            'id': 'b1',
            'nombre_en_api': 'Edificio Test',
            'dir_en_api': 'Calle Test 123',
            'ciudad_en_api': 'Caracas',
            'latitude': 10.0,
            'longitude': -66.0,
            'nivel_daño': 'severo',
            'estado_api': 'verificado'
        }
        
        # Test initial mapping
        result_tuple = provider.map_to_model(item, mapping_type='buildings')
        self.assertIsNotNone(result_tuple)
        result = result_tuple[0]
        self.assertEqual(result.descripcion, 'Edificio Test - Calle Test 123, Caracas')
        self.assertEqual(result.nivel_urgencia, 'Alta')
        self.assertTrue(result.verificado)

        # Update mapping in DB
        self.supabase_endpoint.field_mapping['name'] = 'otro_nombre'
        self.supabase_endpoint.save()

        # Item with new field name
        item_new = {
            'id': 'b2',
            'otro_nombre': 'Edificio Nuevo',
            'dir_en_api': 'Calle Nueva',
            'ciudad_en_api': 'Valencia',
            'latitude': 11.0,
            'longitude': -67.0,
            'nivel_daño': 'total',
            'estado_api': 'verificado'
        }
        result_tuple_new = provider.map_to_model(item_new, mapping_type='buildings')
        self.assertIsNotNone(result_tuple_new)
        result_new = result_tuple_new[0]
        self.assertEqual(result_new.descripcion, 'Edificio Nuevo - Calle Nueva, Valencia')

    def test_sos_venezuela_dynamic_mapping(self):
        provider = SOSVenezuelaProvider()
        item = {
            'full_name_field': 'Juan Perez',
            'status_field': 'seeking_info'
        }
        
        # Test initial mapping
        provider.map_to_model(item)
        persona = Persona.objects.get(nombre_completo='Juan Perez')
        self.assertEqual(persona.estado, 'desaparecido')

        # Update mapping in DB
        self.sos_endpoint.field_mapping['nombre_completo'] = 'name_field'
        self.sos_endpoint.save()

        # Item with new field name
        item_new = {
            'name_field': 'Maria Garcia',
            'status_field': 'found'
        }
        provider.map_to_model(item_new)
        persona_new = Persona.objects.get(nombre_completo='Maria Garcia')
        self.assertEqual(persona_new.estado, 'localizado')

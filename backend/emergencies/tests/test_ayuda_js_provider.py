from unittest import TestCase
from unittest.mock import Mock, patch
import requests
from emergencies.services.providers.ayuda_js import AyudaJSProvider

class TestAyudaJSProvider(TestCase):
    def setUp(self):
        self.provider = AyudaJSProvider()

    @patch('requests.get')
    def test_sync_parsing_logic(self, mock_get):
        # Sample JS payload with backticks and unquoted keys
        sample_js = 'var e={centros_acopio:[{estado:`Miranda`,centros:[{nombre:`Centro Miranda`,acepta:[`agua`],necesitan:[`comida`]}]}]};'
        
        mock_response = Mock()
        mock_response.text = sample_js
        mock_response.status_code = 200
        mock_get.return_value = mock_response

        with patch('emergencies.services.providers.ayuda_js.CentroAcopio.objects.update_or_create') as mock_update:
            self.provider.sync()
            
            # Verify that update_or_create was called for the center
            mock_update.assert_called_once()
            args, kwargs = mock_update.call_args
            
            # Check nombre
            self.assertEqual(kwargs['nombre'], 'Centro Miranda')
            
            # Check needs parsing
            # needs = f"Acepta: {', '.join(center.get('acepta', []))}. Necesitan: {', '.join(center.get('necesitan', []))}"
            expected_needs = "Acepta: agua. Necesitan: comida"
            self.assertEqual(kwargs['defaults']['necesidades_actuales'], expected_needs)

    @patch('requests.get')
    def test_sync_with_complex_payload(self, mock_get):
        # Test with multiple centers, trailing commas, and various whitespaces
        sample_js = '''
        var e={
            centros_acopio: [
                {
                    estado: `Miranda`,
                    centros: [
                        {
                            nombre: `Centro A`,
                            acepta: [`agua`, `meds`],
                            necesitan: [`comida`],
                        },
                        {
                            nombre: `Centro B`,
                            acepta: [],
                            necesitan: [`todo`],
                        }
                    ]
                },
                {
                    estado: `Caracas`,
                    centros: [
                        {
                            nombre: `Centro C`,
                            acepta: [`ropa`],
                            necesitan: [`agua`],
                        }
                    ]
                }
            ]
        };
        '''
        mock_response = Mock()
        mock_response.text = sample_js
        mock_response.status_code = 200
        mock_get.return_value = mock_response

        with patch('emergencies.services.providers.ayuda_js.CentroAcopio.objects.update_or_create') as mock_update:
            self.provider.sync()
            
            # Verify 3 centers were created
            self.assertEqual(mock_update.call_count, 3)
            
            # Verify a specific center
            # Find the call for 'Centro C'
            calls = mock_update.call_args_list
            centro_c_call = next(call for call in calls if call.kwargs['nombre'] == 'Centro C')
            self.assertEqual(centro_c_call.kwargs['defaults']['necesidades_actuales'], "Acepta: ropa. Necesitan: agua")

    @patch('requests.get')
    def test_sync_no_match(self, mock_get):
        # Test when the JS file doesn't contain the expected pattern
        sample_js = 'var something_else = { a: 1 };'
        mock_response = Mock()
        mock_response.text = sample_js
        mock_response.status_code = 200
        mock_get.return_value = mock_response

        with patch('emergencies.services.providers.ayuda_js.CentroAcopio.objects.update_or_create') as mock_update:
            self.provider.sync()
            mock_update.assert_not_called()

if __name__ == '__main__':
    import unittest
    unittest.main()

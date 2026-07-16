import logging
import os
import json
from emergencies.services.providers.base import BaseDataProvider
from emergencies.models import Persona

logger = logging.getLogger(__name__)

class DesaparecidosTerremotoProvider(BaseDataProvider):
    def get_config(self, mapping_type=None):
        # This provider reads multiple paginated files instead of one single file based on a URL
        return {
            'url': 'desaparecidos_terremoto_page', 
            'pagination_type': 'PAGE'
        }

    def map_to_model(self, item, mapping_type=None):
        """
        Maps an item from the Desaparecidos Terremoto API to the Persona model.
        """
        # Assuming the API structure based on typical missing persons data
        # We use .get() to avoid KeyErrors
        nombre = item.get('nombre', '').strip()
        apellido = item.get('apellido', '').strip()
        nombre_completo = f"{nombre} {apellido}".strip()
        
        estado_api = item.get('estado', 'desaparecido').lower()
        # Map API state to Persona.ESTADO_CHOICES ('desaparecido', 'en_hospital', 'localizado')
        estado_map = {
            'desaparecido': 'desaparecido',
            'encontrado': 'localizado',
            'localizado': 'localizado',
            'hospital': 'en_hospital',
            'hospitalizado': 'en_hospital',
        }
        estado = estado_map.get(estado_api, 'desaparecido')

        # Coordinates
        lat = item.get('lat')
        lon = item.get('lng')
        ubicacion = self.parse_coordinates(lat, lon)

        # Source URL (using the main portal as reference)
        fuente = "https://desaparecidosterremotovenezuela.com"

        return self.save_record(
            Persona, 
            source_id=fuente + "/persona/" + str(item.get('id', 'unknown')),
            source_field='fuente_datos',
            nombre_completo=nombre_completo,
            estado=estado,
            ubicacion_actual=ubicacion,
            fuente_datos=fuente
        )

    def sync(self, mapping_type=None):
        """
        Custom sync logic to iterate over all page_{n}.json files.
        """
        base_path = "/code" if os.path.exists("/code") else os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
        raw_data_dir = os.path.join(base_path, self.RAW_DATA_DIR)
        
        logger.info(f"Syncing Desaparecidos Terremoto from {raw_data_dir}...")
        
        # Find all files that match the pattern 'desaparecidos_terremoto_page_{n}.json'
        files = [f for f in os.listdir(raw_data_dir) if f.startswith("desaparecidos_terremoto_page_") and f.endswith(".json")]
        
        if not files:
            logger.warning("No raw data files found for Desaparecidos Terremoto.")
            return

        total_processed = 0
        for filename in sorted(files):
            file_path = os.path.join(raw_data_dir, filename)
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                
                # The scraper saves the full API response, we need the 'items' list
                items = data.get('items', [])
                if not items:
                    continue
                
                for item in items:
                    self.map_to_model(item, mapping_type=mapping_type)
                    total_processed += 1
                    
            except Exception as e:
                logger.error(f"Error processing file {filename}: {e}")

        logger.info(f"Successfully synced {total_processed} persons from Desaparecidos Terremoto.")

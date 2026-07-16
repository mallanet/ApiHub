import requests
import time
import logging
import os
import json
import hashlib
from abc import ABC, abstractmethod

from django.contrib.gis.geos import Point
from emergencies.services.config_service import ConfigService

logger = logging.getLogger(__name__)

class BaseDataProvider(ABC):
    RAW_DATA_DIR = "datos_crudos"

    def get_config(self, mapping_type=None):
        """Returns dict with 'url', 'pagination_type' ('OFFSET'|'PAGE'), 'limit', 'headers'"""
        provider_key = self.__class__.__name__.replace('Provider', '').lower()
        return ConfigService.get_endpoint_config(provider_key, mapping_type or 'default')

    @abstractmethod
    def map_to_model(self, item, mapping_type=None):
        """Maps a raw API item to a Django model instance."""
        pass

    def get_raw_file_path(self, url: str) -> str:
        """
        Replicates the filename generation logic from collect_raw_data.py
        to locate the corresponding JSON dump.
        """
        safe_name = url.replace("/", "_").replace("?", "_").replace(":", "_").replace(".", "_")
        if len(safe_name) > 200:
            url_hash = hashlib.sha256(url.encode()).hexdigest()[:16]
            safe_name = f"{url_hash}_{safe_name[:150]}"

        # In Docker, the app root is /code and datos_crudos is mapped to /code/datos_crudos
        # We use an environment variable or a simple check to determine the base path.
        base_path = "/code" if os.path.exists("/code") else os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
        return os.path.join(base_path, self.RAW_DATA_DIR, f"{safe_name}.json")

    @staticmethod
    def map_urgency(level):
        """Maps external damage levels to internal urgency levels."""
        mapping = {
            'total': 'Critica',
            'severo': 'Alta',
            ' Parcial': 'Media',
            'parcial': 'Media',
            'medio': 'Media',
            'baja': 'Baja',
        }
        return mapping.get(str(level).lower().strip(), 'Media')

    def parse_coordinates(self, lat, lon):
        """
        Converts lat/lon to a Point object (SRID 4326).
        Returns None if coordinates are invalid.
        """
        try:
            if lat is None or lon is None:
                return None
            return Point(float(lon), float(lat), srid=4326)
        except (ValueError, TypeError):
            return None

    def save_record(self, model, source_id, source_field='fuente_url', **defaults):
        """
        Saves a record using update_or_create to avoid duplicates based on source_id.
        """
        try:
            # Ensure source_id is treated as string if it's a URL field
            lookup = {source_field: str(source_id)}
            return model.objects.update_or_create(
                **lookup,
                defaults=defaults
            )
        except Exception as e:
            logger.error(f"Error saving record in {self.__class__.__name__}: {e}")
            return None, False

    def sync(self, mapping_type=None):
        """
        Loads data from the raw JSON file and maps it to the model.
        """
        config = self.get_config(mapping_type)
        url = config['url']
        
        file_path = self.get_raw_file_path(url)
        
        if not os.path.exists(file_path):
            logger.warning(f"Raw data file not found for {url} at {file_path}. Skipping.")
            return

        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)

            # The collector saves lists or dicts of arrays.
            # If it's a list, we process it directly.
            # If it's a dict, we look for the first list value (for JS files).
            items = []
            if isinstance(data, list):
                items = data
            elif isinstance(data, dict):
                # For JS-extracted files, it's a dict of variables. 
                # We process all lists found in the dict.
                for key, value in data.items():
                    if isinstance(value, list):
                        for item in value:
                            self.map_to_model(item, mapping_type=mapping_type)
                # If no lists were found in values, maybe the whole dict is the item (rare)
                # but usually, we want to process lists of records.
                return 

            for item in items:
                self.map_to_model(item, mapping_type=mapping_type)
                
            logger.info(f"Successfully synced {len(items)} items from {file_path}")

        except Exception as e:
            logger.error(f"Error processing raw file {file_path}: {e}")

import logging
from .sos_venezuela import SOSVenezuelaProvider
from .zonasegura import ZonasSeguraProvider
from .supabase import SupabaseProvider
from .venezuela_reporta import VenezuelaReportaProvider
from .acopio_ve import AcopioVEProvider
from .sheet2api_provider import Sheet2APIProvider
from .veneconnect_js_provider import VeneConnectJSProvider
from .desaparecidos_terremoto import DesaparecidosTerremotoProvider

logger = logging.getLogger(__name__)

class DataSyncManager:
    def __init__(self):
        # Registration of providers and their mapping types
        self.providers = {
            'sos_venezuela': {
                'class': SOSVenezuelaProvider(),
                'types': [None]
            },
            'zonasegura': {
                'class': ZonasSeguraProvider(),
                'types': ['patients', 'desaparecidos', 'mapa_puntos']
            },
            'supabase': {
                'class': SupabaseProvider(),
                'types': ['buildings', 'damage_reports', 'necesidades', 'refugios', 'centros_acopio']
            },
            'venezuela_reporta': {
                'class': VenezuelaReportaProvider(),
                'types': [None]
            },
            'acopio_ve': {
                'class': AcopioVEProvider(),
                'types': [None]
            },
            'sheet2api': {
                'class': Sheet2APIProvider(),
                'types': [None]
            },
            'veneconnect': {
                'class': VeneConnectJSProvider(),
                'types': [None]
            },
            'desaparecidos_terremoto': {
                'class': DesaparecidosTerremotoProvider(),
                'types': [None]
            }
        }

    def run_full_sync(self):
        """Orchestrates the synchronization of all external data sources."""
        logger.info("Starting full external data synchronization...")
        
        for name, config in self.providers.items():
            provider = config['class']
            types = config['types']
            
            for m_type in types:
                try:
                    logger.info(f"Syncing {name} (type: {m_type or 'default'})...")
                    provider.sync(mapping_type=m_type)
                except Exception as e:
                    logger.error(f"Critical failure syncing {name} {m_type}: {e}")
        
        logger.info("External data synchronization completed.")

    def sync_all(self):
        """Backward compatibility for sync_all"""
        self.run_full_sync()

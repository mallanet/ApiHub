from abc import ABC, abstractmethod
from typing import TypedDict, List, Dict, Any, Callable, Optional
import logging

logger = logging.getLogger(__name__)

class NormalizedResult(TypedDict):
    """
    Common schema for search results across all providers.
    """
    title: str
    description: str
    location: str
    source_url: str
    category: str  # e.g., "Desaparecidos", "Centros de Acopio", "Hospitales", "Otros"
    result_type: str # e.g., "patient", "hospital", "location"
    metadata: Dict[str, Any]

class BaseSearchProvider(ABC):
    """
    Abstract base class for all search providers.
    Each provider must implement the search method to fetch and normalize data.
    """

    @abstractmethod
    async def search(self, query: str) -> List[NormalizedResult]:
        """
        Search for the given query and return a list of normalized results.

        Args:
            query (str): The search query.

        Returns:
            List[NormalizedResult]: A list of results following the NormalizedResult schema.
        """
        pass

    def _normalize(self, raw_data: Any, mapping_func: Callable[[Any], NormalizedResult]) -> Optional[NormalizedResult]:
        """
        Helper method to normalize raw data using a provided mapping function.

        Args:
            raw_data (Any): The raw data from the provider.
            mapping_func (Callable): A function that takes raw_data and returns a NormalizedResult.

        Returns:
            Optional[NormalizedResult]: The normalized result, or None if normalization fails.
        """
        try:
            return mapping_func(raw_data)
        except Exception as e:
            logger.error(f"Normalization failed for provider {self.__class__.__name__}: {e}")
            return None

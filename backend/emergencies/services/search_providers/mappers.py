from bs4 import BeautifulSoup
from typing import Dict, Any, List
from emergencies.services.search_providers.base import NormalizedResult

def map_heridos_venezuela(html_content: str) -> List[NormalizedResult]:
    """
    Parses HTML from heridosvenezuela.com and extracts search results.
    """
    soup = BeautifulSoup(html_content, 'html.parser')
    results = []
    
    # Look for records in the .records section
    records = soup.find_all('article', class_='record row')
    
    for record in records:
        try:
            # Person Name
            person_cell = record.find('span', class_='person-cell')
            name = person_cell.find('strong').text.strip() if person_cell and person_cell.find('strong') else "Unknown"
            
            # Other cells (Cedula, Edad, Hospital, Estado, Contacto)
            cells = record.find_all('span', attrs={"data-label": True})
            data = {cell.get('data-label'): cell.text.strip() for cell in cells}
            
            results.append({
                "title": name,
                "description": data.get('Estado', 'No status provided'),
                "location": data.get('Hospital', 'Unknown Hospital'),
                "source_url": "",
                "category": "Heridos",
                "result_type": "patient",
                "metadata": {
                    "cedula": data.get('Cedula'),
                    "edad": data.get('Edad'),
                    "contacto": data.get('Contacto'),
                    **data
                }
            })
        except Exception as e:
            continue
            
    return results

"""
Data enrichment service for firmographic and contact data.
"""
import logging
from typing import Dict, Any, Optional
from api_client import RobustAPIClient

logger = logging.getLogger(__name__)

class Enricher:
    """Handles data enrichment for firms."""

    def __init__(self, client: RobustAPIClient):
        self.client = client

    def fetch_firmographic(self, firm_id: str) -> Optional[Dict[str, Any]]:
        try:
            response = self.client.get(f"/firms/{firm_id}/firmographic")
            if not response:
                return None
            data = response.json()
            
            # Standardize schema inconsistencies
            num_lawyers = data.get("num_lawyers")
            if num_lawyers is None:
                num_lawyers = data.get("lawyer_count", 0)
                
            enriched = {
                "firm_id": data.get("firm_id", firm_id),
                "name": data.get("name", ""),
                "domain": data.get("domain", ""),
                "country": data.get("country", ""),
                "region": data.get("region", ""),
                "practice_areas": data.get("practice_areas", []),
                "employee_count": num_lawyers
            }
            return enriched
        except Exception as e:
            logger.error(f"Failed to fetch firmographic data for {firm_id}: {e}")
            return None

    def fetch_contact(self, firm_id: str) -> Optional[Dict[str, Any]]:
        try:
            response = self.client.get(f"/firms/{firm_id}/contact")
            if not response:
                return None
            return response.json()
        except Exception as e:
            logger.error(f"Failed to fetch contact data for {firm_id}: {e}")
            return None
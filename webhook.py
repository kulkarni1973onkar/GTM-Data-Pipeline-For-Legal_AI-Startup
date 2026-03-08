"""
Webhook client for firing events to downstream systems.
"""
import logging
from typing import Dict, Any
from api_client import RobustAPIClient

logger = logging.getLogger(__name__)

class WebhookClient:
    """Handles webhook delivery to external systems."""
    
    def __init__(self, config: Dict[str, Any]):
        webhook_cfg = config.get("apis", {}).get("webhooks", {})
        self.crm_url = webhook_cfg.get("crm_endpoint", "http://localhost:8000/webhooks/crm")
        self.email_url = webhook_cfg.get("email_endpoint", "http://localhost:8000/webhooks/email")
        
        timeout = webhook_cfg.get("timeout", 10)
        max_retries = webhook_cfg.get("max_retries", 2)
        
        self.api_client = RobustAPIClient(timeout=timeout, max_retries=max_retries)
        
    def fire_crm(self, payload: Dict[str, Any]) -> bool:
        return self._fire(self.crm_url, payload)

    def fire_email(self, payload: Dict[str, Any]) -> bool:
        return self._fire(self.email_url, payload)
        
    def _fire(self, url: str, payload: Dict[str, Any]) -> bool:
        """
        Fire webhook with payload to configured endpoints.
        """
        try:
            response = self.api_client.post(url, json=payload)
            if response and response.status_code in (200, 201, 202):
                return True
            return False
        except Exception as e:
            logger.error(f"Webhook delivery failed for {url}: {e}")
            return False

    def close(self):
        self.api_client.close()
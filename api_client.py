import time
import logging
from typing import Optional
import httpx

logger = logging.getLogger(__name__)

class RobustAPIClient:
    """
    HTTP Client wrapper implementing retry logic with exponential backoff 
    for 5xx errors and respecting 429 Retry-After headers.
    """
    def __init__(self, base_url: str = "", max_retries: int = 3, timeout: int = 30):
        self.base_url = base_url
        self.max_retries = max_retries
        self.timeout = timeout
        self.client = httpx.Client(timeout=timeout)

    def request(self, method: str, url: str, **kwargs) -> Optional[httpx.Response]:
        """
        Executes an HTTP request with automatic retries.
        """
        full_url = f"{self.base_url}{url}" if self.base_url and url.startswith("/") else url
        retries = 0
        backoff_factor = 2

        while retries <= self.max_retries:
            try:
                response = self.client.request(method, full_url, **kwargs)
                
                # Handle Rate Limits
                if response.status_code == 429:
                    retry_after = int(response.headers.get("Retry-After", 5))
                    logger.warning(f"Rate limited (429) on {full_url}. Waiting {retry_after}s.")
                    time.sleep(retry_after)
                    # Retry without incrementing retry count for rate limits
                    continue
                    
                response.raise_for_status()
                return response
                
            except httpx.HTTPStatusError as e:
                # Handle 5xx Server Errors
                if e.response.status_code >= 500:
                    wait_time = backoff_factor ** retries
                    logger.warning(f"Server error {e.response.status_code} on {full_url}. Retrying in {wait_time}s.")
                    time.sleep(wait_time)
                    retries += 1
                else:
                    logger.error(f"HTTP error {e.response.status_code} on {full_url}: {e.response.text}")
                    # Usually we want to raise 4xx errors instead of quietly returning None
                    raise e
                    
            except (httpx.TimeoutException, httpx.NetworkError) as e:
                # Handle connection issues
                wait_time = backoff_factor ** retries
                logger.warning(f"Network error/timeout on {full_url}. Retrying in {wait_time}s. Error: {e}")
                time.sleep(wait_time)
                retries += 1

        logger.error(f"Max retries ({self.max_retries}) exceeded for {full_url}.")
        # We can either raise an Exception or return None. 
        # Using raise to ensure pipeline handles complete failure properly.
        raise Exception(f"Max retries exceeded for {full_url}")

    def get(self, url: str, **kwargs) -> Optional[httpx.Response]:
        return self.request("GET", url, **kwargs)

    def post(self, url: str, **kwargs) -> Optional[httpx.Response]:
        return self.request("POST", url, **kwargs)

    def close(self):
        self.client.close()

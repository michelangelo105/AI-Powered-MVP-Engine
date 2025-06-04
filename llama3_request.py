import requests
import json
from typing import Optional
import time
import logging

logger = logging.getLogger(__name__)

class Llama3Client:
    def __init__(self, base_url: str = "http://localhost:11434", timeout: int = 300):
        self.base_url = base_url
        self.timeout = timeout
        self.model = "llama3"
    
    def query(self, prompt: str, max_retries: int = 3, retry_delay: int = 5) -> Optional[str]:
        """
        Query the Llama3 model with a prompt
        
        Args:
            prompt: The input prompt
            max_retries: Maximum number of retry attempts
            retry_delay: Delay between retries in seconds
            
        Returns:
            The model response or None if failed
        """
        url = f"{self.base_url}/api/generate"
        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": False
        }
        
        for attempt in range(max_retries):
            try:
                response = requests.post(
                    url,
                    json=payload,
                    timeout=self.timeout
                )
                response.raise_for_status()
                data = response.json()
                return data.get('response')
            except requests.exceptions.RequestException as e:
                logger.warning(f"Attempt {attempt + 1} failed: {e}")
                if attempt < max_retries - 1:
                    time.sleep(retry_delay)
                else:
                    logger.error(f"All retries failed for Llama3 query")
                    return None

def query_llama3(prompt: str) -> str:
    """Convenience function for backward compatibility"""
    client = Llama3Client()
    response = client.query(prompt)
    return response if response else json.dumps({"error": "Llama3 query failed"})
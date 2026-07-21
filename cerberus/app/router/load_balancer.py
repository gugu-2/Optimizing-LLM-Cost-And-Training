"""
Cerberus LLM Load Balancer
==========================
Handles distribution of LLM API requests across multiple backend GPUs
or inference servers (like vLLM or Ollama).

Features:
- Round-Robin routing
- Automatic dead-node skipping (basic health tracking)
"""

import logging
import httpx
import time
from typing import Optional

logger = logging.getLogger("cerberus.load_balancer")

class RoundRobinBalancer:
    def __init__(self):
        # Maps a generic model pool name (e.g., "llama-3") to a list of base URLs
        self.pools: dict[str, list[str]] = {}
        # Keeps track of the current index for each pool
        self._indices: dict[str, int] = {}
        # Simple dead node tracking: url -> timestamp when it died
        self._dead_nodes: dict[str, float] = {}
        # How long to wait before retrying a dead node (seconds)
        self.recovery_timeout = 30.0

    def register_pool(self, model_name: str, base_urls: list[str]):
        """Register a pool of backend URLs for a specific model."""
        self.pools[model_name] = base_urls
        self._indices[model_name] = 0
        logger.info(f"Registered Load Balancer pool '{model_name}' with {len(base_urls)} nodes.")

    def _is_dead(self, url: str) -> bool:
        if url not in self._dead_nodes:
            return False
        # If it's been dead longer than recovery_timeout, try it again
        if time.time() - self._dead_nodes[url] > self.recovery_timeout:
            del self._dead_nodes[url]
            return False
        return True

    def mark_dead(self, url: str):
        """Mark a node as dead after a failure."""
        logger.warning(f"[LOAD BALANCER] Marking node dead: {url}")
        self._dead_nodes[url] = time.time()

    def get_next_url(self, model_name: str) -> Optional[str]:
        """Get the next healthy URL for the given model pool using Round Robin."""
        if model_name not in self.pools or not self.pools[model_name]:
            return None

        urls = self.pools[model_name]
        n = len(urls)
        
        # Try to find a healthy node, checking up to N times
        for _ in range(n):
            idx = self._indices[model_name]
            # Advance index for next time
            self._indices[model_name] = (idx + 1) % n
            
            url = urls[idx]
            if not self._is_dead(url):
                return url
                
        # If all nodes are dead, return None
        logger.error(f"[LOAD BALANCER] All nodes are dead for pool '{model_name}'!")
        return None

# Singleton Load Balancer
balancer = RoundRobinBalancer()

# Pre-register some mock pools for Phase 3 testing
balancer.register_pool("os://llama-3", [
    "http://127.0.0.1:9001",
    "http://127.0.0.1:9002",
    "http://127.0.0.1:9003"
])

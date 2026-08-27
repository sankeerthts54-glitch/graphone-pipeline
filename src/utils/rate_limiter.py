"""Async token-bucket rate limiter."""

import asyncio
import time
from typing import Dict

class RateLimiter:
    """Token-bucket rate limiter."""
    
    def __init__(self, rate: float, burst: int):
        """Initialize the rate limiter.
        
        Args:
            rate: Tokens added per second.
            burst: Maximum token capacity.
        """
        self.rate = rate
        self.burst = burst
        self.tokens = float(burst)
        self.last_update = time.monotonic()
        self._lock = asyncio.Lock()
        
    async def acquire(self) -> None:
        """Wait until a token is available and consume it."""
        await self.acquire_many(1)
        
    async def acquire_many(self, n: int) -> None:
        """Wait until n tokens are available and consume them.
        
        Args:
            n: Number of tokens to consume.
        """
        if n > self.burst:
            raise ValueError(f"Cannot acquire {n} tokens (burst limit is {self.burst})")
            
        while True:
            async with self._lock:
                now = time.monotonic()
                elapsed = now - self.last_update
                self.tokens = min(float(self.burst), self.tokens + elapsed * self.rate)
                self.last_update = now
                
                if self.tokens >= n:
                    self.tokens -= n
                    return
                
                # Calculate sleep time needed for n tokens
                deficit = n - self.tokens
                sleep_time = deficit / self.rate
                
            await asyncio.sleep(sleep_time)

class DomainRateLimiter:
    """Per-domain rate limiter manager."""
    
    def __init__(self, default_rate: float, default_burst: int):
        """Initialize the domain rate limiter.
        
        Args:
            default_rate: Default tokens per second for unknown domains.
            default_burst: Default burst limit for unknown domains.
        """
        self.default_rate = default_rate
        self.default_burst = default_burst
        self.limiters: Dict[str, RateLimiter] = {}
        self._lock = asyncio.Lock()
        
    async def get_limiter(self, domain: str) -> RateLimiter:
        """Get or create a rate limiter for a domain.
        
        Args:
            domain: The domain string.
            
        Returns:
            RateLimiter: The rate limiter for the domain.
        """
        async with self._lock:
            if domain not in self.limiters:
                self.limiters[domain] = RateLimiter(self.default_rate, self.default_burst)
            return self.limiters[domain]
            
    async def acquire(self, domain: str) -> None:
        """Acquire a token for the given domain."""
        limiter = await self.get_limiter(domain)
        await limiter.acquire()

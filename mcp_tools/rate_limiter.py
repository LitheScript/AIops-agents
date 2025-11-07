"""Token bucket rate limiter."""
import time
from threading import Lock


class TokenBucket:
    """Simple token bucket rate limiter."""
    
    def __init__(self, rate_per_sec: float, capacity: int):
        """
        Initialize token bucket.
        
        Args:
            rate_per_sec: Tokens added per second
            capacity: Maximum bucket capacity
        """
        self.rate_per_sec = rate_per_sec
        self.capacity = capacity
        self.tokens = capacity
        self.last_update = time.time()
        self.lock = Lock()
    
    def consume(self, tokens: int = 1) -> bool:
        """
        Try to consume tokens from bucket.
        
        Args:
            tokens: Number of tokens to consume
            
        Returns:
            True if tokens were consumed, False if rate limited
        """
        with self.lock:
            now = time.time()
            elapsed = now - self.last_update
            
            # Add tokens based on elapsed time
            self.tokens = min(
                self.capacity,
                self.tokens + elapsed * self.rate_per_sec
            )
            self.last_update = now
            
            if self.tokens >= tokens:
                self.tokens -= tokens
                return True
            return False


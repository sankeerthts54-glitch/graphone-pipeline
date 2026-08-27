"""
Anti-bot evasion and stealth module.
Provides comprehensive strategies to avoid detection by Cloudflare, Datadome, etc.
"""
import random
import asyncio
from typing import Dict, Any, Optional
from src.utils.logger import get_logger

logger = get_logger(__name__)

class StealthConfig:
    """Anti-bot evasion configuration."""
    
    USER_AGENTS = [
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36",
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/118.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:109.0) Gecko/20100101 Firefox/121.0",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10.15; rv:109.0) Gecko/20100101 Firefox/120.0"
    ]

    def get_headers(self) -> Dict[str, str]:
        """Return random realistic headers."""
        return {
            "User-Agent": random.choice(self.USER_AGENTS),
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7",
            "Accept-Language": "en-US,en;q=0.9",
            "Accept-Encoding": "gzip, deflate, br",
            "Connection": "keep-alive",
            "Upgrade-Insecure-Requests": "1",
            "Sec-Fetch-Dest": "document",
            "Sec-Fetch-Mode": "navigate",
            "Sec-Fetch-Site": "none",
            "Sec-Fetch-User": "?1"
        }

    def get_random_delay(self, min_s: float = 1.0, max_s: float = 3.0) -> float:
        """Generate a human-like delay."""
        return random.uniform(min_s, max_s)

    async def stealth_request(self, session: Any, url: str, **kwargs) -> Any:
        """Make a request with stealth headers and random delay."""
        delay = self.get_random_delay()
        logger.debug(f"Sleeping for {delay:.2f}s before requesting {url}")
        await asyncio.sleep(delay)
        
        headers = kwargs.get('headers', {})
        headers.update(self.get_headers())
        kwargs['headers'] = headers
        
        return await session.get(url, **kwargs)

class PlaywrightScraper:
    """Async Playwright-based scraper for JS-rendered pages."""
    
    def __init__(self):
        try:
            import playwright
            self._has_playwright = True
        except ImportError:
            self._has_playwright = False
            logger.warning("Playwright is not installed. JS rendering will not be available.")

    async def get_page_content(self, url: str) -> Optional[str]:
        """Render JS and return HTML."""
        if not self._has_playwright:
            logger.error("Cannot render JS: Playwright is missing.")
            return None
            
        try:
            from playwright.async_api import async_playwright
            async with async_playwright() as p:
                browser = await p.chromium.launch(headless=True)
                # Stealth settings
                context = await browser.new_context(
                    user_agent=random.choice(StealthConfig.USER_AGENTS),
                    viewport={'width': random.randint(1280, 1920), 'height': random.randint(800, 1080)}
                )
                
                # Evasions
                await context.add_init_script("""
                    Object.defineProperty(navigator, 'webdriver', {
                        get: () => undefined
                    });
                """)
                
                page = await context.new_page()
                await page.goto(url, wait_until='networkidle')
                
                content = await page.content()
                await browser.close()
                return content
                
        except Exception as e:
            logger.error(f"Playwright error: {e}")
            return None

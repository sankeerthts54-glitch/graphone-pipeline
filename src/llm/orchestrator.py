"""
Multi-tier LLM fallback chain with rate limit handling.
"""
import asyncio
import json
from typing import Optional, Dict, Any

from config import GEMINI_API_KEY, GROQ_API_KEY, DEEPSEEK_API_KEY
from src.utils.http_client import HttpClient
from src.utils.logger import get_logger
from src.llm.schemas import build_extraction_prompt, parse_llm_response
from src.llm.chunker import ContentChunker
from src.storage.models import StartupEntity, ProductEntity, NewsEntity, JobEntity

logger = get_logger(__name__)

class LLMOrchestrator:
    """Multi-tier LLM fallback chain orchestrator."""

    def __init__(self, http_client: HttpClient):
        self.http_client = http_client
        self.chunker = ContentChunker(max_tokens=6000)
        self.call_stats = {'gemini': 0, 'groq': 0, 'deepseek': 0}
        self.failure_stats = {'gemini': 0, 'groq': 0, 'deepseek': 0}

    async def extract(self, raw_content: str, entity_type: str) -> Optional[Dict[str, Any]]:
        """Extract entity data from content using the LLM chain."""
        clean_content = self.chunker.extract_semantic_core(raw_content)
        truncated_content = self.chunker.smart_truncate(clean_content)
        prompt = build_extraction_prompt(entity_type, truncated_content)
        
        # 1. Try Gemini
        result = await self._try_model('gemini', prompt, self._call_gemini)
        if result:
            return result
            
        # 2. Try Groq
        logger.warning("Gemini failed, falling back to Groq")
        result = await self._try_model('groq', prompt, self._call_groq)
        if result:
            return result
            
        # 3. Try DeepSeek
        logger.warning("Groq failed, falling back to DeepSeek")
        result = await self._try_model('deepseek', prompt, self._call_deepseek)
        if result:
            return result
            
        logger.error(f"All LLMs failed to extract {entity_type}")
        return None

    async def _try_model(self, model_name: str, prompt: str, call_func) -> Optional[Dict[str, Any]]:
        """Try an individual model with retries."""
        for attempt in range(3):
            try:
                self.call_stats[model_name] += 1
                response_text = await call_func(prompt)
                parsed_data = parse_llm_response(response_text)
                return parsed_data
            except Exception as e:
                self.failure_stats[model_name] += 1
                logger.debug(f"{model_name} attempt {attempt+1} failed: {e}")
                await asyncio.sleep(1.5 ** attempt) # Exponential backoff
        return None

    async def _call_gemini(self, prompt: str) -> str:
        """Call Gemini Flash."""
        if not GEMINI_API_KEY:
            raise ValueError("GEMINI_API_KEY not set")
        
        url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={GEMINI_API_KEY}"
        payload = {
            "contents": [{"parts": [{"text": prompt}]}], 
            "generationConfig": {"responseMimeType": "application/json"}
        }
        
        async with self.http_client.session.post(url, json=payload) as resp:
            resp.raise_for_status()
            data = await resp.json()
            return data['candidates'][0]['content']['parts'][0]['text']

    async def _call_groq(self, prompt: str) -> str:
        """Call Groq Llama 3."""
        if not GROQ_API_KEY:
            raise ValueError("GROQ_API_KEY not set")
            
        url = "https://api.groq.com/openai/v1/chat/completions"
        headers = {"Authorization": f"Bearer {GROQ_API_KEY}"}
        payload = {
            "model": "llama-3.3-70b-versatile",
            "messages": [{"role": "user", "content": prompt}]
        }
        
        async with self.http_client.session.post(url, headers=headers, json=payload) as resp:
            resp.raise_for_status()
            data = await resp.json()
            return data['choices'][0]['message']['content']

    async def _call_deepseek(self, prompt: str) -> str:
        """Call DeepSeek."""
        if not DEEPSEEK_API_KEY:
            raise ValueError("DEEPSEEK_API_KEY not set")
            
        url = "https://api.deepseek.com/v1/chat/completions"
        headers = {"Authorization": f"Bearer {DEEPSEEK_API_KEY}"}
        payload = {
            "model": "deepseek-chat",
            "messages": [{"role": "user", "content": prompt}]
        }
        
        async with self.http_client.session.post(url, headers=headers, json=payload) as resp:
            resp.raise_for_status()
            data = await resp.json()
            return data['choices'][0]['message']['content']

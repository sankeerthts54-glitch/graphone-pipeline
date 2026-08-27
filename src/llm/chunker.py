"""
Content chunking module to avoid LLM context length limits.
"""
from typing import List, Optional
import bs4
try:
    import tiktoken
    HAS_TIKTOKEN = True
except ImportError:
    HAS_TIKTOKEN = False

class ContentChunker:
    """Intelligent content chunking to prevent 413 errors."""
    
    def __init__(self, max_tokens: int = 4000):
        self.max_tokens = max_tokens
        self._encoding = None
        if HAS_TIKTOKEN:
            try:
                self._encoding = tiktoken.get_encoding("cl100k_base")
            except Exception:
                pass

    def estimate_tokens(self, text: str) -> int:
        """Estimate token count."""
        if not text:
            return 0
        if self._encoding:
            return len(self._encoding.encode(text))
        return len(text) // 4

    def chunk_content(self, content: str, max_tokens: Optional[int] = None) -> List[str]:
        """Split content into chunks that fit within token limits."""
        limit = max_tokens or self.max_tokens
        if self.estimate_tokens(content) <= limit:
            return [content]
            
        chunks = []
        words = content.split()
        current_chunk = []
        current_len = 0
        
        # Simple word-based chunking fallback
        for word in words:
            word_tokens = len(word) // 4 + 1
            if current_len + word_tokens > limit:
                chunks.append(' '.join(current_chunk))
                current_chunk = [word]
                current_len = word_tokens
            else:
                current_chunk.append(word)
                current_len += word_tokens
                
        if current_chunk:
            chunks.append(' '.join(current_chunk))
            
        return chunks

    def smart_truncate(self, content: str, max_tokens: Optional[int] = None) -> str:
        """Intelligently truncate content preserving key parts."""
        limit = max_tokens or self.max_tokens
        if self.estimate_tokens(content) <= limit:
            return content
            
        paragraphs = [p.strip() for p in content.split('\n\n') if p.strip()]
        if not paragraphs:
            return content[:limit*4]
            
        kept_paragraphs = []
        current_tokens = 0
        
        # Keep first paragraph
        first_p = paragraphs.pop(0)
        kept_paragraphs.append(first_p)
        current_tokens += self.estimate_tokens(first_p)
        
        # Keep last paragraph if possible
        last_p = ""
        if paragraphs:
            last_p = paragraphs.pop(-1)
            last_tokens = self.estimate_tokens(last_p)
            if current_tokens + last_tokens < limit:
                current_tokens += last_tokens
            else:
                last_p = ""
                
        # Fill in the middle
        for p in paragraphs:
            p_tokens = self.estimate_tokens(p)
            if current_tokens + p_tokens > limit:
                break
            kept_paragraphs.append(p)
            current_tokens += p_tokens
            
        if last_p:
            kept_paragraphs.append(last_p)
            
        return '\n\n'.join(kept_paragraphs)

    def extract_semantic_core(self, html_content: str) -> str:
        """Strip HTML to semantic core text."""
        if not html_content:
            return ""
            
        try:
            soup = bs4.BeautifulSoup(html_content, 'html.parser')
            
            # Remove useless tags
            for element in soup(["script", "style", "nav", "footer", "aside", "header", "iframe", "noscript"]):
                element.decompose()
                
            # Extract text
            text = soup.get_text(separator='\n\n', strip=True)
            return text
        except Exception:
            # Fallback if parsing fails
            return html_content

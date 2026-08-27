"""
Prompt templates and schemas for LLM extraction.
"""
import json
import re
from typing import Dict, Any

STARTUP_EXTRACTION_PROMPT = """
You are an expert data extractor. Extract startup entity information from the following text.
Return ONLY valid JSON matching the StartupEntity schema. 
Do not hallucinate data. If a field is missing, return null or an empty list/string as appropriate.

Expected Schema (StartupEntity):
{
  "name": "string (required)",
  "website": "string",
  "description": "string",
  "founded_year": "integer",
  "founders": ["string"],
  "funding_total": "string"
}

Example Output:
{
  "name": "OpenAI",
  "website": "https://openai.com",
  "description": "AI research and deployment company.",
  "founded_year": 2015,
  "founders": ["Sam Altman", "Greg Brockman"],
  "funding_total": "$11.3B"
}

Text to extract from:
{raw_content}
"""

PRODUCT_EXTRACTION_PROMPT = """
You are an expert data extractor. Extract product information from the following text.
Return ONLY valid JSON matching the ProductEntity schema.
Do not hallucinate data. If a field is missing, return null or an empty list/string as appropriate.

Expected Schema (ProductEntity):
{
  "name": "string (required)",
  "company_name": "string",
  "description": "string",
  "launch_date": "string",
  "features": ["string"]
}

Text to extract from:
{raw_content}
"""

NEWS_EXTRACTION_PROMPT = """
You are an expert data extractor. Extract news article information from the following text.
Return ONLY valid JSON matching the NewsEntity schema.
Do not hallucinate data. If a field is missing, return null or an empty list/string as appropriate.

Expected Schema (NewsEntity):
{
  "title": "string (required)",
  "publication_date": "string",
  "source": "string",
  "summary": "string",
  "mentioned_startups": ["string"]
}

Text to extract from:
{raw_content}
"""

JOB_EXTRACTION_PROMPT = """
You are an expert data extractor. Extract job posting information from the following text.
Return ONLY valid JSON matching the JobEntity schema.
Do not hallucinate data. If a field is missing, return null or an empty list/string as appropriate.

Expected Schema (JobEntity):
{
  "title": "string (required)",
  "company_name": "string",
  "location": "string",
  "description": "string",
  "requirements": ["string"]
}

Text to extract from:
{raw_content}
"""

ENTITY_RESOLUTION_PROMPT = """
You are an expert data extractor. Resolve the entity names to their canonical forms.
Return ONLY valid JSON matching the EntityResolution schema.

Expected Schema:
{
  "canonical_name": "string"
}

Text to extract from:
{raw_content}
"""

def build_extraction_prompt(entity_type: str, raw_content: str) -> str:
    """Builds the extraction prompt based on entity type."""
    prompts = {
        'STARTUP': STARTUP_EXTRACTION_PROMPT,
        'PRODUCT': PRODUCT_EXTRACTION_PROMPT,
        'NEWS': NEWS_EXTRACTION_PROMPT,
        'JOB': JOB_EXTRACTION_PROMPT,
        'RESOLUTION': ENTITY_RESOLUTION_PROMPT
    }
    
    template = prompts.get(entity_type.upper())
    if not template:
        raise ValueError(f"Unknown entity type: {entity_type}")
        
    return template.replace("{raw_content}", raw_content)

def parse_llm_response(response_text: str) -> Dict[str, Any]:
    """Parses JSON from LLM response, handling markdown blocks."""
    if not response_text:
        return {}
        
    # Try finding JSON block in markdown
    match = re.search(r'```(?:json)?\s*(.*?)\s*```', response_text, re.DOTALL)
    if match:
        json_str = match.group(1)
    else:
        json_str = response_text.strip()
        
    try:
        return json.loads(json_str)
    except json.JSONDecodeError:
        # Fallback for messy output
        try:
            start = json_str.find('{')
            end = json_str.rfind('}') + 1
            if start != -1 and end != -1:
                return json.loads(json_str[start:end])
        except Exception:
            pass
        raise ValueError("Could not parse JSON from LLM response.")

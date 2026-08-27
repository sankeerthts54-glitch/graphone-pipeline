"""
Deterministic entity resolution engine.
"""
import re
from typing import Tuple, List, Dict
try:
    from rapidfuzz import process, fuzz
except ImportError:
    process = None
    fuzz = None

from src.resolver.seed_data import CANONICAL_STARTUPS, CANONICAL_PRODUCTS
from src.storage.models import EntityMapping

class EntityResolver:
    """Entity resolution engine."""
    
    def __init__(self):
        self._startup_map: Dict[str, str] = {}
        for canonical, aliases in CANONICAL_STARTUPS.items():
            self._startup_map[canonical.lower()] = canonical
            for alias in aliases:
                self._startup_map[alias.lower()] = canonical

        self._legal_suffixes = [
            r'\binc\.\b', r'\binc\b', r'\bltd\.\b', r'\bltd\b',
            r'\bllc\b', r'\bpbc\b', r'\bcorp\.\b', r'\bcorp\b',
            r'\bco\.\b', r'\bco\b', r'\bl\.p\.\b', r'\bgmbh\b', r'\bs\.a\.\b'
        ]

    def _normalize(self, name: str) -> str:
        """Normalize an entity name."""
        name = name.strip().lower()
        for suffix in self._legal_suffixes:
            name = re.sub(suffix, '', name)
        name = re.sub(r'[^a-z0-9\s]', '', name)
        name = re.sub(r'\s+', ' ', name).strip()
        return name

    def resolve(self, raw_name: str, entity_type: str = 'STARTUP') -> Tuple[str, float, str]:
        """Resolve entity name to canonical form."""
        if not raw_name:
            return ("", 0.0, 'unresolved')

        if entity_type == 'STARTUP':
            # 1. Exact match against aliases
            lower_name = raw_name.lower()
            if lower_name in self._startup_map:
                return (self._startup_map[lower_name], 1.0, 'exact_alias')
                
            # 2. Normalized exact match
            norm_name = self._normalize(raw_name)
            for key, canonical in self._startup_map.items():
                if norm_name == self._normalize(key):
                    return (canonical, 0.95, 'normalized_exact')
                    
            # 3. Fuzzy match
            if process and fuzz:
                keys = list(self._startup_map.keys())
                match = process.extractOne(norm_name, keys, scorer=fuzz.WRatio)
                if match:
                    best_match, score, _ = match
                    if score >= 85:
                        return (self._startup_map[best_match], score/100, 'fuzzy')
        
        # 4. No match
        return (raw_name.title(), 0.0, 'unresolved')

    def resolve_batch(self, names: List[str], entity_type: str = 'STARTUP') -> List[EntityMapping]:
        """Resolve a batch of names."""
        results = []
        for name in names:
            canonical, conf, method = self.resolve(name, entity_type)
            results.append(EntityMapping(
                raw_name=name,
                canonical_name=canonical,
                entity_type=entity_type,
                confidence=conf,
                method=method,
            ))
        return results

    def add_canonical(self, name: str, aliases: List[str]):
        """Add to runtime cache."""
        self._startup_map[name.lower()] = name
        for alias in aliases:
            self._startup_map[alias.lower()] = name

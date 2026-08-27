"""Tests for entity resolution."""

import pytest
from src.resolver.entity_resolver import EntityResolver
from src.storage.models import EntityMapping


@pytest.fixture
def resolver():
    res = EntityResolver()
    # Add a fake one for testing if not already in CANONICAL_STARTUPS
    res.add_canonical("Test Startup", ["test_startup", "Test Startup Inc", "test"])
    return res


def test_exact_alias_match(resolver):
    canonical, conf, method = resolver.resolve("test_startup")
    assert canonical == "Test Startup"
    assert conf == 1.0
    assert method == "exact_alias"


def test_normalized_match(resolver):
    canonical, conf, method = resolver.resolve("Test Startup, Inc.")
    assert canonical == "Test Startup"
    assert conf == 0.95
    assert method == "normalized_exact"


def test_fuzzy_match(resolver):
    # Depending on rapidfuzz, this might match. If rapidfuzz is missing, it falls back to unresolved.
    canonical, conf, method = resolver.resolve("test strtup")
    if method == "fuzzy":
        assert canonical == "Test Startup"
        assert conf > 0.8
    else:
        assert method == "unresolved"


def test_no_match_returns_cleaned(resolver):
    canonical, conf, method = resolver.resolve("Unknown Startup, LLC")
    assert canonical == "Unknown Startup, Llc"
    assert conf == 0.0
    assert method == "unresolved"


def test_legal_suffix_removal(resolver):
    norm = resolver._normalize("Company Name Inc.")
    assert "inc" not in norm
    assert norm == "company name"


def test_batch_resolution(resolver):
    results = resolver.resolve_batch(["test_startup", "Unknown Corp"])
    assert len(results) == 2
    
    assert isinstance(results[0], EntityMapping)
    assert results[0].raw_name == "test_startup"
    assert results[0].canonical_name == "Test Startup"
    
    assert results[1].raw_name == "Unknown Corp"
    assert results[1].method == "unresolved"

"""Tests for content chunker."""

import pytest
from src.llm.chunker import ContentChunker


@pytest.fixture
def chunker():
    return ContentChunker(max_tokens=50)


def test_estimate_tokens(chunker):
    text = "This is a short test sentence."
    # 6 words, approx 6-10 tokens depending on tiktoken
    tokens = chunker.estimate_tokens(text)
    assert tokens > 0


def test_chunk_content(chunker):
    text = "Word " * 200  # Should be ~200+ tokens, exceeding 50
    chunks = chunker.chunk_content(text)
    assert len(chunks) > 1
    for chunk in chunks:
        assert chunker.estimate_tokens(chunk) <= chunker.max_tokens + 5  # Allow slight overlap/margin


def test_smart_truncate(chunker):
    text = "First paragraph.\n\n" + ("Middle paragraph text. " * 50) + "\n\nLast paragraph."
    # Should keep first and last if possible, drop middle
    truncated = chunker.smart_truncate(text)
    assert len(truncated) < len(text)
    assert "First paragraph." in truncated
    assert chunker.estimate_tokens(truncated) <= chunker.max_tokens + 10


def test_extract_semantic_core(chunker):
    html = '''
    <html>
        <head><title>Test</title><style>body {color: red;}</style></head>
        <body>
            <header>Menu</header>
            <nav>Links</nav>
            <main>
                <h1>Article Title</h1>
                <p>This is the important content.</p>
            </main>
            <footer>Copyright 2026</footer>
            <script>alert("hi");</script>
        </body>
    </html>
    '''
    text = chunker.extract_semantic_core(html)
    assert "Article Title" in text
    assert "This is the important content." in text
    # Excluded tags should not be in the output
    assert "body {color: red;}" not in text
    assert "alert(" not in text
    assert "Menu" not in text
    assert "Links" not in text
    assert "Copyright 2026" not in text


def test_empty_input(chunker):
    assert chunker.chunk_content("") == [""]
    assert chunker.smart_truncate("") == ""
    assert chunker.extract_semantic_core("") == ""

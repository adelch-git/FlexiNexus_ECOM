"""
Tests for Text Transform.

Tests HTML/Markdown conversion, text normalization, truncation.
NO MOCKS - Real text processing only.
"""

import pytest

from flexinexus.packs.ecommerce.transforms.text import (
    html_to_text,
    markdown_to_html,
    normalize_whitespace,
    truncate_text,
    wrap_text,
    clean_text,
    slugify,
)


# ============================================================================
# HTML TO TEXT TESTS
# ============================================================================

class TestHtmlToText:
    """Test HTML to text conversion."""
    
    def test_simple_html(self):
        """Test simple HTML conversion."""
        html = "<p>Hello world</p>"
        result = html_to_text(html)
        assert result == "Hello world"
    
    def test_html_with_bold(self):
        """Test HTML with bold tags."""
        html = "<p>Hello <b>world</b>!</p>"
        result = html_to_text(html)
        assert result == "Hello world!"
    
    def test_html_with_multiple_tags(self):
        """Test HTML with multiple tags."""
        html = "<div><p>Hello <strong>world</strong>!</p><p>How are <em>you</em>?</p></div>"
        result = html_to_text(html)
        assert "Hello world!" in result
        assert "How are you?" in result
    
    def test_html_with_links(self):
        """Test HTML with links."""
        html = '<p>Visit <a href="https://example.com">our site</a></p>'
        result = html_to_text(html)
        assert result == "Visit our site"
    
    def test_html_with_lists(self):
        """Test HTML with lists."""
        html = "<ul><li>Item 1</li><li>Item 2</li><li>Item 3</li></ul>"
        result = html_to_text(html)
        assert "Item 1" in result
        assert "Item 2" in result
        assert "Item 3" in result
    
    def test_html_entities(self):
        """Test HTML entities conversion."""
        html = "<p>Price: $100 &amp; free shipping</p>"
        result = html_to_text(html)
        assert "Price: $100 & free shipping" in result
    
    def test_html_nbsp(self):
        """Test non-breaking space conversion."""
        html = "<p>Hello&nbsp;world</p>"
        result = html_to_text(html)
        assert "Hello world" in result
    
    def test_html_script_tags_removed(self):
        """Test that script tags are removed."""
        html = "<p>Hello</p><script>alert('test')</script><p>world</p>"
        result = html_to_text(html)
        assert "alert" not in result
        assert "Hello" in result
        assert "world" in result
    
    def test_empty_html(self):
        """Test empty HTML."""
        result = html_to_text("")
        assert result == ""
    
    def test_html_preserve_newlines(self):
        """Test preserving newlines."""
        html = "<div>Line 1</div><div>Line 2</div>"
        result = html_to_text(html, preserve_newlines=True)
        assert "Line 1" in result
        assert "Line 2" in result


# ============================================================================
# MARKDOWN TO HTML TESTS
# ============================================================================

class TestMarkdownToHtml:
    """Test Markdown to HTML conversion."""
    
    def test_markdown_header_h1(self):
        """Test H1 header conversion."""
        md = "# Hello"
        result = markdown_to_html(md)
        assert "<h1>Hello</h1>" in result
    
    def test_markdown_header_h2(self):
        """Test H2 header conversion."""
        md = "## Hello"
        result = markdown_to_html(md)
        assert "<h2>Hello</h2>" in result
    
    def test_markdown_header_h3(self):
        """Test H3 header conversion."""
        md = "### Hello"
        result = markdown_to_html(md)
        assert "<h3>Hello</h3>" in result
    
    def test_markdown_bold(self):
        """Test bold conversion."""
        md = "**bold text**"
        result = markdown_to_html(md)
        assert "<strong>bold text</strong>" in result
    
    def test_markdown_italic(self):
        """Test italic conversion."""
        md = "*italic text*"
        result = markdown_to_html(md)
        assert "<em>italic text</em>" in result
    
    def test_markdown_link(self):
        """Test link conversion."""
        md = "[Google](https://google.com)"
        result = markdown_to_html(md)
        assert '<a href="https://google.com">Google</a>' in result
    
    def test_markdown_mixed(self):
        """Test mixed Markdown."""
        md = "# Title\n\nThis is **bold** and *italic*."
        result = markdown_to_html(md)
        assert "<h1>Title</h1>" in result
        assert "<strong>bold</strong>" in result
        assert "<em>italic</em>" in result
    
    def test_empty_markdown(self):
        """Test empty Markdown."""
        result = markdown_to_html("")
        assert result == ""


# ============================================================================
# WHITESPACE NORMALIZATION TESTS
# ============================================================================

class TestNormalizeWhitespace:
    """Test whitespace normalization."""
    
    def test_multiple_spaces(self):
        """Test collapsing multiple spaces."""
        text = "Hello    world"
        result = normalize_whitespace(text)
        assert result == "Hello world"
    
    def test_leading_trailing_spaces(self):
        """Test removing leading/trailing spaces."""
        text = "  Hello world  "
        result = normalize_whitespace(text)
        assert result == "Hello world"
    
    def test_tabs_and_newlines(self):
        """Test normalizing tabs and newlines."""
        text = "Hello\t\tworld\n\ntest"
        result = normalize_whitespace(text)
        assert result == "Hello world test"
    
    def test_preserve_newlines(self):
        """Test preserving newlines."""
        text = "Line 1\n\nLine 2"
        result = normalize_whitespace(text, preserve_newlines=True)
        assert "Line 1" in result
        assert "Line 2" in result
    
    def test_empty_text(self):
        """Test empty text."""
        result = normalize_whitespace("")
        assert result == ""


# ============================================================================
# TEXT TRUNCATION TESTS
# ============================================================================

class TestTruncateText:
    """Test text truncation."""
    
    def test_truncate_simple(self):
        """Test simple truncation."""
        text = "Hello world this is a test"
        result = truncate_text(text, 15)
        assert len(result) <= 15
        assert result.endswith("...")
    
    def test_truncate_word_boundary(self):
        """Test truncation at word boundary."""
        text = "Hello world this is a test"
        result = truncate_text(text, 15, word_boundary=True)
        assert result == "Hello world..."
    
    def test_truncate_no_word_boundary(self):
        """Test truncation without word boundary."""
        text = "Hello world this is a test"
        result = truncate_text(text, 15, word_boundary=False)
        assert len(result) == 15
        assert result.endswith("...")
    
    def test_truncate_custom_ellipsis(self):
        """Test truncation with custom ellipsis."""
        text = "Hello world this is a test"
        result = truncate_text(text, 15, ellipsis="…")
        assert result.endswith("…")
    
    def test_truncate_short_text(self):
        """Test truncation of text shorter than max_length."""
        text = "Hello"
        result = truncate_text(text, 15)
        assert result == "Hello"
    
    def test_empty_text(self):
        """Test empty text."""
        result = truncate_text("", 15)
        assert result == ""


# ============================================================================
# WORD WRAPPING TESTS
# ============================================================================

class TestWrapText:
    """Test word wrapping."""
    
    def test_wrap_simple(self):
        """Test simple word wrapping."""
        text = "This is a very long line that needs to be wrapped"
        result = wrap_text(text, 20)
        lines = result.split('\n')
        assert all(len(line) <= 20 for line in lines)
    
    def test_wrap_with_indent(self):
        """Test wrapping with indentation."""
        text = "This is a very long line that needs to be wrapped"
        result = wrap_text(text, 20, indent="  ")
        lines = result.split('\n')
        # First line should not be indented
        assert not lines[0].startswith("  ")
        # Subsequent lines should be indented
        if len(lines) > 1:
            assert lines[1].startswith("  ")
    
    def test_empty_text(self):
        """Test empty text."""
        result = wrap_text("", 20)
        assert result == ""


# ============================================================================
# TEXT CLEANING TESTS
# ============================================================================

class TestCleanText:
    """Test text cleaning."""
    
    def test_remove_control_chars(self):
        """Test removing control characters."""
        text = "Hello\x00World"
        result = clean_text(text)
        assert result == "HelloWorld"
    
    def test_preserve_newlines_tabs(self):
        """Test preserving newlines and tabs."""
        text = "Hello\nWorld\tTest"
        result = clean_text(text)
        assert "\n" in result
        assert "\t" in result
    
    def test_empty_text(self):
        """Test empty text."""
        result = clean_text("")
        assert result == ""


# ============================================================================
# SLUGIFY TESTS
# ============================================================================

class TestSlugify:
    """Test slugify."""
    
    def test_slugify_simple(self):
        """Test simple slugify."""
        text = "Hello World"
        result = slugify(text)
        assert result == "hello-world"
    
    def test_slugify_with_numbers(self):
        """Test slugify with numbers."""
        text = "Product Name 123"
        result = slugify(text)
        assert result == "product-name-123"
    
    def test_slugify_special_chars(self):
        """Test slugify with special characters."""
        text = "Hello, World! How are you?"
        result = slugify(text)
        assert result == "hello-world-how-are-you"
    
    def test_slugify_custom_separator(self):
        """Test slugify with custom separator."""
        text = "Hello World"
        result = slugify(text, separator="_")
        assert result == "hello_world"
    
    def test_slugify_uppercase(self):
        """Test slugify without lowercase."""
        text = "Hello World"
        result = slugify(text, lowercase=False)
        assert result == "Hello-World"
    
    def test_slugify_multiple_spaces(self):
        """Test slugify with multiple spaces."""
        text = "Hello    World"
        result = slugify(text)
        assert result == "hello-world"
    
    def test_empty_text(self):
        """Test empty text."""
        result = slugify("")
        assert result == ""


# ============================================================================
# REAL-WORLD SCENARIOS
# ============================================================================

class TestRealWorldScenarios:
    """Test real-world e-commerce scenarios."""
    
    def test_product_description_html_to_text(self):
        """Test converting product description from HTML to text."""
        html = """
        <div class="description">
            <h2>Product Features</h2>
            <ul>
                <li>High quality</li>
                <li>Durable</li>
                <li>Affordable</li>
            </ul>
            <p>Buy now and get <strong>20% off</strong>!</p>
        </div>
        """
        result = html_to_text(html)
        
        assert "Product Features" in result
        assert "High quality" in result
        assert "20% off" in result
    
    def test_product_title_truncate(self):
        """Test truncating product title for display."""
        title = "Premium Wireless Bluetooth Headphones with Noise Cancellation and 30-Hour Battery Life"
        result = truncate_text(title, 50)
        
        assert len(result) <= 50
        assert result.endswith("...")
    
    def test_product_url_slug(self):
        """Test creating URL slug from product name."""
        product_name = "Premium Wireless Headphones - Black"
        slug = slugify(product_name)
        
        assert slug == "premium-wireless-headphones-black"
    
    def test_normalize_product_description(self):
        """Test normalizing product description."""
        description = "  This   is  a   great    product!  \n\n  Buy   now!  "
        result = normalize_whitespace(description)
        
        assert result == "This is a great product! Buy now!"
    
    def test_meta_description_truncate(self):
        """Test truncating meta description for SEO."""
        description = "This is a premium wireless Bluetooth headphone with active noise cancellation, 30-hour battery life, and superior sound quality. Perfect for music lovers and professionals."
        result = truncate_text(description, 160, word_boundary=True)
        
        assert len(result) <= 160


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])


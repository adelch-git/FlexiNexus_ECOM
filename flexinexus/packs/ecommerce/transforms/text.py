"""
Text Transformation Utilities for E-commerce Pack.

Production-ready text transformations for product data.

Features:
- HTML to plain text conversion
- Markdown to HTML conversion
- Whitespace normalization
- Text truncation with ellipsis
- Smart word wrapping
- Character encoding handling
"""

from __future__ import annotations

import html
import re
from typing import Optional
from html.parser import HTMLParser


# ============================================================================
# HTML TO TEXT CONVERTER
# ============================================================================

class HTMLToTextParser(HTMLParser):
    """
    HTML to plain text parser.
    
    Strips HTML tags while preserving text content.
    Handles common HTML entities.
    """
    
    def __init__(self):
        super().__init__()
        self.text_parts = []
        self.skip_tags = {'script', 'style', 'head'}
        self.current_tag = None
    
    def handle_starttag(self, tag, attrs):
        """Handle opening tags."""
        self.current_tag = tag.lower()
        
        # Add newlines for block elements
        if tag.lower() in {'p', 'div', 'br', 'li', 'tr', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6'}:
            self.text_parts.append('\n')
    
    def handle_endtag(self, tag):
        """Handle closing tags."""
        # Add newlines for block elements
        if tag.lower() in {'p', 'div', 'li', 'tr', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6'}:
            self.text_parts.append('\n')
        
        self.current_tag = None
    
    def handle_data(self, data):
        """Handle text data."""
        # Skip content in script/style tags
        if self.current_tag in self.skip_tags:
            return
        
        # Add text
        self.text_parts.append(data)
    
    def handle_entityref(self, name):
        """Handle HTML entities like &nbsp;."""
        # Convert common entities
        entity_map = {
            'nbsp': ' ',
            'lt': '<',
            'gt': '>',
            'amp': '&',
            'quot': '"',
            'apos': "'",
        }
        
        char = entity_map.get(name.lower())
        if char:
            self.text_parts.append(char)
        else:
            # Try to convert using html.unescape
            try:
                self.text_parts.append(html.unescape(f'&{name};'))
            except:
                pass
    
    def handle_charref(self, name):
        """Handle character references like &#160;."""
        try:
            if name.startswith('x'):
                # Hexadecimal
                char = chr(int(name[1:], 16))
            else:
                # Decimal
                char = chr(int(name))
            self.text_parts.append(char)
        except:
            pass
    
    def get_text(self) -> str:
        """Get extracted text."""
        return ''.join(self.text_parts)


def html_to_text(html_content: str, preserve_newlines: bool = True) -> str:
    """
    Convert HTML to plain text.
    
    Args:
        html_content: HTML string
        preserve_newlines: Preserve newlines from block elements (default: True)
    
    Returns:
        Plain text string
    
    Examples:
        >>> html_to_text("<p>Hello <b>world</b>!</p>")
        'Hello world!'
        >>> html_to_text("<div>Line 1</div><div>Line 2</div>")
        'Line 1\\nLine 2'
    """
    if not html_content:
        return ""
    
    # Parse HTML
    parser = HTMLToTextParser()
    try:
        parser.feed(html_content)
    except Exception:
        # Fallback: simple regex strip
        text = re.sub(r'<[^>]+>', '', html_content)
        return normalize_whitespace(text)
    
    # Get text
    text = parser.get_text()
    
    # Normalize whitespace
    if preserve_newlines:
        # Preserve newlines but normalize spaces
        lines = text.split('\n')
        lines = [' '.join(line.split()) for line in lines]
        text = '\n'.join(line for line in lines if line)
    else:
        text = normalize_whitespace(text)
    
    return text.strip()


# ============================================================================
# MARKDOWN TO HTML CONVERTER
# ============================================================================

def markdown_to_html(markdown_text: str, simple: bool = True) -> str:
    """
    Convert Markdown to HTML (simple implementation).
    
    Supports:
    - Headers (# ## ###)
    - Bold (**text**)
    - Italic (*text*)
    - Links ([text](url))
    - Line breaks
    
    Args:
        markdown_text: Markdown string
        simple: Use simple conversion (default: True)
    
    Returns:
        HTML string
    
    Examples:
        >>> markdown_to_html("# Hello")
        '<h1>Hello</h1>'
        >>> markdown_to_html("**bold** and *italic*")
        '<strong>bold</strong> and <em>italic</em>'
    """
    if not markdown_text:
        return ""
    
    html_text = markdown_text
    
    # Headers
    html_text = re.sub(r'^### (.+)$', r'<h3>\1</h3>', html_text, flags=re.MULTILINE)
    html_text = re.sub(r'^## (.+)$', r'<h2>\1</h2>', html_text, flags=re.MULTILINE)
    html_text = re.sub(r'^# (.+)$', r'<h1>\1</h1>', html_text, flags=re.MULTILINE)
    
    # Bold
    html_text = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', html_text)
    
    # Italic
    html_text = re.sub(r'\*(.+?)\*', r'<em>\1</em>', html_text)
    
    # Links
    html_text = re.sub(r'\[(.+?)\]\((.+?)\)', r'<a href="\2">\1</a>', html_text)
    
    # Line breaks (double newline = paragraph)
    if simple:
        paragraphs = html_text.split('\n\n')
        paragraphs = [f'<p>{p.strip()}</p>' for p in paragraphs if p.strip()]
        html_text = '\n'.join(paragraphs)
    
    return html_text


# ============================================================================
# WHITESPACE NORMALIZATION
# ============================================================================

def normalize_whitespace(text: str, preserve_newlines: bool = False) -> str:
    """
    Normalize whitespace in text.
    
    - Collapses multiple spaces to single space
    - Removes leading/trailing whitespace
    - Optionally preserves newlines
    
    Args:
        text: Input text
        preserve_newlines: Preserve newlines (default: False)
    
    Returns:
        Normalized text
    
    Examples:
        >>> normalize_whitespace("  Hello   world  ")
        'Hello world'
        >>> normalize_whitespace("Line 1\\n\\nLine 2", preserve_newlines=True)
        'Line 1\\nLine 2'
    """
    if not text:
        return ""
    
    if preserve_newlines:
        # Normalize each line separately
        lines = text.split('\n')
        lines = [' '.join(line.split()) for line in lines]
        return '\n'.join(line for line in lines if line)
    else:
        # Collapse all whitespace
        return ' '.join(text.split())


# ============================================================================
# TEXT TRUNCATION
# ============================================================================

def truncate_text(
    text: str,
    max_length: int,
    ellipsis: str = "...",
    word_boundary: bool = True
) -> str:
    """
    Truncate text to maximum length.
    
    Args:
        text: Input text
        max_length: Maximum length (including ellipsis)
        ellipsis: Ellipsis string (default: "...")
        word_boundary: Truncate at word boundary (default: True)
    
    Returns:
        Truncated text
    
    Examples:
        >>> truncate_text("Hello world this is a test", 15)
        'Hello world...'
        >>> truncate_text("Hello world this is a test", 15, word_boundary=False)
        'Hello world ...'
    """
    if not text:
        return ""
    
    if len(text) <= max_length:
        return text
    
    # Calculate available length (minus ellipsis)
    available_length = max_length - len(ellipsis)
    
    if available_length <= 0:
        return ellipsis[:max_length]
    
    if word_boundary:
        # Truncate at word boundary
        truncated = text[:available_length]
        
        # Find last space
        last_space = truncated.rfind(' ')
        
        if last_space > 0:
            truncated = truncated[:last_space]
        
        return truncated + ellipsis
    else:
        # Simple truncation
        return text[:available_length] + ellipsis


# ============================================================================
# SMART WORD WRAPPING
# ============================================================================

def wrap_text(text: str, width: int = 80, indent: str = "") -> str:
    """
    Wrap text to specified width.
    
    Args:
        text: Input text
        width: Maximum line width (default: 80)
        indent: Indentation for wrapped lines (default: "")
    
    Returns:
        Wrapped text
    
    Examples:
        >>> wrap_text("This is a very long line that needs to be wrapped", 20)
        'This is a very long\\nline that needs to\\nbe wrapped'
    """
    if not text:
        return ""
    
    words = text.split()
    lines = []
    current_line = []
    current_length = 0
    
    for word in words:
        word_length = len(word)
        
        # Check if adding this word would exceed width
        if current_length + word_length + len(current_line) > width:
            # Start new line
            if current_line:
                lines.append(' '.join(current_line))
                current_line = [word]
                current_length = word_length
            else:
                # Word is longer than width, add it anyway
                lines.append(word)
        else:
            current_line.append(word)
            current_length += word_length
    
    # Add remaining words
    if current_line:
        lines.append(' '.join(current_line))
    
    # Apply indentation
    if indent:
        lines = [indent + line if i > 0 else line for i, line in enumerate(lines)]
    
    return '\n'.join(lines)


# ============================================================================
# CHARACTER ENCODING
# ============================================================================

def clean_text(text: str, remove_control_chars: bool = True) -> str:
    """
    Clean text by removing unwanted characters.
    
    Args:
        text: Input text
        remove_control_chars: Remove control characters (default: True)
    
    Returns:
        Cleaned text
    
    Examples:
        >>> clean_text("Hello\\x00World")
        'HelloWorld'
    """
    if not text:
        return ""
    
    if remove_control_chars:
        # Remove control characters (except newline, tab, carriage return)
        text = ''.join(char for char in text if ord(char) >= 32 or char in '\n\t\r')
    
    return text


def slugify(text: str, separator: str = "-", lowercase: bool = True) -> str:
    """
    Convert text to URL-friendly slug.
    
    Args:
        text: Input text
        separator: Separator character (default: "-")
        lowercase: Convert to lowercase (default: True)
    
    Returns:
        Slug string
    
    Examples:
        >>> slugify("Hello World!")
        'hello-world'
        >>> slugify("Product Name 123")
        'product-name-123'
    """
    if not text:
        return ""
    
    # Convert to lowercase
    if lowercase:
        text = text.lower()
    
    # Replace non-alphanumeric with separator
    text = re.sub(r'[^a-zA-Z0-9]+', separator, text)
    
    # Remove leading/trailing separators
    text = text.strip(separator)
    
    # Collapse multiple separators
    text = re.sub(f'{re.escape(separator)}+', separator, text)
    
    return text


__all__ = [
    "html_to_text",
    "markdown_to_html",
    "normalize_whitespace",
    "truncate_text",
    "wrap_text",
    "clean_text",
    "slugify",
]


"""
Media Transformation Utilities for E-commerce Pack.

Production-ready media transformations for product images and videos.

Features:
- Image optimization (resize, compress)
- Thumbnail generation
- Aspect ratio calculation
- Video metadata extraction
- URL validation
- Format detection
"""

from __future__ import annotations

import hashlib
import re
from decimal import Decimal
from fractions import Fraction
from typing import Optional, Tuple
from urllib.parse import urlparse


# ============================================================================
# ASPECT RATIO CALCULATION
# ============================================================================

def calculate_aspect_ratio(width: int, height: int, simplify: bool = True) -> str:
    """
    Calculate aspect ratio from dimensions.
    
    Args:
        width: Image width in pixels
        height: Image height in pixels
        simplify: Simplify to common ratios (default: True)
    
    Returns:
        Aspect ratio string (e.g., "16:9", "4:3", "1:1")
    
    Examples:
        >>> calculate_aspect_ratio(1920, 1080)
        '16:9'
        >>> calculate_aspect_ratio(800, 600)
        '4:3'
        >>> calculate_aspect_ratio(1000, 1000)
        '1:1'
    """
    if width <= 0 or height <= 0:
        raise ValueError(f"Invalid dimensions: {width}x{height}")
    
    # Calculate GCD and simplify
    fraction = Fraction(width, height)
    ratio_w = fraction.numerator
    ratio_h = fraction.denominator
    
    if simplify:
        # Map to common aspect ratios
        ratio_decimal = width / height
        
        common_ratios = {
            1.0: "1:1",      # Square
            1.33: "4:3",     # Standard
            1.5: "3:2",      # Classic photo
            1.6: "16:10",    # Widescreen
            1.78: "16:9",    # HD
            2.35: "21:9",    # Ultrawide
            2.39: "2.39:1",  # Cinema
        }
        
        # Find closest match (within 2% tolerance)
        for target_ratio, ratio_str in common_ratios.items():
            if abs(ratio_decimal - target_ratio) / target_ratio < 0.02:
                return ratio_str
    
    return f"{ratio_w}:{ratio_h}"


# ============================================================================
# IMAGE DIMENSIONS
# ============================================================================

def calculate_resize_dimensions(
    original_width: int,
    original_height: int,
    target_width: Optional[int] = None,
    target_height: Optional[int] = None,
    max_width: Optional[int] = None,
    max_height: Optional[int] = None,
    maintain_aspect: bool = True
) -> Tuple[int, int]:
    """
    Calculate new dimensions for image resize.
    
    Args:
        original_width: Original width
        original_height: Original height
        target_width: Target width (optional)
        target_height: Target height (optional)
        max_width: Maximum width (optional)
        max_height: Maximum height (optional)
        maintain_aspect: Maintain aspect ratio (default: True)
    
    Returns:
        Tuple of (new_width, new_height)
    
    Examples:
        >>> calculate_resize_dimensions(1920, 1080, target_width=800)
        (800, 450)
        >>> calculate_resize_dimensions(1920, 1080, max_width=1000, max_height=1000)
        (1000, 563)
    """
    if original_width <= 0 or original_height <= 0:
        raise ValueError(f"Invalid dimensions: {original_width}x{original_height}")
    
    aspect_ratio = original_width / original_height
    
    # Case 1: Both target dimensions specified
    if target_width and target_height:
        if maintain_aspect:
            # Fit within target dimensions
            if target_width / target_height > aspect_ratio:
                # Height is limiting factor
                new_height = target_height
                new_width = int(target_height * aspect_ratio)
            else:
                # Width is limiting factor
                new_width = target_width
                new_height = int(target_width / aspect_ratio)
        else:
            new_width = target_width
            new_height = target_height
    
    # Case 2: Only target width specified
    elif target_width:
        new_width = target_width
        new_height = int(target_width / aspect_ratio) if maintain_aspect else original_height
    
    # Case 3: Only target height specified
    elif target_height:
        new_height = target_height
        new_width = int(target_height * aspect_ratio) if maintain_aspect else original_width
    
    # Case 4: Max dimensions specified
    elif max_width or max_height:
        new_width = original_width
        new_height = original_height
        
        if max_width and new_width > max_width:
            new_width = max_width
            new_height = int(max_width / aspect_ratio) if maintain_aspect else new_height
        
        if max_height and new_height > max_height:
            new_height = max_height
            new_width = int(max_height * aspect_ratio) if maintain_aspect else new_width
    
    # Case 5: No dimensions specified
    else:
        new_width = original_width
        new_height = original_height
    
    return (new_width, new_height)


# ============================================================================
# URL VALIDATION
# ============================================================================

def validate_media_url(url: str, require_https: bool = False) -> bool:
    """
    Validate media URL.
    
    Args:
        url: Media URL
        require_https: Require HTTPS (default: False)
    
    Returns:
        True if valid, False otherwise
    
    Examples:
        >>> validate_media_url("https://cdn.example.com/image.jpg")
        True
        >>> validate_media_url("http://example.com/image.jpg", require_https=True)
        False
    """
    if not url:
        return False
    
    try:
        parsed = urlparse(url)
        
        # Check scheme
        if require_https:
            if parsed.scheme != "https":
                return False
        else:
            if parsed.scheme not in ("http", "https"):
                return False
        
        # Check netloc (domain)
        if not parsed.netloc:
            return False
        
        # Check path (should have extension)
        if not parsed.path or '.' not in parsed.path:
            return False
        
        return True
    
    except Exception:
        return False


def extract_file_extension(url: str) -> Optional[str]:
    """
    Extract file extension from URL.
    
    Args:
        url: Media URL
    
    Returns:
        File extension (lowercase, without dot) or None
    
    Examples:
        >>> extract_file_extension("https://cdn.example.com/image.jpg")
        'jpg'
        >>> extract_file_extension("https://cdn.example.com/video.mp4?v=123")
        'mp4'
    """
    if not url:
        return None
    
    try:
        parsed = urlparse(url)
        path = parsed.path
        
        # Remove query params
        if '?' in path:
            path = path.split('?')[0]
        
        # Extract extension
        if '.' in path:
            ext = path.rsplit('.', 1)[-1].lower()
            return ext
        
        return None
    
    except Exception:
        return None


def detect_media_type(url: str) -> Optional[str]:
    """
    Detect media type from URL extension.
    
    Args:
        url: Media URL
    
    Returns:
        Media type ("image", "video", "document") or None
    
    Examples:
        >>> detect_media_type("https://cdn.example.com/photo.jpg")
        'image'
        >>> detect_media_type("https://cdn.example.com/demo.mp4")
        'video'
    """
    ext = extract_file_extension(url)
    
    if not ext:
        return None
    
    # Image extensions
    image_exts = {'jpg', 'jpeg', 'png', 'gif', 'webp', 'svg', 'bmp', 'tiff', 'ico'}
    if ext in image_exts:
        return "image"
    
    # Video extensions
    video_exts = {'mp4', 'webm', 'mov', 'avi', 'mkv', 'flv', 'wmv', 'm4v'}
    if ext in video_exts:
        return "video"
    
    # Document extensions
    doc_exts = {'pdf', 'doc', 'docx', 'xls', 'xlsx', 'ppt', 'pptx', 'txt'}
    if ext in doc_exts:
        return "document"
    
    # 3D model extensions
    model_exts = {'glb', 'gltf', 'usdz', 'obj', 'fbx', 'dae', 'stl'}
    if ext in model_exts:
        return "ar_model"
    
    return None


# ============================================================================
# FILE SIZE FORMATTING
# ============================================================================

def format_file_size(size_bytes: int, precision: int = 2) -> str:
    """
    Format file size in human-readable format.
    
    Args:
        size_bytes: File size in bytes
        precision: Decimal precision (default: 2)
    
    Returns:
        Formatted size string
    
    Examples:
        >>> format_file_size(1024)
        '1.00 KB'
        >>> format_file_size(1048576)
        '1.00 MB'
        >>> format_file_size(524288)
        '512.00 KB'
    """
    if size_bytes < 0:
        raise ValueError(f"Size cannot be negative: {size_bytes}")
    
    units = ['B', 'KB', 'MB', 'GB', 'TB', 'PB']
    
    size = float(size_bytes)
    unit_index = 0
    
    while size >= 1024 and unit_index < len(units) - 1:
        size /= 1024
        unit_index += 1
    
    return f"{size:.{precision}f} {units[unit_index]}"


# ============================================================================
# THUMBNAIL GENERATION (Metadata)
# ============================================================================

def generate_thumbnail_url(
    original_url: str,
    width: int = 200,
    height: int = 200,
    cdn_pattern: Optional[str] = None
) -> str:
    """
    Generate thumbnail URL (metadata only, actual generation requires image library).
    
    Args:
        original_url: Original image URL
        width: Thumbnail width (default: 200)
        height: Thumbnail height (default: 200)
        cdn_pattern: CDN URL pattern (optional)
    
    Returns:
        Thumbnail URL
    
    Examples:
        >>> generate_thumbnail_url("https://cdn.example.com/image.jpg", 200, 200)
        'https://cdn.example.com/image_thumb_200x200.jpg'
    """
    if not original_url:
        raise ValueError("Original URL is required")
    
    # Parse URL
    parsed = urlparse(original_url)
    path = parsed.path
    
    # Extract filename and extension
    if '.' in path:
        base, ext = path.rsplit('.', 1)
    else:
        base = path
        ext = 'jpg'
    
    # Generate thumbnail filename
    thumb_filename = f"{base}_thumb_{width}x{height}.{ext}"
    
    # Reconstruct URL
    thumb_url = f"{parsed.scheme}://{parsed.netloc}{thumb_filename}"
    
    return thumb_url


# ============================================================================
# VIDEO DURATION FORMATTING
# ============================================================================

def format_duration(seconds: int) -> str:
    """
    Format video duration in HH:MM:SS format.
    
    Args:
        seconds: Duration in seconds
    
    Returns:
        Formatted duration string
    
    Examples:
        >>> format_duration(90)
        '01:30'
        >>> format_duration(3665)
        '01:01:05'
    """
    if seconds < 0:
        raise ValueError(f"Duration cannot be negative: {seconds}")
    
    hours = seconds // 3600
    minutes = (seconds % 3600) // 60
    secs = seconds % 60
    
    if hours > 0:
        return f"{hours:02d}:{minutes:02d}:{secs:02d}"
    else:
        return f"{minutes:02d}:{secs:02d}"


def parse_duration(duration_str: str) -> int:
    """
    Parse duration string to seconds.
    
    Args:
        duration_str: Duration string (HH:MM:SS or MM:SS)
    
    Returns:
        Duration in seconds
    
    Examples:
        >>> parse_duration("01:30")
        90
        >>> parse_duration("01:01:05")
        3665
    """
    if not duration_str:
        raise ValueError("Duration string is required")
    
    parts = duration_str.split(':')
    
    if len(parts) == 2:
        # MM:SS
        minutes, seconds = map(int, parts)
        return minutes * 60 + seconds
    elif len(parts) == 3:
        # HH:MM:SS
        hours, minutes, seconds = map(int, parts)
        return hours * 3600 + minutes * 60 + seconds
    else:
        raise ValueError(f"Invalid duration format: {duration_str}")


# ============================================================================
# IMAGE HASH (for deduplication)
# ============================================================================

def generate_image_hash(url: str) -> str:
    """
    Generate hash for image URL (for deduplication).
    
    Args:
        url: Image URL
    
    Returns:
        MD5 hash (hex)
    
    Examples:
        >>> generate_image_hash("https://cdn.example.com/image.jpg")
        'a1b2c3d4e5f6...'
    """
    if not url:
        raise ValueError("URL is required")
    
    return hashlib.md5(url.encode('utf-8')).hexdigest()


__all__ = [
    "calculate_aspect_ratio",
    "calculate_resize_dimensions",
    "validate_media_url",
    "extract_file_extension",
    "detect_media_type",
    "format_file_size",
    "generate_thumbnail_url",
    "format_duration",
    "parse_duration",
    "generate_image_hash",
]


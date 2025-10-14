"""
Tests for Media Transform.

Tests image/video metadata, aspect ratio, URL validation.
NO MOCKS - Real calculations only.
"""

import pytest

from flexinexus.packs.ecommerce.transforms.media import (
    calculate_aspect_ratio,
    calculate_resize_dimensions,
    validate_media_url,
    extract_file_extension,
    detect_media_type,
    format_file_size,
    generate_thumbnail_url,
    format_duration,
    parse_duration,
    generate_image_hash,
)


# ============================================================================
# ASPECT RATIO TESTS
# ============================================================================

class TestAspectRatio:
    """Test aspect ratio calculation."""
    
    def test_aspect_ratio_16_9(self):
        """Test 16:9 aspect ratio."""
        result = calculate_aspect_ratio(1920, 1080)
        assert result == "16:9"
    
    def test_aspect_ratio_4_3(self):
        """Test 4:3 aspect ratio."""
        result = calculate_aspect_ratio(800, 600)
        assert result == "4:3"
    
    def test_aspect_ratio_1_1(self):
        """Test 1:1 aspect ratio (square)."""
        result = calculate_aspect_ratio(1000, 1000)
        assert result == "1:1"
    
    def test_aspect_ratio_3_2(self):
        """Test 3:2 aspect ratio."""
        result = calculate_aspect_ratio(1500, 1000)
        assert result == "3:2"
    
    def test_aspect_ratio_21_9(self):
        """Test 21:9 aspect ratio (ultrawide)."""
        result = calculate_aspect_ratio(2560, 1080)
        assert result == "21:9"
    
    def test_aspect_ratio_custom(self):
        """Test custom aspect ratio."""
        result = calculate_aspect_ratio(1234, 567, simplify=False)
        assert ":" in result
    
    def test_aspect_ratio_negative_raises(self):
        """Test that negative dimensions raise ValueError."""
        with pytest.raises(ValueError, match="Invalid dimensions"):
            calculate_aspect_ratio(-100, 100)


# ============================================================================
# RESIZE DIMENSIONS TESTS
# ============================================================================

class TestResizeDimensions:
    """Test resize dimensions calculation."""
    
    def test_resize_target_width(self):
        """Test resize with target width."""
        width, height = calculate_resize_dimensions(1920, 1080, target_width=800)
        assert width == 800
        assert height == 450  # Maintains 16:9 aspect ratio
    
    def test_resize_target_height(self):
        """Test resize with target height."""
        width, height = calculate_resize_dimensions(1920, 1080, target_height=600)
        assert width == 1066  # Maintains 16:9 aspect ratio (rounded)
        assert height == 600
    
    def test_resize_both_dimensions(self):
        """Test resize with both dimensions (fit within)."""
        width, height = calculate_resize_dimensions(1920, 1080, target_width=800, target_height=800)
        assert width == 800
        assert height == 450  # Width is limiting factor
    
    def test_resize_max_width(self):
        """Test resize with max width."""
        width, height = calculate_resize_dimensions(1920, 1080, max_width=1000)
        assert width == 1000
        assert height == 562  # Rounded
    
    def test_resize_max_height(self):
        """Test resize with max height."""
        width, height = calculate_resize_dimensions(1920, 1080, max_height=500)
        assert width == 888  # Rounded
        assert height == 500
    
    def test_resize_no_change(self):
        """Test resize with no constraints."""
        width, height = calculate_resize_dimensions(1920, 1080)
        assert width == 1920
        assert height == 1080
    
    def test_resize_without_aspect(self):
        """Test resize without maintaining aspect ratio."""
        width, height = calculate_resize_dimensions(
            1920, 1080, 
            target_width=800, 
            target_height=800, 
            maintain_aspect=False
        )
        assert width == 800
        assert height == 800


# ============================================================================
# URL VALIDATION TESTS
# ============================================================================

class TestUrlValidation:
    """Test media URL validation."""
    
    def test_validate_https_url(self):
        """Test validating HTTPS URL."""
        url = "https://cdn.example.com/image.jpg"
        assert validate_media_url(url) is True
    
    def test_validate_http_url(self):
        """Test validating HTTP URL."""
        url = "http://cdn.example.com/image.jpg"
        assert validate_media_url(url) is True
    
    def test_validate_https_required(self):
        """Test requiring HTTPS."""
        url = "http://cdn.example.com/image.jpg"
        assert validate_media_url(url, require_https=True) is False
        
        url = "https://cdn.example.com/image.jpg"
        assert validate_media_url(url, require_https=True) is True
    
    def test_validate_invalid_scheme(self):
        """Test invalid URL scheme."""
        url = "ftp://cdn.example.com/image.jpg"
        assert validate_media_url(url) is False
    
    def test_validate_no_extension(self):
        """Test URL without extension."""
        url = "https://cdn.example.com/image"
        assert validate_media_url(url) is False
    
    def test_validate_empty_url(self):
        """Test empty URL."""
        assert validate_media_url("") is False


# ============================================================================
# FILE EXTENSION TESTS
# ============================================================================

class TestFileExtension:
    """Test file extension extraction."""
    
    def test_extract_jpg_extension(self):
        """Test extracting JPG extension."""
        url = "https://cdn.example.com/image.jpg"
        assert extract_file_extension(url) == "jpg"
    
    def test_extract_png_extension(self):
        """Test extracting PNG extension."""
        url = "https://cdn.example.com/image.png"
        assert extract_file_extension(url) == "png"
    
    def test_extract_with_query_params(self):
        """Test extracting extension with query params."""
        url = "https://cdn.example.com/image.jpg?v=123&size=large"
        assert extract_file_extension(url) == "jpg"
    
    def test_extract_uppercase_extension(self):
        """Test extracting uppercase extension (should be lowercase)."""
        url = "https://cdn.example.com/image.JPG"
        assert extract_file_extension(url) == "jpg"
    
    def test_extract_no_extension(self):
        """Test URL without extension."""
        url = "https://cdn.example.com/image"
        assert extract_file_extension(url) is None


# ============================================================================
# MEDIA TYPE DETECTION TESTS
# ============================================================================

class TestMediaTypeDetection:
    """Test media type detection."""
    
    def test_detect_image_jpg(self):
        """Test detecting JPG image."""
        url = "https://cdn.example.com/photo.jpg"
        assert detect_media_type(url) == "image"
    
    def test_detect_image_png(self):
        """Test detecting PNG image."""
        url = "https://cdn.example.com/photo.png"
        assert detect_media_type(url) == "image"
    
    def test_detect_video_mp4(self):
        """Test detecting MP4 video."""
        url = "https://cdn.example.com/demo.mp4"
        assert detect_media_type(url) == "video"
    
    def test_detect_video_webm(self):
        """Test detecting WebM video."""
        url = "https://cdn.example.com/demo.webm"
        assert detect_media_type(url) == "video"
    
    def test_detect_document_pdf(self):
        """Test detecting PDF document."""
        url = "https://cdn.example.com/manual.pdf"
        assert detect_media_type(url) == "document"
    
    def test_detect_3d_model(self):
        """Test detecting 3D model."""
        url = "https://cdn.example.com/model.glb"
        assert detect_media_type(url) == "ar_model"
    
    def test_detect_unknown_type(self):
        """Test detecting unknown type."""
        url = "https://cdn.example.com/file.xyz"
        assert detect_media_type(url) is None


# ============================================================================
# FILE SIZE FORMATTING TESTS
# ============================================================================

class TestFileSizeFormatting:
    """Test file size formatting."""
    
    def test_format_bytes(self):
        """Test formatting bytes."""
        result = format_file_size(512)
        assert result == "512.00 B"
    
    def test_format_kilobytes(self):
        """Test formatting kilobytes."""
        result = format_file_size(1024)
        assert result == "1.00 KB"
    
    def test_format_megabytes(self):
        """Test formatting megabytes."""
        result = format_file_size(1048576)
        assert result == "1.00 MB"
    
    def test_format_gigabytes(self):
        """Test formatting gigabytes."""
        result = format_file_size(1073741824)
        assert result == "1.00 GB"
    
    def test_format_custom_precision(self):
        """Test formatting with custom precision."""
        result = format_file_size(524288, precision=1)
        assert result == "512.0 KB"
    
    def test_format_negative_raises(self):
        """Test that negative size raises ValueError."""
        with pytest.raises(ValueError, match="cannot be negative"):
            format_file_size(-100)


# ============================================================================
# THUMBNAIL URL TESTS
# ============================================================================

class TestThumbnailUrl:
    """Test thumbnail URL generation."""
    
    def test_generate_thumbnail_url(self):
        """Test generating thumbnail URL."""
        url = "https://cdn.example.com/image.jpg"
        thumb = generate_thumbnail_url(url, 200, 200)
        
        assert "thumb" in thumb
        assert "200x200" in thumb
    
    def test_generate_thumbnail_custom_size(self):
        """Test generating thumbnail with custom size."""
        url = "https://cdn.example.com/image.jpg"
        thumb = generate_thumbnail_url(url, 100, 100)
        
        assert "100x100" in thumb


# ============================================================================
# DURATION FORMATTING TESTS
# ============================================================================

class TestDurationFormatting:
    """Test duration formatting."""
    
    def test_format_duration_seconds(self):
        """Test formatting duration in seconds."""
        result = format_duration(90)
        assert result == "01:30"
    
    def test_format_duration_minutes(self):
        """Test formatting duration in minutes."""
        result = format_duration(300)
        assert result == "05:00"
    
    def test_format_duration_hours(self):
        """Test formatting duration with hours."""
        result = format_duration(3665)
        assert result == "01:01:05"
    
    def test_format_duration_zero(self):
        """Test formatting zero duration."""
        result = format_duration(0)
        assert result == "00:00"
    
    def test_parse_duration_mm_ss(self):
        """Test parsing MM:SS duration."""
        result = parse_duration("01:30")
        assert result == 90
    
    def test_parse_duration_hh_mm_ss(self):
        """Test parsing HH:MM:SS duration."""
        result = parse_duration("01:01:05")
        assert result == 3665
    
    def test_parse_duration_invalid_raises(self):
        """Test that invalid duration raises ValueError."""
        with pytest.raises(ValueError, match="Invalid duration format"):
            parse_duration("invalid")


# ============================================================================
# IMAGE HASH TESTS
# ============================================================================

class TestImageHash:
    """Test image hash generation."""
    
    def test_generate_hash(self):
        """Test generating image hash."""
        url = "https://cdn.example.com/image.jpg"
        hash1 = generate_image_hash(url)
        
        assert len(hash1) == 32  # MD5 hash length
    
    def test_generate_hash_consistent(self):
        """Test that hash is consistent."""
        url = "https://cdn.example.com/image.jpg"
        hash1 = generate_image_hash(url)
        hash2 = generate_image_hash(url)
        
        assert hash1 == hash2
    
    def test_generate_hash_different_urls(self):
        """Test that different URLs produce different hashes."""
        url1 = "https://cdn.example.com/image1.jpg"
        url2 = "https://cdn.example.com/image2.jpg"
        
        hash1 = generate_image_hash(url1)
        hash2 = generate_image_hash(url2)
        
        assert hash1 != hash2


# ============================================================================
# REAL-WORLD SCENARIOS
# ============================================================================

class TestRealWorldScenarios:
    """Test real-world e-commerce scenarios."""
    
    def test_product_image_validation(self):
        """Test validating product image URL."""
        url = "https://cdn.shopify.com/products/shoe-black-1920x1080.jpg"
        
        assert validate_media_url(url, require_https=True) is True
        assert extract_file_extension(url) == "jpg"
        assert detect_media_type(url) == "image"
    
    def test_product_image_aspect_ratio(self):
        """Test calculating product image aspect ratio."""
        # Product image: 1920x1080
        ratio = calculate_aspect_ratio(1920, 1080)
        assert ratio == "16:9"
    
    def test_thumbnail_generation(self):
        """Test generating product thumbnail."""
        original = "https://cdn.example.com/products/shoe-original.jpg"
        thumb = generate_thumbnail_url(original, 300, 300)
        
        assert "thumb" in thumb
        assert "300x300" in thumb
    
    def test_video_duration_display(self):
        """Test displaying video duration."""
        # Product demo video: 2 minutes 30 seconds
        duration = format_duration(150)
        assert duration == "02:30"
    
    def test_image_file_size_display(self):
        """Test displaying image file size."""
        # Image: 2.5 MB
        size = format_file_size(2621440)
        assert "2.50 MB" in size


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])


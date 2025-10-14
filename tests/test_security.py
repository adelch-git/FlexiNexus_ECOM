"""
Security tests for input validation, path safety, and rate limiting.

Tests that security measures are working correctly.
"""

from __future__ import annotations

import sys
import pytest
import time
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "flexinexus"))

from flexinexus.core.security import (
    validate_platform_name,
    validate_version_id,
    sanitize_string,
    safe_path_join,
    validate_query_string,
    InvalidInputError,
    PathTraversalError,
    RateLimitExceededError,
    RateLimiter,
    get_rate_limiter,
    reset_rate_limiter,
)


class TestInputValidation:
    """Tests for input validation."""
    
    def test_validate_platform_name_valid(self):
        """Test valid platform names."""
        assert validate_platform_name("ebay") == "ebay"
        assert validate_platform_name("shopify") == "shopify"
        assert validate_platform_name("my-platform") == "my-platform"
        assert validate_platform_name("my_platform") == "my_platform"
        assert validate_platform_name("platform123") == "platform123"
    
    def test_validate_platform_name_case_normalization(self):
        """Test platform name case normalization."""
        assert validate_platform_name("EBAY") == "ebay"
        assert validate_platform_name("eBay") == "ebay"
        assert validate_platform_name("  ebay  ") == "ebay"
    
    def test_validate_platform_name_invalid(self):
        """Test invalid platform names."""
        # Path traversal should raise PathTraversalError
        with pytest.raises(PathTraversalError):
            validate_platform_name("../etc/passwd")
        
        # Other invalid formats raise InvalidInputError
        with pytest.raises(InvalidInputError):
            validate_platform_name("platform@domain")
        
        with pytest.raises(InvalidInputError):
            validate_platform_name("")
        
        with pytest.raises(InvalidInputError):
            validate_platform_name("a" * 51)  # Too long
    
    def test_validate_platform_name_path_traversal(self):
        """Test path traversal detection in platform names."""
        with pytest.raises(PathTraversalError):
            validate_platform_name("../../../etc/passwd")
        
        with pytest.raises(PathTraversalError):
            validate_platform_name("..\\windows\\system32")
        
        with pytest.raises(PathTraversalError):
            validate_platform_name("~root/.ssh")
    
    def test_validate_version_id_valid(self):
        """Test valid version IDs."""
        assert validate_version_id("v1") == "v1"
        assert validate_version_id("v999") == "v999"
        assert validate_version_id("v12345") == "v12345"
    
    def test_validate_version_id_invalid(self):
        """Test invalid version IDs."""
        with pytest.raises(InvalidInputError):
            validate_version_id("1")
        
        with pytest.raises(InvalidInputError):
            validate_version_id("version1")
        
        with pytest.raises(InvalidInputError):
            validate_version_id("v1.0")
        
        with pytest.raises(InvalidInputError):
            validate_version_id("")
    
    def test_sanitize_string_valid(self):
        """Test string sanitization."""
        assert sanitize_string("hello") == "hello"
        assert sanitize_string("  hello  ") == "hello"
        assert sanitize_string("hello-world") == "hello-world"
        assert sanitize_string("hello_world") == "hello_world"
    
    def test_sanitize_string_too_long(self):
        """Test string length validation."""
        with pytest.raises(InvalidInputError):
            sanitize_string("a" * 1001, max_length=1000)
    
    def test_sanitize_string_sql_injection(self):
        """Test SQL injection detection."""
        with pytest.raises(InvalidInputError):
            sanitize_string("hello' OR '1'='1")
        
        with pytest.raises(InvalidInputError):
            sanitize_string("hello; DROP TABLE users--")
        
        with pytest.raises(InvalidInputError):
            sanitize_string("hello UNION SELECT * FROM passwords")
    
    def test_sanitize_string_special_chars(self):
        """Test special character handling."""
        with pytest.raises(InvalidInputError):
            sanitize_string("hello@world", allow_special_chars=False)
        
        # Should work with special chars allowed
        result = sanitize_string("hello@world.com", allow_special_chars=True)
        assert result == "hello@world.com"
    
    def test_validate_query_string_valid(self):
        """Test query string validation."""
        assert validate_query_string("laptop") == "laptop"
        assert validate_query_string("gaming laptop") == "gaming laptop"
        assert validate_query_string("laptop 15\"") == "laptop 15\""
    
    def test_validate_query_string_invalid(self):
        """Test query string validation fails."""
        with pytest.raises(InvalidInputError):
            validate_query_string("")
        
        with pytest.raises(InvalidInputError):
            validate_query_string("   ")
        
        with pytest.raises(InvalidInputError):
            validate_query_string("a" * 501, max_length=500)
    
    def test_validate_query_string_xss(self):
        """Test XSS detection in queries."""
        with pytest.raises(InvalidInputError):
            validate_query_string("<script>alert('xss')</script>")
        
        with pytest.raises(InvalidInputError):
            validate_query_string("javascript:alert('xss')")
        
        with pytest.raises(InvalidInputError):
            validate_query_string("<img onerror='alert(1)'>")


class TestPathSafety:
    """Tests for path traversal protection."""
    
    def test_safe_path_join_valid(self, tmp_path):
        """Test safe path joining."""
        base = tmp_path / "ontology"
        base.mkdir()
        
        result = safe_path_join(base, "ebay", "concepts.yml")
        assert result.is_relative_to(base)
        assert result.name == "concepts.yml"
    
    def test_safe_path_join_traversal_attempt(self, tmp_path):
        """Test path traversal prevention."""
        base = tmp_path / "ontology"
        base.mkdir()
        
        with pytest.raises(PathTraversalError):
            safe_path_join(base, "..", "etc", "passwd")
        
        with pytest.raises(PathTraversalError):
            safe_path_join(base, "ebay/../../../etc/passwd")
        
        with pytest.raises(PathTraversalError):
            safe_path_join(base, "/etc/passwd")
    
    def test_safe_path_join_absolute_path(self):
        """Test that base must be absolute."""
        with pytest.raises(ValueError):
            safe_path_join(Path("relative/path"), "file.txt")
    
    def test_safe_path_join_multiple_levels(self, tmp_path):
        """Test joining multiple path levels safely."""
        base = tmp_path / "data"
        base.mkdir()
        
        result = safe_path_join(base, "platform", "version", "file.yml")
        assert result.is_relative_to(base)
        assert result.parts[-3:] == ("platform", "version", "file.yml")


class TestRateLimiting:
    """Tests for rate limiting."""
    
    def test_rate_limiter_basic(self):
        """Test basic rate limiting."""
        limiter = RateLimiter()
        limiter.configure("test", limit=3, window=60)
        
        # First 3 requests should succeed
        assert limiter.is_allowed("test", "client1") is True
        assert limiter.is_allowed("test", "client1") is True
        assert limiter.is_allowed("test", "client1") is True
        
        # 4th request should fail
        with pytest.raises(RateLimitExceededError) as exc:
            limiter.is_allowed("test", "client1")
        
        assert exc.value.limit == 3
        assert exc.value.window == 60
    
    def test_rate_limiter_per_client(self):
        """Test rate limiting is per-client."""
        limiter = RateLimiter()
        limiter.configure("test", limit=2, window=60)
        
        # Client 1: 2 requests
        assert limiter.is_allowed("test", "client1") is True
        assert limiter.is_allowed("test", "client1") is True
        
        # Client 2: should still have 2 requests available
        assert limiter.is_allowed("test", "client2") is True
        assert limiter.is_allowed("test", "client2") is True
    
    def test_rate_limiter_window_reset(self):
        """Test rate limit resets after window."""
        limiter = RateLimiter()
        limiter.configure("test", limit=2, window=1)  # 1 second window
        
        # Use up limit
        assert limiter.is_allowed("test", "client1") is True
        assert limiter.is_allowed("test", "client1") is True
        
        # Should fail immediately
        with pytest.raises(RateLimitExceededError):
            limiter.is_allowed("test", "client1")
        
        # Wait for window to pass
        time.sleep(1.1)
        
        # Should work again
        assert limiter.is_allowed("test", "client1") is True
    
    def test_rate_limiter_get_remaining(self):
        """Test getting remaining requests."""
        limiter = RateLimiter()
        limiter.configure("test", limit=5, window=60)
        
        assert limiter.get_remaining("test", "client1") == 5
        
        limiter.is_allowed("test", "client1")
        assert limiter.get_remaining("test", "client1") == 4
        
        limiter.is_allowed("test", "client1")
        assert limiter.get_remaining("test", "client1") == 3
    
    def test_rate_limiter_reset(self):
        """Test resetting rate limits."""
        limiter = RateLimiter()
        limiter.configure("test", limit=2, window=60)
        
        # Use up limit
        limiter.is_allowed("test", "client1")
        limiter.is_allowed("test", "client1")
        
        # Should fail
        with pytest.raises(RateLimitExceededError):
            limiter.is_allowed("test", "client1")
        
        # Reset
        limiter.reset("test", "client1")
        
        # Should work again
        assert limiter.is_allowed("test", "client1") is True
    
    def test_rate_limiter_no_limit_configured(self):
        """Test that unconfigured endpoints are allowed."""
        limiter = RateLimiter()
        
        # No limit configured, should always allow
        assert limiter.is_allowed("unconfigured", "client1") is True
        assert limiter.is_allowed("unconfigured", "client1") is True
    
    def test_rate_limiter_custom_limits(self):
        """Test custom limits override."""
        limiter = RateLimiter()
        limiter.configure("test", limit=10, window=60)
        
        # Use custom limit
        assert limiter.is_allowed("test", "client1", custom_limit=2, custom_window=60) is True
        assert limiter.is_allowed("test", "client1", custom_limit=2, custom_window=60) is True
        
        with pytest.raises(RateLimitExceededError):
            limiter.is_allowed("test", "client1", custom_limit=2, custom_window=60)
    
    def test_global_rate_limiter(self):
        """Test global rate limiter instance."""
        reset_rate_limiter()
        
        limiter1 = get_rate_limiter()
        limiter2 = get_rate_limiter()
        
        # Should be same instance
        assert limiter1 is limiter2
        
        # Should have default limits configured
        stats = limiter1.get_statistics()
        assert stats["configured_endpoints"] > 0
        assert "ontology_generate" in stats["endpoints"]


class TestSecurityIntegration:
    """Integration tests for security features."""
    
    def test_adapter_factory_validates_platform(self):
        """Test that adapter factory validates platform names."""
        from flexinexus.packs.ecommerce.adapters.factory import get_adapter
        from flexinexus.core.security import SecurityError
        
        # Path traversal should raise SecurityError (PathTraversalError is subclass)
        with pytest.raises(SecurityError):
            get_adapter("../etc/passwd")
        
        # Invalid format should raise InvalidInputError
        with pytest.raises(InvalidInputError):
            get_adapter("invalid@platform")
    
    def test_ontology_manager_validates_inputs(self, tmp_path):
        """Test that ontology manager validates inputs."""
        from flexinexus.core.ontology.management import OntologyManager
        from flexinexus.core.security import SecurityError
        
        manager = OntologyManager(tmp_path)
        
        # Path traversal should raise SecurityError (PathTraversalError is subclass)
        with pytest.raises(SecurityError):
            manager.create_version("../etc/passwd", {})
        
        # Invalid version ID
        with pytest.raises(InvalidInputError):
            manager.promote_version("ebay", "invalid_version")


# Mark for test categorization
pytestmark = pytest.mark.security

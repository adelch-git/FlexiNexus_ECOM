"""
Bidirectional Transform Engine - API ↔ Universal transformations.

This module implements the core transformation engine for converting between
platform-specific API formats and the Universal schema.

Key Features:
1. **Bidirectional Consistency**: Round-trip preservation where possible
2. **Lossy Conversion Detection**: Track information loss during transformation
3. **Type Coercion**: Automatic type conversion with validation
4. **Unit Conversion**: Currency, measurements, date formats
5. **Field Mapping**: Flexible field mapping with fallbacks
6. **Validation Integration**: Automatic validation during transformation
7. **Performance**: < 1ms per transformation target

Architecture:
    API Format → Normalize → Universal Format
    Universal Format → Denormalize → API Format
    
    With lossy conversion tracking at each step.
"""

from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timezone
from decimal import Decimal
from enum import Enum
from typing import Any, Dict, List, Optional, Set, Tuple, Union

logger = logging.getLogger(__name__)


# ============================================================================
# ENUMS & CONSTANTS
# ============================================================================

class TransformDirection(str, Enum):
    """Direction of transformation."""
    API_TO_UNIVERSAL = "api_to_universal"
    UNIVERSAL_TO_API = "universal_to_api"


class LossType(str, Enum):
    """Types of information loss during transformation."""
    FIELD_DROPPED = "field_dropped"  # Field exists in source but not in target
    PRECISION_LOSS = "precision_loss"  # Numeric precision reduced
    TYPE_COERCION = "type_coercion"  # Type changed (e.g., int → str)
    FORMAT_CHANGE = "format_change"  # Format changed (e.g., date format)
    VALUE_TRUNCATED = "value_truncated"  # Value truncated (e.g., string length)
    ENUM_MAPPED = "enum_mapped"  # Enum value mapped to different value
    NULL_COALESCED = "null_coalesced"  # Null value replaced with default


# ============================================================================
# DATA CLASSES
# ============================================================================

@dataclass
class LossyConversion:
    """
    Record of information loss during transformation.
    
    This tracks any information that cannot be perfectly preserved
    during bidirectional transformation.
    """
    loss_type: LossType
    field_path: str  # Dot-notation path (e.g., "price.amount")
    source_value: Any
    target_value: Any
    reason: str
    severity: str = "info"  # info, warning, error
    
    def __str__(self) -> str:
        return (
            f"{self.loss_type.value}: {self.field_path} "
            f"({self.source_value} → {self.target_value}) - {self.reason}"
        )


@dataclass
class TransformResult:
    """
    Result of a transformation operation.
    
    Contains the transformed data plus metadata about the transformation.
    """
    data: Dict[str, Any]
    direction: TransformDirection
    platform: str
    success: bool = True
    lossy_conversions: List[LossyConversion] = field(default_factory=list)
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    @property
    def is_lossless(self) -> bool:
        """Check if transformation was lossless."""
        return len(self.lossy_conversions) == 0
    
    @property
    def has_errors(self) -> bool:
        """Check if transformation had errors."""
        return len(self.errors) > 0
    
    @property
    def has_warnings(self) -> bool:
        """Check if transformation had warnings."""
        return len(self.warnings) > 0
    
    def add_loss(
        self,
        loss_type: LossType,
        field_path: str,
        source_value: Any,
        target_value: Any,
        reason: str,
        severity: str = "info"
    ) -> None:
        """Add a lossy conversion record."""
        self.lossy_conversions.append(
            LossyConversion(
                loss_type=loss_type,
                field_path=field_path,
                source_value=source_value,
                target_value=target_value,
                reason=reason,
                severity=severity
            )
        )


# ============================================================================
# BASE TRANSFORMER
# ============================================================================

class BaseTransformer(ABC):
    """
    Base class for platform-specific transformers.
    
    Each platform (eBay, Shopify, Amazon, Stripe) implements this interface
    to provide bidirectional transformations.
    """
    
    def __init__(self, platform_name: str):
        self.platform_name = platform_name
        self._field_mappings: Dict[str, str] = {}
        self._reverse_mappings: Dict[str, str] = {}
        self._type_coercions: Dict[str, type] = {}
        
    @abstractmethod
    def api_to_universal(self, api_data: Dict[str, Any]) -> TransformResult:
        """
        Transform API format to Universal format.
        
        Args:
            api_data: Platform-specific API response data
            
        Returns:
            TransformResult with Universal format data
        """
        pass
    
    @abstractmethod
    def universal_to_api(self, universal_data: Dict[str, Any]) -> TransformResult:
        """
        Transform Universal format to API format.
        
        Args:
            universal_data: Universal format data
            
        Returns:
            TransformResult with platform-specific API format data
        """
        pass
    
    def validate_round_trip(
        self,
        original_data: Dict[str, Any],
        direction: TransformDirection
    ) -> Tuple[bool, List[str]]:
        """
        Validate round-trip transformation consistency.
        
        Args:
            original_data: Original data to test
            direction: Starting direction
            
        Returns:
            Tuple of (is_consistent, differences)
        """
        differences = []
        
        try:
            if direction == TransformDirection.API_TO_UNIVERSAL:
                # API → Universal → API
                result1 = self.api_to_universal(original_data)
                result2 = self.universal_to_api(result1.data)
                final_data = result2.data
            else:
                # Universal → API → Universal
                result1 = self.universal_to_api(original_data)
                result2 = self.api_to_universal(result1.data)
                final_data = result2.data
            
            # Compare original and final
            differences = self._compare_dicts(original_data, final_data, "")
            
            return len(differences) == 0, differences
            
        except Exception as e:
            logger.error(f"Round-trip validation failed: {e}")
            return False, [f"Exception: {str(e)}"]
    
    def _compare_dicts(
        self,
        dict1: Dict[str, Any],
        dict2: Dict[str, Any],
        path: str
    ) -> List[str]:
        """Recursively compare two dictionaries."""
        differences = []
        
        # Check keys in dict1
        for key in dict1:
            current_path = f"{path}.{key}" if path else key
            
            if key not in dict2:
                differences.append(f"Missing key in result: {current_path}")
                continue
            
            val1, val2 = dict1[key], dict2[key]
            
            # Recursive comparison for nested dicts
            if isinstance(val1, dict) and isinstance(val2, dict):
                differences.extend(self._compare_dicts(val1, val2, current_path))
            elif val1 != val2:
                # Allow for type coercion (e.g., "123" vs 123)
                if str(val1) != str(val2):
                    differences.append(
                        f"Value mismatch at {current_path}: {val1} != {val2}"
                    )
        
        # Check keys in dict2 not in dict1
        for key in dict2:
            if key not in dict1:
                current_path = f"{path}.{key}" if path else key
                differences.append(f"Extra key in result: {current_path}")
        
        return differences
    
    # ========================================================================
    # HELPER METHODS (for subclasses)
    # ========================================================================
    
    def _coerce_type(
        self,
        value: Any,
        target_type: type,
        field_path: str,
        result: TransformResult
    ) -> Any:
        """
        Coerce value to target type with loss tracking.
        
        Args:
            value: Value to coerce
            target_type: Target type
            field_path: Field path for tracking
            result: TransformResult to record losses
            
        Returns:
            Coerced value
        """
        if value is None:
            return None
        
        original_value = value
        original_type = type(value)
        
        try:
            # Already correct type
            if isinstance(value, target_type):
                return value
            
            # String to numeric
            if target_type in (int, float, Decimal):
                if isinstance(value, str):
                    # Remove currency symbols, commas
                    cleaned = value.replace(",", "").replace("$", "").replace("€", "").strip()
                    coerced = target_type(cleaned)
                else:
                    coerced = target_type(value)
                
                # Track precision loss for float → int
                if target_type == int and isinstance(original_value, float):
                    if original_value != float(coerced):
                        result.add_loss(
                            LossType.PRECISION_LOSS,
                            field_path,
                            original_value,
                            coerced,
                            f"Float {original_value} truncated to int {coerced}",
                            "warning"
                        )
                
                return coerced
            
            # Numeric to string
            if target_type == str:
                return str(value)
            
            # Boolean conversion
            if target_type == bool:
                if isinstance(value, str):
                    return value.lower() in ("true", "yes", "1", "on")
                return bool(value)
            
            # Fallback: str conversion
            result.add_loss(
                LossType.TYPE_COERCION,
                field_path,
                original_value,
                str(value),
                f"Coerced {original_type.__name__} to string",
                "info"
            )
            return str(value)
            
        except (ValueError, TypeError) as e:
            logger.warning(f"Type coercion failed for {field_path}: {e}")
            result.add_loss(
                LossType.TYPE_COERCION,
                field_path,
                original_value,
                None,
                f"Failed to coerce {original_type.__name__} to {target_type.__name__}: {e}",
                "error"
            )
            return None
    
    def _map_field(
        self,
        source_data: Dict[str, Any],
        source_field: str,
        target_field: str,
        result: TransformResult,
        required: bool = False,
        default: Any = None,
        transform_fn: Optional[callable] = None
    ) -> Optional[Any]:
        """
        Map a field from source to target with optional transformation.
        
        Args:
            source_data: Source data dictionary
            source_field: Source field name (supports dot notation)
            target_field: Target field name
            result: TransformResult to record losses
            required: Whether field is required
            default: Default value if field missing
            transform_fn: Optional transformation function
            
        Returns:
            Mapped value or None
        """
        # Get value from source (support nested fields)
        value = self._get_nested_value(source_data, source_field)
        
        if value is None:
            if required:
                result.errors.append(f"Required field missing: {source_field}")
            
            if default is not None:
                result.add_loss(
                    LossType.NULL_COALESCED,
                    target_field,
                    None,
                    default,
                    f"Missing field {source_field} replaced with default",
                    "info"
                )
                return default
            
            return None
        
        # Apply transformation function
        if transform_fn:
            try:
                transformed = transform_fn(value)
                if transformed != value:
                    result.add_loss(
                        LossType.FORMAT_CHANGE,
                        target_field,
                        value,
                        transformed,
                        f"Value transformed via custom function",
                        "info"
                    )
                return transformed
            except Exception as e:
                logger.warning(f"Transform function failed for {source_field}: {e}")
                result.warnings.append(f"Transform failed for {source_field}: {e}")
                return value
        
        return value
    
    def _get_nested_value(self, data: Dict[str, Any], path: str) -> Any:
        """
        Get value from nested dictionary using dot notation.
        
        Supports array indices (e.g., "items.0.name")
        
        Args:
            data: Source dictionary
            path: Dot-notation path (e.g., "price.amount" or "items.0.name")
            
        Returns:
            Value or None if not found
        """
        keys = path.split(".")
        current = data
        
        for key in keys:
            # Handle array indices
            if key.isdigit():
                index = int(key)
                if isinstance(current, list) and 0 <= index < len(current):
                    current = current[index]
                else:
                    return None
            else:
                if not isinstance(current, dict):
                    return None
                current = current.get(key)
                if current is None:
                    return None
        
        return current
    
    def _set_nested_value(
        self,
        data: Dict[str, Any],
        path: str,
        value: Any
    ) -> None:
        """
        Set value in nested dictionary using dot notation.
        
        Args:
            data: Target dictionary
            path: Dot-notation path (e.g., "price.amount")
            value: Value to set
        """
        keys = path.split(".")
        current = data
        
        for key in keys[:-1]:
            if key not in current:
                current[key] = {}
            current = current[key]
        
        current[keys[-1]] = value


# ============================================================================
# TRANSFORM ENGINE
# ============================================================================

class TransformEngine:
    """
    Central transform engine for managing all transformations.
    
    This engine coordinates transformations across multiple platforms
    and provides utilities for validation, testing, and optimization.
    """
    
    def __init__(self):
        self._transformers: Dict[str, BaseTransformer] = {}
        self._stats: Dict[str, Dict[str, int]] = {}
    
    def register_transformer(
        self,
        platform: str,
        transformer: BaseTransformer
    ) -> None:
        """Register a platform transformer."""
        self._transformers[platform] = transformer
        self._stats[platform] = {
            "api_to_universal": 0,
            "universal_to_api": 0,
            "errors": 0,
            "lossy_conversions": 0
        }
        logger.info(f"Registered transformer for platform: {platform}")
    
    def get_transformer(self, platform: str) -> Optional[BaseTransformer]:
        """Get transformer for a platform."""
        return self._transformers.get(platform)
    
    def transform(
        self,
        data: Dict[str, Any],
        platform: str,
        direction: TransformDirection
    ) -> TransformResult:
        """
        Transform data for a specific platform and direction.
        
        Args:
            data: Data to transform
            platform: Platform name
            direction: Transform direction
            
        Returns:
            TransformResult
        """
        transformer = self.get_transformer(platform)
        
        if not transformer:
            return TransformResult(
                data={},
                direction=direction,
                platform=platform,
                success=False,
                errors=[f"No transformer registered for platform: {platform}"]
            )
        
        try:
            if direction == TransformDirection.API_TO_UNIVERSAL:
                result = transformer.api_to_universal(data)
                self._stats[platform]["api_to_universal"] += 1
            else:
                result = transformer.universal_to_api(data)
                self._stats[platform]["universal_to_api"] += 1
            
            if result.has_errors:
                self._stats[platform]["errors"] += 1
            
            if not result.is_lossless:
                self._stats[platform]["lossy_conversions"] += len(result.lossy_conversions)
            
            return result
            
        except Exception as e:
            logger.error(f"Transform failed for {platform}: {e}", exc_info=True)
            self._stats[platform]["errors"] += 1
            
            return TransformResult(
                data={},
                direction=direction,
                platform=platform,
                success=False,
                errors=[f"Transform exception: {str(e)}"]
            )
    
    def bulk_transform(
        self,
        data_list: List[Dict[str, Any]],
        platform: str,
        direction: TransformDirection
    ) -> List[TransformResult]:
        """
        Transform multiple data items in bulk.
        
        Args:
            data_list: List of data items to transform
            platform: Platform name
            direction: Transform direction
            
        Returns:
            List of TransformResults
        """
        return [
            self.transform(data, platform, direction)
            for data in data_list
        ]
    
    def get_stats(self, platform: Optional[str] = None) -> Dict[str, Any]:
        """Get transformation statistics."""
        if platform:
            return self._stats.get(platform, {})
        return self._stats
    
    def list_platforms(self) -> List[str]:
        """List all registered platforms."""
        return list(self._transformers.keys())


# ============================================================================
# SINGLETON INSTANCE
# ============================================================================

_transform_engine: Optional[TransformEngine] = None


def get_transform_engine() -> TransformEngine:
    """Get singleton transform engine instance."""
    global _transform_engine
    if _transform_engine is None:
        _transform_engine = TransformEngine()
    return _transform_engine


__all__ = [
    "TransformDirection",
    "LossType",
    "LossyConversion",
    "TransformResult",
    "BaseTransformer",
    "TransformEngine",
    "get_transform_engine",
]
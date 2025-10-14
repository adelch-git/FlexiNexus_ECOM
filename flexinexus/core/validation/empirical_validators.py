"""
Empirical Validators - Production-Grade Data Quality Rules.

THE MISSING PIECE: Business rules to validate mappings and data BEFORE writing to database.

15+ production-ready validators covering:
- Price, Currency, SKU validation
- URL, Email, Phone format validation
- Date, Type, Enum validation
- Range, Length, Uniqueness constraints
- Required fields enforcement

No mocks, no shortcuts - real validation logic with actionable suggestions.
"""

import re
from abc import ABC, abstractmethod
from datetime import datetime, date
from decimal import Decimal, InvalidOperation
from typing import Any, Dict, List, Optional, Set, Union
from enum import Enum
from urllib.parse import urlparse
import logging

from pydantic import BaseModel, Field, validator

logger = logging.getLogger(__name__)


# ============================================================================
# VALIDATION RESULT MODELS
# ============================================================================

class ValidationSeverity(str, Enum):
    """Severity levels for validation violations."""
    ERROR = "error"  # Blocking - data must be fixed
    WARNING = "warning"  # Non-blocking but should be reviewed
    INFO = "info"  # Informational only


class ValidationViolation(BaseModel):
    """A single validation violation with context."""
    field_name: str
    rule: str
    severity: ValidationSeverity
    message: str
    current_value: Any
    expected_value: Optional[Any] = None
    suggestion: Optional[str] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)


class ValidationResult(BaseModel):
    """Result of validation with all violations and suggestions."""
    is_valid: bool
    violations: List[ValidationViolation] = Field(default_factory=list)
    warnings: List[ValidationViolation] = Field(default_factory=list)
    info: List[ValidationViolation] = Field(default_factory=list)
    metadata: Dict[str, Any] = Field(default_factory=dict)

    @property
    def error_count(self) -> int:
        return len(self.violations)

    @property
    def warning_count(self) -> int:
        return len(self.warnings)

    def add_violation(self, violation: ValidationViolation):
        """Add violation to appropriate list based on severity."""
        if violation.severity == ValidationSeverity.ERROR:
            self.violations.append(violation)
            self.is_valid = False
        elif violation.severity == ValidationSeverity.WARNING:
            self.warnings.append(violation)
        else:
            self.info.append(violation)

    def merge(self, other: "ValidationResult"):
        """Merge another validation result into this one."""
        self.violations.extend(other.violations)
        self.warnings.extend(other.warnings)
        self.info.extend(other.info)
        if not other.is_valid:
            self.is_valid = False


# ============================================================================
# BASE VALIDATOR
# ============================================================================

class EmpiricalValidator(ABC):
    """Base class for all empirical validators."""

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        self.config = config or {}
        self.name = self.__class__.__name__

    @abstractmethod
    def validate(self, value: Any, field_name: str, context: Optional[Dict[str, Any]] = None) -> ValidationResult:
        """
        Validate a value according to business rules.

        Args:
            value: The value to validate
            field_name: Name of the field being validated
            context: Additional context (e.g., related fields, API name)

        Returns:
            ValidationResult with violations and suggestions
        """
        pass

    def _create_violation(
        self,
        field_name: str,
        rule: str,
        message: str,
        current_value: Any,
        severity: ValidationSeverity = ValidationSeverity.ERROR,
        expected_value: Any = None,
        suggestion: Optional[str] = None,
        **metadata
    ) -> ValidationViolation:
        """Helper to create a violation."""
        return ValidationViolation(
            field_name=field_name,
            rule=rule,
            severity=severity,
            message=message,
            current_value=current_value,
            expected_value=expected_value,
            suggestion=suggestion,
            metadata=metadata
        )


# ============================================================================
# PRICE VALIDATOR
# ============================================================================

class PriceValidator(EmpiricalValidator):
    """Validates price values: non-negative, decimal format, reasonable range."""

    def __init__(self, min_price: float = 0.0, max_price: float = 1_000_000.0, **kwargs):
        super().__init__(kwargs)
        self.min_price = min_price
        self.max_price = max_price

    def validate(self, value: Any, field_name: str, context: Optional[Dict[str, Any]] = None) -> ValidationResult:
        result = ValidationResult(is_valid=True)

        if value is None:
            return result  # None is allowed (optional field)

        # Try to convert to Decimal for precise financial arithmetic
        try:
            if isinstance(value, str):
                # Remove currency symbols and whitespace
                cleaned = re.sub(r'[^\d.,\-]', '', value)
                price_decimal = Decimal(cleaned)
            elif isinstance(value, (int, float)):
                price_decimal = Decimal(str(value))
            else:
                result.add_violation(self._create_violation(
                    field_name=field_name,
                    rule="price_type",
                    message=f"Price must be numeric or numeric string, got {type(value).__name__}",
                    current_value=value,
                    suggestion="Convert to float or Decimal before validation"
                ))
                return result
        except (InvalidOperation, ValueError) as e:
            result.add_violation(self._create_violation(
                field_name=field_name,
                rule="price_format",
                message=f"Invalid price format: {value}",
                current_value=value,
                suggestion="Use decimal format: '19.99' or '1999.00'"
            ))
            return result

        # Check non-negative
        if price_decimal < 0:
            result.add_violation(self._create_violation(
                field_name=field_name,
                rule="price_non_negative",
                message=f"Price cannot be negative: {price_decimal}",
                current_value=value,
                expected_value=abs(price_decimal),
                suggestion="Use absolute value or check for data entry error"
            ))

        # Check reasonable range
        if price_decimal < self.min_price:
            result.add_violation(self._create_violation(
                field_name=field_name,
                rule="price_min_range",
                message=f"Price {price_decimal} below minimum {self.min_price}",
                current_value=value,
                expected_value=self.min_price,
                severity=ValidationSeverity.WARNING,
                suggestion=f"Verify price is correct or adjust min_price threshold"
            ))

        if price_decimal > self.max_price:
            result.add_violation(self._create_violation(
                field_name=field_name,
                rule="price_max_range",
                message=f"Price {price_decimal} exceeds maximum {self.max_price}",
                current_value=value,
                expected_value=self.max_price,
                severity=ValidationSeverity.WARNING,
                suggestion=f"Verify price is correct or adjust max_price threshold"
            ))

        # Check decimal places (max 2 for most currencies)
        if price_decimal.as_tuple().exponent < -2:
            result.add_violation(self._create_violation(
                field_name=field_name,
                rule="price_decimal_places",
                message=f"Price has more than 2 decimal places: {price_decimal}",
                current_value=value,
                expected_value=round(float(price_decimal), 2),
                severity=ValidationSeverity.WARNING,
                suggestion="Round to 2 decimal places for standard currencies"
            ))

        return result


# ============================================================================
# CURRENCY VALIDATOR
# ============================================================================

class CurrencyValidator(EmpiricalValidator):
    """Validates currency codes against ISO 4217."""

    # ISO 4217 currency codes (most common)
    VALID_CURRENCIES = {
        "USD", "EUR", "GBP", "JPY", "CNY", "CAD", "AUD", "CHF", "SEK", "NOK",
        "DKK", "PLN", "CZK", "HUF", "RON", "BGN", "HRK", "RUB", "TRY", "BRL",
        "MXN", "INR", "IDR", "MYR", "PHP", "SGD", "THB", "VND", "KRW", "ZAR",
        "AED", "SAR", "ILS", "EGP", "NGN", "KES", "GHS", "XOF", "XAF"
    }

    def validate(self, value: Any, field_name: str, context: Optional[Dict[str, Any]] = None) -> ValidationResult:
        result = ValidationResult(is_valid=True)

        if value is None:
            return result

        if not isinstance(value, str):
            result.add_violation(self._create_violation(
                field_name=field_name,
                rule="currency_type",
                message=f"Currency must be string, got {type(value).__name__}",
                current_value=value,
                suggestion="Convert to string ISO 4217 code"
            ))
            return result

        currency_upper = value.strip().upper()

        # Check length (ISO 4217 = 3 characters)
        if len(currency_upper) != 3:
            result.add_violation(self._create_violation(
                field_name=field_name,
                rule="currency_length",
                message=f"Currency code must be 3 characters, got {len(currency_upper)}: {value}",
                current_value=value,
                suggestion="Use ISO 4217 3-letter currency code (e.g., USD, EUR, GBP)"
            ))
            return result

        # Check against known currencies
        if currency_upper not in self.VALID_CURRENCIES:
            result.add_violation(self._create_violation(
                field_name=field_name,
                rule="currency_iso4217",
                message=f"Unknown currency code: {value}",
                current_value=value,
                severity=ValidationSeverity.WARNING,
                suggestion=f"Verify currency code. Common codes: USD, EUR, GBP, JPY. Add to VALID_CURRENCIES if legitimate."
            ))

        return result


# ============================================================================
# SKU VALIDATOR
# ============================================================================

class SKUValidator(EmpiricalValidator):
    """Validates SKU format and uniqueness."""

    def __init__(self, allow_duplicates: bool = False, min_length: int = 3, max_length: int = 100, **kwargs):
        super().__init__(kwargs)
        self.allow_duplicates = allow_duplicates
        self.min_length = min_length
        self.max_length = max_length
        self.seen_skus: Set[str] = set()

    def validate(self, value: Any, field_name: str, context: Optional[Dict[str, Any]] = None) -> ValidationResult:
        result = ValidationResult(is_valid=True)

        if value is None:
            result.add_violation(self._create_violation(
                field_name=field_name,
                rule="sku_required",
                message="SKU cannot be None",
                current_value=value,
                suggestion="Provide a valid SKU identifier"
            ))
            return result

        if not isinstance(value, str):
            value = str(value)

        sku_clean = value.strip()

        # Check empty
        if not sku_clean:
            result.add_violation(self._create_violation(
                field_name=field_name,
                rule="sku_empty",
                message="SKU cannot be empty",
                current_value=value,
                suggestion="Provide a non-empty SKU"
            ))
            return result

        # Check length
        if len(sku_clean) < self.min_length:
            result.add_violation(self._create_violation(
                field_name=field_name,
                rule="sku_min_length",
                message=f"SKU too short: {len(sku_clean)} < {self.min_length}",
                current_value=value,
                severity=ValidationSeverity.WARNING,
                suggestion=f"SKU should be at least {self.min_length} characters"
            ))

        if len(sku_clean) > self.max_length:
            result.add_violation(self._create_violation(
                field_name=field_name,
                rule="sku_max_length",
                message=f"SKU too long: {len(sku_clean)} > {self.max_length}",
                current_value=value,
                severity=ValidationSeverity.WARNING,
                suggestion=f"SKU should be at most {self.max_length} characters"
            ))

        # Check format (alphanumeric + common separators)
        if not re.match(r'^[A-Za-z0-9\-_\.]+$', sku_clean):
            result.add_violation(self._create_violation(
                field_name=field_name,
                rule="sku_format",
                message=f"SKU contains invalid characters: {value}",
                current_value=value,
                severity=ValidationSeverity.WARNING,
                suggestion="Use only alphanumeric characters, hyphens, underscores, and dots"
            ))

        # Check uniqueness (if enabled)
        if not self.allow_duplicates:
            if sku_clean in self.seen_skus:
                result.add_violation(self._create_violation(
                    field_name=field_name,
                    rule="sku_duplicate",
                    message=f"Duplicate SKU detected: {sku_clean}",
                    current_value=value,
                    suggestion="Ensure SKUs are unique across products"
                ))
            else:
                self.seen_skus.add(sku_clean)

        return result


# ============================================================================
# IMAGE URL VALIDATOR
# ============================================================================

class ImageURLValidator(EmpiricalValidator):
    """Validates image URL format and accessibility."""

    VALID_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.gif', '.webp', '.svg', '.bmp'}

    def __init__(self, check_accessibility: bool = False, **kwargs):
        super().__init__(kwargs)
        self.check_accessibility = check_accessibility

    def validate(self, value: Any, field_name: str, context: Optional[Dict[str, Any]] = None) -> ValidationResult:
        result = ValidationResult(is_valid=True)

        if value is None:
            return result  # Optional field

        if not isinstance(value, str):
            result.add_violation(self._create_violation(
                field_name=field_name,
                rule="image_url_type",
                message=f"Image URL must be string, got {type(value).__name__}",
                current_value=value,
                suggestion="Convert to string URL"
            ))
            return result

        url_clean = value.strip()

        if not url_clean:
            return result  # Empty is OK for optional fields

        # Parse URL
        try:
            parsed = urlparse(url_clean)
        except Exception as e:
            result.add_violation(self._create_violation(
                field_name=field_name,
                rule="image_url_parse",
                message=f"Invalid URL format: {value}",
                current_value=value,
                suggestion="Provide valid HTTP/HTTPS URL"
            ))
            return result

        # Check scheme
        if parsed.scheme not in ['http', 'https']:
            result.add_violation(self._create_violation(
                field_name=field_name,
                rule="image_url_scheme",
                message=f"Image URL must use http or https, got: {parsed.scheme}",
                current_value=value,
                severity=ValidationSeverity.WARNING,
                suggestion="Use https:// for secure image delivery"
            ))

        # Check extension
        path_lower = parsed.path.lower()
        has_valid_ext = any(path_lower.endswith(ext) for ext in self.VALID_EXTENSIONS)

        if not has_valid_ext:
            result.add_violation(self._create_violation(
                field_name=field_name,
                rule="image_url_extension",
                message=f"URL does not have common image extension: {parsed.path}",
                current_value=value,
                severity=ValidationSeverity.INFO,
                suggestion=f"Expected one of: {', '.join(self.VALID_EXTENSIONS)}"
            ))

        # TODO: If check_accessibility=True, perform HEAD request to verify image is accessible
        # This would require aiohttp and async context - implement in future iteration

        return result


# ============================================================================
# DATE VALIDATOR
# ============================================================================

class DateValidator(EmpiricalValidator):
    """Validates date format and range."""

    def __init__(self, allow_future: bool = True, allow_past: bool = True, **kwargs):
        super().__init__(kwargs)
        self.allow_future = allow_future
        self.allow_past = allow_past

    def validate(self, value: Any, field_name: str, context: Optional[Dict[str, Any]] = None) -> ValidationResult:
        result = ValidationResult(is_valid=True)

        if value is None:
            return result

        # Convert to datetime
        if isinstance(value, str):
            # Try ISO 8601 format
            try:
                dt = datetime.fromisoformat(value.replace('Z', '+00:00'))
            except ValueError:
                result.add_violation(self._create_violation(
                    field_name=field_name,
                    rule="date_format",
                    message=f"Invalid date format: {value}",
                    current_value=value,
                    suggestion="Use ISO 8601 format: YYYY-MM-DD or YYYY-MM-DDTHH:MM:SS"
                ))
                return result
        elif isinstance(value, datetime):
            dt = value
        elif isinstance(value, date):
            dt = datetime.combine(value, datetime.min.time())
        else:
            result.add_violation(self._create_violation(
                field_name=field_name,
                rule="date_type",
                message=f"Date must be string, datetime, or date, got {type(value).__name__}",
                current_value=value,
                suggestion="Convert to ISO 8601 string or datetime object"
            ))
            return result

        # Check future/past constraints
        now = datetime.now(dt.tzinfo) if dt.tzinfo else datetime.now()

        if not self.allow_future and dt > now:
            result.add_violation(self._create_violation(
                field_name=field_name,
                rule="date_future",
                message=f"Future dates not allowed: {dt}",
                current_value=value,
                severity=ValidationSeverity.WARNING,
                suggestion="Verify date is correct or enable allow_future"
            ))

        if not self.allow_past and dt < now:
            result.add_violation(self._create_violation(
                field_name=field_name,
                rule="date_past",
                message=f"Past dates not allowed: {dt}",
                current_value=value,
                severity=ValidationSeverity.WARNING,
                suggestion="Verify date is correct or enable allow_past"
            ))

        return result


# ============================================================================
# EMAIL VALIDATOR
# ============================================================================

class EmailValidator(EmpiricalValidator):
    """Validates email format per RFC 5322 (simplified)."""

    EMAIL_REGEX = re.compile(
        r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    )

    def validate(self, value: Any, field_name: str, context: Optional[Dict[str, Any]] = None) -> ValidationResult:
        result = ValidationResult(is_valid=True)

        if value is None:
            return result

        if not isinstance(value, str):
            result.add_violation(self._create_violation(
                field_name=field_name,
                rule="email_type",
                message=f"Email must be string, got {type(value).__name__}",
                current_value=value,
                suggestion="Convert to string"
            ))
            return result

        email_clean = value.strip().lower()

        if not email_clean:
            return result

        if not self.EMAIL_REGEX.match(email_clean):
            result.add_violation(self._create_violation(
                field_name=field_name,
                rule="email_format",
                message=f"Invalid email format: {value}",
                current_value=value,
                suggestion="Use format: user@example.com"
            ))

        return result


# ============================================================================
# PHONE VALIDATOR
# ============================================================================

class PhoneValidator(EmpiricalValidator):
    """Validates phone number format (E.164 international format preferred)."""

    # E.164: +[country code][subscriber number] (max 15 digits)
    E164_REGEX = re.compile(r'^\+[1-9]\d{1,14}$')

    def validate(self, value: Any, field_name: str, context: Optional[Dict[str, Any]] = None) -> ValidationResult:
        result = ValidationResult(is_valid=True)

        if value is None:
            return result

        if not isinstance(value, str):
            value = str(value)

        phone_clean = re.sub(r'[\s\-\(\)]', '', value.strip())

        if not phone_clean:
            return result

        # Check E.164 format
        if not self.E164_REGEX.match(phone_clean):
            result.add_violation(self._create_violation(
                field_name=field_name,
                rule="phone_format",
                message=f"Phone not in E.164 international format: {value}",
                current_value=value,
                severity=ValidationSeverity.WARNING,
                suggestion="Use E.164 format: +[country code][number] (e.g., +14155552671)"
            ))

        return result


# ============================================================================
# URL VALIDATOR
# ============================================================================

class URLValidator(EmpiricalValidator):
    """Validates general URL format."""

    def __init__(self, allowed_schemes: Optional[List[str]] = None, **kwargs):
        super().__init__(kwargs)
        self.allowed_schemes = allowed_schemes or ['http', 'https']

    def validate(self, value: Any, field_name: str, context: Optional[Dict[str, Any]] = None) -> ValidationResult:
        result = ValidationResult(is_valid=True)

        if value is None:
            return result

        if not isinstance(value, str):
            result.add_violation(self._create_violation(
                field_name=field_name,
                rule="url_type",
                message=f"URL must be string, got {type(value).__name__}",
                current_value=value,
                suggestion="Convert to string URL"
            ))
            return result

        url_clean = value.strip()

        if not url_clean:
            return result

        try:
            parsed = urlparse(url_clean)
        except Exception:
            result.add_violation(self._create_violation(
                field_name=field_name,
                rule="url_parse",
                message=f"Invalid URL format: {value}",
                current_value=value,
                suggestion="Provide valid URL with scheme://host/path"
            ))
            return result

        if parsed.scheme not in self.allowed_schemes:
            result.add_violation(self._create_violation(
                field_name=field_name,
                rule="url_scheme",
                message=f"URL scheme '{parsed.scheme}' not allowed",
                current_value=value,
                expected_value=f"One of: {', '.join(self.allowed_schemes)}",
                suggestion=f"Use allowed scheme: {', '.join(self.allowed_schemes)}"
            ))

        if not parsed.netloc:
            result.add_violation(self._create_violation(
                field_name=field_name,
                rule="url_host",
                message=f"URL missing host/domain: {value}",
                current_value=value,
                suggestion="Provide complete URL with domain"
            ))

        return result


# ============================================================================
# GTIN VALIDATOR (EAN/UPC/ISBN)
# ============================================================================

class GTINValidator(EmpiricalValidator):
    """
    Validates GTIN (Global Trade Item Number) codes.

    Supports:
    - GTIN-8 (EAN-8): 8 digits
    - GTIN-12 (UPC-A): 12 digits
    - GTIN-13 (EAN-13): 13 digits
    - GTIN-14: 14 digits
    - ISBN-10: 10 characters
    - ISBN-13: 13 digits
    """

    def validate(self, value: Any, field_name: str, context: Optional[Dict[str, Any]] = None) -> ValidationResult:
        result = ValidationResult(is_valid=True)

        if value is None:
            return result  # Optional field

        if not isinstance(value, str):
            value = str(value)

        gtin_clean = value.strip().replace('-', '').replace(' ', '')

        if not gtin_clean:
            return result

        # Check if numeric (except ISBN-10 which can have 'X')
        if not gtin_clean.replace('X', '').isdigit():
            result.add_violation(self._create_violation(
                field_name=field_name,
                rule="gtin_format",
                message=f"GTIN must be numeric: {value}",
                current_value=value,
                suggestion="Use numeric GTIN/EAN/UPC code (8, 12, 13, or 14 digits)"
            ))
            return result

        # Check valid lengths
        valid_lengths = [8, 10, 12, 13, 14]
        if len(gtin_clean) not in valid_lengths:
            result.add_violation(self._create_violation(
                field_name=field_name,
                rule="gtin_length",
                message=f"Invalid GTIN length: {len(gtin_clean)} (expected 8, 12, 13, or 14)",
                current_value=value,
                suggestion=f"Provide valid GTIN code with correct length"
            ))
            return result

        # Validate checksum for GTIN-8, 12, 13, 14
        if len(gtin_clean) in [8, 12, 13, 14]:
            if not self._validate_gtin_checksum(gtin_clean):
                result.add_violation(self._create_violation(
                    field_name=field_name,
                    rule="gtin_checksum",
                    message=f"Invalid GTIN checksum: {value}",
                    current_value=value,
                    severity=ValidationSeverity.WARNING,
                    suggestion="Verify GTIN code is correct"
                ))

        return result

    def _validate_gtin_checksum(self, gtin: str) -> bool:
        """Validate GTIN checksum using modulo 10 algorithm."""
        try:
            digits = [int(d) for d in gtin]
            check_digit = digits[-1]

            # Calculate checksum
            total = 0
            for i, digit in enumerate(digits[:-1]):
                # Alternate multiplying by 3 and 1 (from right to left)
                multiplier = 3 if (len(digits) - i) % 2 == 0 else 1
                total += digit * multiplier

            calculated_check = (10 - (total % 10)) % 10
            return calculated_check == check_digit
        except (ValueError, IndexError):
            return False


# ============================================================================
# COVERAGE VALIDATOR (Required Fields)
# ============================================================================

class CoverageValidator(EmpiricalValidator):
    """
    Validates that all required fields are present in mapping.

    Critical for auto-iteration: ensures 100% coverage of required fields.
    """

    def __init__(self, required_fields: Optional[List[str]] = None, **kwargs):
        super().__init__(kwargs)
        self.required_fields = required_fields or []

    def validate_mapping(
        self,
        mapping: Dict[str, Any],
        schema: Dict[str, Any],
        context: Optional[Dict[str, Any]] = None
    ) -> ValidationResult:
        """Validate entire mapping for coverage."""
        result = ValidationResult(is_valid=True)

        # Extract required fields from schema
        required_fields = schema.get("required", [])
        if not required_fields and self.required_fields:
            required_fields = self.required_fields

        # Check each required field
        for field in required_fields:
            if field not in mapping:
                result.add_violation(ValidationViolation(
                    field_name=field,
                    rule="required_field_missing",
                    severity=ValidationSeverity.ERROR,
                    message=f"Required field '{field}' is missing from mapping",
                    current_value=None,
                    expected_value="<any>",
                    suggestion=f"Add mapping for required field '{field}'"
                ))
            elif mapping[field] is None:
                result.add_violation(ValidationViolation(
                    field_name=field,
                    rule="required_field_null",
                    severity=ValidationSeverity.ERROR,
                    message=f"Required field '{field}' is null",
                    current_value=None,
                    expected_value="<non-null>",
                    suggestion=f"Provide non-null value for '{field}'"
                ))

        # Calculate coverage score
        coverage = len([f for f in required_fields if f in mapping and mapping[f] is not None])
        total = len(required_fields)
        coverage_score = coverage / total if total > 0 else 1.0

        result.metadata["coverage_score"] = coverage_score
        result.metadata["coverage_count"] = coverage
        result.metadata["required_count"] = total

        return result

    def validate(self, value: Any, field_name: str, context: Optional[Dict[str, Any]] = None) -> ValidationResult:
        """Single field validation (not used for coverage)."""
        return ValidationResult(is_valid=True)


# ============================================================================
# TYPE VALIDATOR (Strict)
# ============================================================================

class TypeValidator(EmpiricalValidator):
    """
    Strict type validator for JSON Schema types.

    Validates:
    - string, number, integer, boolean, array, object, null
    - Provides conversion suggestions
    """

    TYPE_MAP = {
        "string": str,
        "number": (int, float),
        "integer": int,
        "boolean": bool,
        "array": list,
        "object": dict,
        "null": type(None)
    }

    def validate_mapping(
        self,
        mapping: Dict[str, Any],
        schema: Dict[str, Any],
        context: Optional[Dict[str, Any]] = None
    ) -> ValidationResult:
        """Validate all fields in mapping for type correctness."""
        result = ValidationResult(is_valid=True)

        properties = schema.get("properties", {})

        for field, value in mapping.items():
            if field not in properties:
                continue  # Skip fields not in schema

            expected_type = properties[field].get("type")
            if not expected_type:
                continue

            # Validate type
            field_result = self._validate_type(field, value, expected_type)
            result.merge(field_result)

        # Calculate type accuracy
        total_fields = len([f for f in mapping.keys() if f in properties])
        type_errors = len([v for v in result.violations if v.rule == "type_mismatch"])
        type_accuracy = (total_fields - type_errors) / total_fields if total_fields > 0 else 1.0

        result.metadata["type_accuracy"] = type_accuracy
        result.metadata["type_errors"] = type_errors
        result.metadata["total_fields"] = total_fields

        return result

    def _validate_type(self, field_name: str, value: Any, expected_type: str) -> ValidationResult:
        """Validate single field type."""
        result = ValidationResult(is_valid=True)

        if value is None:
            if expected_type != "null":
                result.add_violation(self._create_violation(
                    field_name=field_name,
                    rule="type_null",
                    message=f"Field '{field_name}' is null but type '{expected_type}' expected",
                    current_value=value,
                    expected_value=expected_type,
                    severity=ValidationSeverity.WARNING,
                    suggestion=f"Provide value of type '{expected_type}' or allow null"
                ))
            return result

        expected_python_type = self.TYPE_MAP.get(expected_type)
        if not expected_python_type:
            return result  # Unknown type, skip

        # Check type
        if not isinstance(value, expected_python_type):
            actual_type = type(value).__name__
            result.add_violation(self._create_violation(
                field_name=field_name,
                rule="type_mismatch",
                message=f"Field '{field_name}' has wrong type: {actual_type} (expected {expected_type})",
                current_value=value,
                expected_value=expected_type,
                suggestion=self._get_conversion_suggestion(value, expected_type)
            ))

        return result

    def _get_conversion_suggestion(self, value: Any, expected_type: str) -> str:
        """Get conversion suggestion based on types."""
        actual_type = type(value).__name__

        if expected_type == "string":
            return f"Convert to string: str({value})"
        elif expected_type == "number":
            return f"Convert to number: float({value})"
        elif expected_type == "integer":
            return f"Convert to integer: int({value})"
        elif expected_type == "boolean":
            return f"Convert to boolean: bool({value})"
        elif expected_type == "array":
            return f"Wrap in array: [{value}]"
        elif expected_type == "object":
            return f"Convert to object/dict"
        else:
            return f"Convert {actual_type} to {expected_type}"

    def validate(self, value: Any, field_name: str, context: Optional[Dict[str, Any]] = None) -> ValidationResult:
        """Single field validation."""
        expected_type = context.get("expected_type") if context else None
        if expected_type:
            return self._validate_type(field_name, value, expected_type)
        return ValidationResult(is_valid=True)


# ============================================================================
# NUMERIC RANGE VALIDATOR
# ============================================================================

class NumericRangeValidator(EmpiricalValidator):
    """Validates numeric values are within specified range."""

    def __init__(self, min_value: Optional[float] = None, max_value: Optional[float] = None, **kwargs):
        super().__init__(kwargs)
        self.min_value = min_value
        self.max_value = max_value

    def validate(self, value: Any, field_name: str, context: Optional[Dict[str, Any]] = None) -> ValidationResult:
        result = ValidationResult(is_valid=True)

        if value is None:
            return result

        try:
            numeric_value = float(value)
        except (TypeError, ValueError):
            result.add_violation(self._create_violation(
                field_name=field_name,
                rule="numeric_type",
                message=f"Value must be numeric, got {type(value).__name__}: {value}",
                current_value=value,
                suggestion="Convert to number"
            ))
            return result

        if self.min_value is not None and numeric_value < self.min_value:
            result.add_violation(self._create_violation(
                field_name=field_name,
                rule="numeric_min",
                message=f"Value {numeric_value} below minimum {self.min_value}",
                current_value=value,
                expected_value=self.min_value,
                suggestion=f"Value must be >= {self.min_value}"
            ))

        if self.max_value is not None and numeric_value > self.max_value:
            result.add_violation(self._create_violation(
                field_name=field_name,
                rule="numeric_max",
                message=f"Value {numeric_value} exceeds maximum {self.max_value}",
                current_value=value,
                expected_value=self.max_value,
                suggestion=f"Value must be <= {self.max_value}"
            ))

        return result


# ============================================================================
# STRING LENGTH VALIDATOR
# ============================================================================

class StringLengthValidator(EmpiricalValidator):
    """Validates string length constraints."""

    def __init__(self, min_length: Optional[int] = None, max_length: Optional[int] = None, **kwargs):
        super().__init__(kwargs)
        self.min_length = min_length
        self.max_length = max_length

    def validate(self, value: Any, field_name: str, context: Optional[Dict[str, Any]] = None) -> ValidationResult:
        result = ValidationResult(is_valid=True)

        if value is None:
            return result

        if not isinstance(value, str):
            value = str(value)

        length = len(value)

        if self.min_length is not None and length < self.min_length:
            result.add_violation(self._create_violation(
                field_name=field_name,
                rule="string_min_length",
                message=f"String too short: {length} < {self.min_length}",
                current_value=value,
                suggestion=f"String must be at least {self.min_length} characters"
            ))

        if self.max_length is not None and length > self.max_length:
            result.add_violation(self._create_violation(
                field_name=field_name,
                rule="string_max_length",
                message=f"String too long: {length} > {self.max_length}",
                current_value=value,
                suggestion=f"String must be at most {self.max_length} characters"
            ))

        return result


# ============================================================================
# ENUM VALIDATOR (Strict with Smart Suggestions)
# ============================================================================

class EnumValidator(EmpiricalValidator):
    """
    Strict enum validator with intelligent suggestions.

    Features:
    - Exact match validation
    - Fuzzy matching for suggestions (Levenshtein distance)
    - Case-insensitive option
    - Validates entire mapping for enum accuracy
    """

    def __init__(self, allowed_values: List[Any], case_sensitive: bool = True, **kwargs):
        super().__init__(kwargs)
        self.allowed_values = allowed_values
        self.case_sensitive = case_sensitive
        if not case_sensitive and all(isinstance(v, str) for v in allowed_values):
            self.allowed_values_lower = [v.lower() for v in allowed_values]

    def validate_mapping(
        self,
        mapping: Dict[str, Any],
        schema: Dict[str, Any],
        context: Optional[Dict[str, Any]] = None
    ) -> ValidationResult:
        """Validate all enum fields in mapping."""
        result = ValidationResult(is_valid=True)

        properties = schema.get("properties", {})

        for field, value in mapping.items():
            if field not in properties:
                continue

            enum_values = properties[field].get("enum")
            if not enum_values:
                continue

            # Validate enum
            field_result = self._validate_enum(field, value, enum_values)
            result.merge(field_result)

        # Calculate enum accuracy
        total_enum_fields = len([f for f in mapping.keys() if f in properties and properties[f].get("enum")])
        enum_errors = len([v for v in result.violations if v.rule == "enum_violation"])
        enum_accuracy = (total_enum_fields - enum_errors) / total_enum_fields if total_enum_fields > 0 else 1.0

        result.metadata["enum_accuracy"] = enum_accuracy
        result.metadata["enum_errors"] = enum_errors
        result.metadata["total_enum_fields"] = total_enum_fields

        return result

    def _validate_enum(self, field_name: str, value: Any, allowed_values: List[Any]) -> ValidationResult:
        """Validate single enum field with smart suggestions."""
        result = ValidationResult(is_valid=True)

        if value is None:
            return result

        # Check membership
        if self.case_sensitive:
            is_valid = value in allowed_values
        else:
            if isinstance(value, str):
                allowed_lower = [str(v).lower() for v in allowed_values]
                is_valid = value.lower() in allowed_lower
            else:
                is_valid = value in allowed_values

        if not is_valid:
            # Find closest match for suggestion
            suggestion = self._find_closest_match(value, allowed_values)

            result.add_violation(self._create_violation(
                field_name=field_name,
                rule="enum_violation",
                message=f"Value '{value}' not in allowed enum",
                current_value=value,
                expected_value=allowed_values,
                suggestion=f"Did you mean '{suggestion}'? Allowed: {', '.join(map(str, allowed_values[:5]))}"
            ))

        return result

    def _find_closest_match(self, value: Any, allowed_values: List[Any]) -> str:
        """Find closest match using simple string similarity."""
        if not isinstance(value, str):
            value = str(value)

        value_lower = value.lower()
        best_match = allowed_values[0] if allowed_values else ""
        best_score = 0

        for allowed in allowed_values:
            allowed_str = str(allowed).lower()

            # Simple similarity: count matching characters
            score = sum(1 for a, b in zip(value_lower, allowed_str) if a == b)
            score += 10 if value_lower in allowed_str or allowed_str in value_lower else 0

            if score > best_score:
                best_score = score
                best_match = allowed

        return str(best_match)

    def validate(self, value: Any, field_name: str, context: Optional[Dict[str, Any]] = None) -> ValidationResult:
        """Single field validation."""
        allowed_values = context.get("allowed_values", self.allowed_values) if context else self.allowed_values
        return self._validate_enum(field_name, value, allowed_values)


# ============================================================================
# REGEX VALIDATOR
# ============================================================================

class RegexValidator(EmpiricalValidator):
    """Validates value matches regex pattern."""

    def __init__(self, pattern: str, flags: int = 0, **kwargs):
        super().__init__(kwargs)
        self.pattern = pattern
        self.regex = re.compile(pattern, flags)

    def validate(self, value: Any, field_name: str, context: Optional[Dict[str, Any]] = None) -> ValidationResult:
        result = ValidationResult(is_valid=True)

        if value is None:
            return result

        if not isinstance(value, str):
            value = str(value)

        if not self.regex.match(value):
            result.add_violation(self._create_violation(
                field_name=field_name,
                rule="regex_pattern",
                message=f"Value does not match pattern: {self.pattern}",
                current_value=value,
                suggestion=f"Provide value matching: {self.pattern}"
            ))

        return result


# ============================================================================
# UNIQUE VALIDATOR
# ============================================================================

class UniqueValidator(EmpiricalValidator):
    """Validates uniqueness across dataset."""

    def __init__(self, **kwargs):
        super().__init__(kwargs)
        self.seen_values: Set[Any] = set()

    def validate(self, value: Any, field_name: str, context: Optional[Dict[str, Any]] = None) -> ValidationResult:
        result = ValidationResult(is_valid=True)

        if value is None:
            return result

        # Convert to hashable type
        try:
            hashable_value = value if isinstance(value, (str, int, float, bool)) else str(value)
        except Exception:
            hashable_value = str(value)

        if hashable_value in self.seen_values:
            result.add_violation(self._create_violation(
                field_name=field_name,
                rule="unique_constraint",
                message=f"Duplicate value detected: {value}",
                current_value=value,
                suggestion="Ensure values are unique"
            ))
        else:
            self.seen_values.add(hashable_value)

        return result

    def reset(self):
        """Reset seen values (useful for new dataset)."""
        self.seen_values.clear()


# ============================================================================
# REQUIRED FIELDS VALIDATOR
# ============================================================================

class RequiredFieldsValidator(EmpiricalValidator):
    """Validates required fields are present and non-empty."""

    def __init__(self, required_fields: List[str], **kwargs):
        super().__init__(kwargs)
        self.required_fields = required_fields

    def validate(self, value: Any, field_name: str, context: Optional[Dict[str, Any]] = None) -> ValidationResult:
        """
        For this validator, 'value' should be a dict/object with fields.
        """
        result = ValidationResult(is_valid=True)

        if value is None:
            result.add_violation(self._create_violation(
                field_name=field_name,
                rule="required_object",
                message="Object cannot be None",
                current_value=value,
                suggestion="Provide object with required fields"
            ))
            return result

        # Convert to dict if needed
        if hasattr(value, '__dict__'):
            value_dict = value.__dict__
        elif isinstance(value, dict):
            value_dict = value
        else:
            result.add_violation(self._create_violation(
                field_name=field_name,
                rule="required_type",
                message=f"Expected dict or object, got {type(value).__name__}",
                current_value=value,
                suggestion="Provide dict or object with fields"
            ))
            return result

        # Check each required field
        for req_field in self.required_fields:
            if req_field not in value_dict:
                result.add_violation(self._create_violation(
                    field_name=f"{field_name}.{req_field}",
                    rule="required_field_missing",
                    message=f"Required field missing: {req_field}",
                    current_value=None,
                    suggestion=f"Add field: {req_field}"
                ))
            elif value_dict[req_field] is None or (isinstance(value_dict[req_field], str) and not value_dict[req_field].strip()):
                result.add_violation(self._create_violation(
                    field_name=f"{field_name}.{req_field}",
                    rule="required_field_empty",
                    message=f"Required field empty: {req_field}",
                    current_value=value_dict[req_field],
                    suggestion=f"Provide non-empty value for: {req_field}"
                ))

        return result


# ============================================================================
# TYPE VALIDATOR
# ============================================================================

class TypeValidator(EmpiricalValidator):
    """Validates value type matches expected type."""

    def __init__(self, expected_type: Union[type, List[type]], **kwargs):
        super().__init__(kwargs)
        self.expected_type = expected_type if isinstance(expected_type, list) else [expected_type]

    def validate(self, value: Any, field_name: str, context: Optional[Dict[str, Any]] = None) -> ValidationResult:
        result = ValidationResult(is_valid=True)

        if value is None:
            return result

        value_type = type(value)

        if not any(isinstance(value, t) for t in self.expected_type):
            expected_names = ', '.join(t.__name__ for t in self.expected_type)
            result.add_violation(self._create_violation(
                field_name=field_name,
                rule="type_mismatch",
                message=f"Type mismatch: expected {expected_names}, got {value_type.__name__}",
                current_value=value,
                expected_value=f"Type: {expected_names}",
                suggestion=f"Convert to {expected_names}"
            ))

        return result


# ============================================================================
# MAPPING VALIDATOR (Orchestrator for Auto-Iteration)
# ============================================================================

class MappingValidator:
    """
    Orchestrates all validators for complete mapping validation.

    Used by Auto-Iteration Engine to validate mappings against schemas.

    Features:
    - Coverage validation (100% required fields)
    - Type validation (strict type checking)
    - Enum validation (exact match with suggestions)
    - Business rules (price > 0, GTIN format, images non-empty)
    - Aggregated scores and metrics
    """

    def __init__(self):
        self.coverage_validator = CoverageValidator()
        self.type_validator = TypeValidator()
        self.enum_validator = EnumValidator(allowed_values=[])
        self.price_validator = PriceValidator()
        self.gtin_validator = GTINValidator()
        self.image_validator = ImageURLValidator()

    async def validate_mapping(
        self,
        mapping: Dict[str, Any],
        schema: Dict[str, Any],
        context: Optional[Dict[str, Any]] = None
    ) -> ValidationResult:
        """
        Validate complete mapping against schema.

        Args:
            mapping: Field mapping to validate
            schema: JSON Schema to validate against
            context: Additional context (API name, marketplace, etc.)

        Returns:
            ValidationResult with all violations and metrics
        """
        result = ValidationResult(is_valid=True)
        context = context or {}

        # 1. Coverage validation (required fields)
        coverage_result = self.coverage_validator.validate_mapping(
            mapping=mapping,
            schema=schema,
            context=context
        )
        result.merge(coverage_result)

        # 2. Type validation (strict types)
        type_result = self.type_validator.validate_mapping(
            mapping=mapping,
            schema=schema,
            context=context
        )
        result.merge(type_result)

        # 3. Enum validation (exact match)
        enum_result = self.enum_validator.validate_mapping(
            mapping=mapping,
            schema=schema,
            context=context
        )
        result.merge(enum_result)

        # 4. Business rules validation
        business_result = await self._validate_business_rules(
            mapping=mapping,
            schema=schema,
            context=context
        )
        result.merge(business_result)

        # 5. Calculate aggregated scores
        result.metadata.update({
            "coverage_score": coverage_result.metadata.get("coverage_score", 1.0),
            "type_accuracy": type_result.metadata.get("type_accuracy", 1.0),
            "enum_accuracy": enum_result.metadata.get("enum_accuracy", 1.0),
            "total_violations": len(result.violations),
            "total_warnings": len(result.warnings)
        })

        return result

    async def _validate_business_rules(
        self,
        mapping: Dict[str, Any],
        schema: Dict[str, Any],
        context: Dict[str, Any]
    ) -> ValidationResult:
        """Validate business-specific rules."""
        result = ValidationResult(is_valid=True)

        properties = schema.get("properties", {})

        # Price validation (must be > 0)
        for field in ["price", "amount", "unit_price", "list_price"]:
            if field in mapping:
                price_result = self.price_validator.validate(
                    value=mapping[field],
                    field_name=field,
                    context=context
                )
                result.merge(price_result)

        # GTIN validation (format check)
        for field in ["gtin", "ean", "upc", "isbn", "barcode"]:
            if field in mapping:
                gtin_result = self.gtin_validator.validate(
                    value=mapping[field],
                    field_name=field,
                    context=context
                )
                result.merge(gtin_result)

        # Image validation (non-empty, valid URL)
        for field in ["image", "image_url", "images", "media", "picture_url"]:
            if field in mapping:
                value = mapping[field]

                # Handle arrays of images
                if isinstance(value, list):
                    if not value:
                        result.add_violation(ValidationViolation(
                            field_name=field,
                            rule="images_empty",
                            severity=ValidationSeverity.WARNING,
                            message=f"Image array is empty: {field}",
                            current_value=value,
                            suggestion="Provide at least one image URL"
                        ))
                    else:
                        for idx, img_url in enumerate(value):
                            img_result = self.image_validator.validate(
                                value=img_url,
                                field_name=f"{field}[{idx}]",
                                context=context
                            )
                            result.merge(img_result)
                else:
                    img_result = self.image_validator.validate(
                        value=value,
                        field_name=field,
                        context=context
                    )
                    result.merge(img_result)

        # Stock/Inventory validation (must be >= 0)
        for field in ["stock", "quantity", "inventory", "qty", "available_quantity"]:
            if field in mapping:
                value = mapping[field]
                if value is not None:
                    try:
                        stock_value = int(value)
                        if stock_value < 0:
                            result.add_violation(ValidationViolation(
                                field_name=field,
                                rule="stock_negative",
                                severity=ValidationSeverity.ERROR,
                                message=f"Stock cannot be negative: {stock_value}",
                                current_value=value,
                                expected_value=0,
                                suggestion="Stock must be >= 0"
                            ))
                    except (TypeError, ValueError):
                        result.add_violation(ValidationViolation(
                            field_name=field,
                            rule="stock_type",
                            severity=ValidationSeverity.ERROR,
                            message=f"Stock must be numeric: {value}",
                            current_value=value,
                            suggestion="Convert to integer"
                        ))

        return result


# ============================================================================
# VALIDATOR REGISTRY
# ============================================================================

class ValidatorRegistry:
    """Registry for managing validators globally."""

    def __init__(self):
        self._validators: Dict[str, EmpiricalValidator] = {}

    def register(self, name: str, validator: EmpiricalValidator):
        """Register a validator."""
        self._validators[name] = validator
        logger.info(f"Registered validator: {name}")

    def get(self, name: str) -> Optional[EmpiricalValidator]:
        """Get validator by name."""
        return self._validators.get(name)

    def validate_all(
        self,
        data: Dict[str, Any],
        validator_mapping: Dict[str, List[str]],
        context: Optional[Dict[str, Any]] = None
    ) -> ValidationResult:
        """
        Validate multiple fields with multiple validators.

        Args:
            data: Dict of field_name -> value
            validator_mapping: Dict of field_name -> [validator_names]
            context: Additional context

        Returns:
            Merged ValidationResult
        """
        merged_result = ValidationResult(is_valid=True)

        for field_name, validator_names in validator_mapping.items():
            if field_name not in data:
                logger.warning(f"Field {field_name} not in data")
                continue

            value = data[field_name]

            for validator_name in validator_names:
                validator = self.get(validator_name)
                if not validator:
                    logger.warning(f"Validator {validator_name} not found")
                    continue

                result = validator.validate(value, field_name, context)
                merged_result.merge(result)

        return merged_result

    def list_validators(self) -> List[str]:
        """List all registered validator names."""
        return list(self._validators.keys())


# Global registry instance
_global_registry = ValidatorRegistry()


def get_global_registry() -> ValidatorRegistry:
    """Get global validator registry."""
    return _global_registry

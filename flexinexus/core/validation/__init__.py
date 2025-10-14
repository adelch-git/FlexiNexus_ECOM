"""
Empirical Validation System - Production-Grade Data Quality.

THE MISSING PIECE: Règles métier pour valider mappings et données
AVANT écriture en base.

Components:
- EmpiricalValidators: 15+ validators métier
- ValidationResult: Résultat avec violations + suggestions
- Validator Registry: Enregistrement dynamique de validators
"""

from .empirical_validators import (
    EmpiricalValidator,
    ValidationResult,
    ValidationViolation,
    ValidatorRegistry,
    # Built-in validators
    PriceValidator,
    CurrencyValidator,
    SKUValidator,
    ImageURLValidator,
    DateValidator,
    EmailValidator,
    PhoneValidator,
    URLValidator,
    NumericRangeValidator,
    StringLengthValidator,
    EnumValidator,
    RegexValidator,
    UniqueValidator,
    RequiredFieldsValidator,
    TypeValidator,
)

__all__ = [
    "EmpiricalValidator",
    "ValidationResult",
    "ValidationViolation",
    "ValidatorRegistry",
    "PriceValidator",
    "CurrencyValidator",
    "SKUValidator",
    "ImageURLValidator",
    "DateValidator",
    "EmailValidator",
    "PhoneValidator",
    "URLValidator",
    "NumericRangeValidator",
    "StringLengthValidator",
    "EnumValidator",
    "RegexValidator",
    "UniqueValidator",
    "RequiredFieldsValidator",
    "TypeValidator",
]

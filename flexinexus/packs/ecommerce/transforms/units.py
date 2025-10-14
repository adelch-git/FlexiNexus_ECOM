"""
Unit Conversion Transforms for E-commerce Pack.

Production-ready unit conversions for weight, dimensions, and volume.
Supports metric and imperial units with high precision.

Features:
- Weight: g, kg, oz, lb, ton
- Dimensions: mm, cm, m, in, ft
- Volume: ml, L, gal, fl_oz, m3, cm3
- Bidirectional conversions
- Precision handling
- Validation
"""

from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP
from typing import Optional, Union
from enum import Enum


# ============================================================================
# ENUMS
# ============================================================================

class WeightUnit(str, Enum):
    """Weight units."""
    GRAM = "g"
    KILOGRAM = "kg"
    OUNCE = "oz"
    POUND = "lb"
    TON = "ton"


class DimensionUnit(str, Enum):
    """Dimension units."""
    MILLIMETER = "mm"
    CENTIMETER = "cm"
    METER = "m"
    INCH = "in"
    FOOT = "ft"


class VolumeUnit(str, Enum):
    """Volume units."""
    MILLILITER = "ml"
    LITER = "L"
    GALLON = "gal"
    FLUID_OUNCE = "fl_oz"
    CUBIC_METER = "m3"
    CUBIC_CENTIMETER = "cm3"


# ============================================================================
# WEIGHT CONVERSIONS
# ============================================================================

# Conversion factors to kilograms
WEIGHT_TO_KG = {
    WeightUnit.GRAM: Decimal("0.001"),
    WeightUnit.KILOGRAM: Decimal("1.0"),
    WeightUnit.OUNCE: Decimal("0.0283495"),
    WeightUnit.POUND: Decimal("0.453592"),
    WeightUnit.TON: Decimal("1000.0"),
}


def weight_to_kg(
    value: Union[float, int, Decimal],
    from_unit: Union[str, WeightUnit],
    precision: int = 4
) -> Decimal:
    """
    Convert weight to kilograms.
    
    Args:
        value: Weight value
        from_unit: Source unit (g, kg, oz, lb, ton)
        precision: Decimal precision (default: 4)
    
    Returns:
        Weight in kilograms (Decimal)
    
    Examples:
        >>> weight_to_kg(1000, "g")
        Decimal('1.0000')
        >>> weight_to_kg(2.2, "lb")
        Decimal('0.9979')
    """
    if value < 0:
        raise ValueError(f"Weight cannot be negative: {value}")
    
    # Normalize unit
    if isinstance(from_unit, str):
        try:
            from_unit = WeightUnit(from_unit)
        except ValueError:
            raise ValueError(f"Unknown weight unit: {from_unit}")

    # Convert to Decimal for precision
    value_decimal = Decimal(str(value))

    # Get conversion factor
    factor = WEIGHT_TO_KG.get(from_unit)
    if factor is None:
        raise ValueError(f"Unknown weight unit: {from_unit}")
    
    # Convert
    result = value_decimal * factor
    
    # Round to precision
    quantize_str = f"0.{'0' * precision}"
    return result.quantize(Decimal(quantize_str), rounding=ROUND_HALF_UP)


def kg_to_weight(
    value_kg: Union[float, int, Decimal],
    to_unit: Union[str, WeightUnit],
    precision: int = 4
) -> Decimal:
    """
    Convert kilograms to target weight unit.
    
    Args:
        value_kg: Weight in kilograms
        to_unit: Target unit (g, kg, oz, lb, ton)
        precision: Decimal precision (default: 4)
    
    Returns:
        Weight in target unit (Decimal)
    
    Examples:
        >>> kg_to_weight(1.0, "g")
        Decimal('1000.0000')
        >>> kg_to_weight(1.0, "lb")
        Decimal('2.2046')
    """
    if value_kg < 0:
        raise ValueError(f"Weight cannot be negative: {value_kg}")
    
    # Normalize unit
    if isinstance(to_unit, str):
        try:
            to_unit = WeightUnit(to_unit)
        except ValueError:
            raise ValueError(f"Unknown weight unit: {to_unit}")

    # Convert to Decimal
    value_decimal = Decimal(str(value_kg))

    # Get conversion factor
    factor = WEIGHT_TO_KG.get(to_unit)
    if factor is None:
        raise ValueError(f"Unknown weight unit: {to_unit}")
    
    # Convert (divide by factor to go from kg to target)
    result = value_decimal / factor
    
    # Round to precision
    quantize_str = f"0.{'0' * precision}"
    return result.quantize(Decimal(quantize_str), rounding=ROUND_HALF_UP)


def convert_weight(
    value: Union[float, int, Decimal],
    from_unit: Union[str, WeightUnit],
    to_unit: Union[str, WeightUnit],
    precision: int = 4
) -> Decimal:
    """
    Convert weight between any two units.
    
    Args:
        value: Weight value
        from_unit: Source unit
        to_unit: Target unit
        precision: Decimal precision (default: 4)
    
    Returns:
        Weight in target unit (Decimal)
    
    Examples:
        >>> convert_weight(16, "oz", "lb")
        Decimal('1.0000')
        >>> convert_weight(1000, "g", "lb")
        Decimal('2.2046')
    """
    # Convert to kg first, then to target unit
    kg_value = weight_to_kg(value, from_unit, precision=10)  # High precision intermediate
    return kg_to_weight(kg_value, to_unit, precision=precision)


# ============================================================================
# DIMENSION CONVERSIONS
# ============================================================================

# Conversion factors to centimeters
DIMENSION_TO_CM = {
    DimensionUnit.MILLIMETER: Decimal("0.1"),
    DimensionUnit.CENTIMETER: Decimal("1.0"),
    DimensionUnit.METER: Decimal("100.0"),
    DimensionUnit.INCH: Decimal("2.54"),
    DimensionUnit.FOOT: Decimal("30.48"),
}


def dimension_to_cm(
    value: Union[float, int, Decimal],
    from_unit: Union[str, DimensionUnit],
    precision: int = 2
) -> Decimal:
    """
    Convert dimension to centimeters.
    
    Args:
        value: Dimension value
        from_unit: Source unit (mm, cm, m, in, ft)
        precision: Decimal precision (default: 2)
    
    Returns:
        Dimension in centimeters (Decimal)
    
    Examples:
        >>> dimension_to_cm(10, "mm")
        Decimal('1.00')
        >>> dimension_to_cm(12, "in")
        Decimal('30.48')
    """
    if value < 0:
        raise ValueError(f"Dimension cannot be negative: {value}")
    
    # Normalize unit
    if isinstance(from_unit, str):
        try:
            from_unit = DimensionUnit(from_unit)
        except ValueError:
            raise ValueError(f"Unknown dimension unit: {from_unit}")

    # Convert to Decimal
    value_decimal = Decimal(str(value))

    # Get conversion factor
    factor = DIMENSION_TO_CM.get(from_unit)
    if factor is None:
        raise ValueError(f"Unknown dimension unit: {from_unit}")
    
    # Convert
    result = value_decimal * factor
    
    # Round to precision
    quantize_str = f"0.{'0' * precision}"
    return result.quantize(Decimal(quantize_str), rounding=ROUND_HALF_UP)


def cm_to_dimension(
    value_cm: Union[float, int, Decimal],
    to_unit: Union[str, DimensionUnit],
    precision: int = 2
) -> Decimal:
    """
    Convert centimeters to target dimension unit.
    
    Args:
        value_cm: Dimension in centimeters
        to_unit: Target unit (mm, cm, m, in, ft)
        precision: Decimal precision (default: 2)
    
    Returns:
        Dimension in target unit (Decimal)
    
    Examples:
        >>> cm_to_dimension(100, "m")
        Decimal('1.00')
        >>> cm_to_dimension(30.48, "in")
        Decimal('12.00')
    """
    if value_cm < 0:
        raise ValueError(f"Dimension cannot be negative: {value_cm}")
    
    # Normalize unit
    if isinstance(to_unit, str):
        try:
            to_unit = DimensionUnit(to_unit)
        except ValueError:
            raise ValueError(f"Unknown dimension unit: {to_unit}")

    # Convert to Decimal
    value_decimal = Decimal(str(value_cm))

    # Get conversion factor
    factor = DIMENSION_TO_CM.get(to_unit)
    if factor is None:
        raise ValueError(f"Unknown dimension unit: {to_unit}")
    
    # Convert
    result = value_decimal / factor
    
    # Round to precision
    quantize_str = f"0.{'0' * precision}"
    return result.quantize(Decimal(quantize_str), rounding=ROUND_HALF_UP)


def convert_dimension(
    value: Union[float, int, Decimal],
    from_unit: Union[str, DimensionUnit],
    to_unit: Union[str, DimensionUnit],
    precision: int = 2
) -> Decimal:
    """
    Convert dimension between any two units.
    
    Args:
        value: Dimension value
        from_unit: Source unit
        to_unit: Target unit
        precision: Decimal precision (default: 2)
    
    Returns:
        Dimension in target unit (Decimal)
    
    Examples:
        >>> convert_dimension(12, "in", "cm")
        Decimal('30.48')
        >>> convert_dimension(100, "cm", "m")
        Decimal('1.00')
    """
    # Convert to cm first, then to target unit
    cm_value = dimension_to_cm(value, from_unit, precision=10)
    return cm_to_dimension(cm_value, to_unit, precision=precision)


# ============================================================================
# VOLUME CONVERSIONS
# ============================================================================

# Conversion factors to liters
VOLUME_TO_L = {
    VolumeUnit.MILLILITER: Decimal("0.001"),
    VolumeUnit.LITER: Decimal("1.0"),
    VolumeUnit.GALLON: Decimal("3.78541"),
    VolumeUnit.FLUID_OUNCE: Decimal("0.0295735"),
    VolumeUnit.CUBIC_METER: Decimal("1000.0"),
    VolumeUnit.CUBIC_CENTIMETER: Decimal("0.001"),
}


def volume_to_liters(
    value: Union[float, int, Decimal],
    from_unit: Union[str, VolumeUnit],
    precision: int = 4
) -> Decimal:
    """
    Convert volume to liters.
    
    Args:
        value: Volume value
        from_unit: Source unit (ml, L, gal, fl_oz, m3, cm3)
        precision: Decimal precision (default: 4)
    
    Returns:
        Volume in liters (Decimal)
    
    Examples:
        >>> volume_to_liters(1000, "ml")
        Decimal('1.0000')
        >>> volume_to_liters(1, "gal")
        Decimal('3.7854')
    """
    if value < 0:
        raise ValueError(f"Volume cannot be negative: {value}")
    
    # Normalize unit
    if isinstance(from_unit, str):
        try:
            from_unit = VolumeUnit(from_unit)
        except ValueError:
            raise ValueError(f"Unknown volume unit: {from_unit}")

    # Convert to Decimal
    value_decimal = Decimal(str(value))

    # Get conversion factor
    factor = VOLUME_TO_L.get(from_unit)
    if factor is None:
        raise ValueError(f"Unknown volume unit: {from_unit}")
    
    # Convert
    result = value_decimal * factor
    
    # Round to precision
    quantize_str = f"0.{'0' * precision}"
    return result.quantize(Decimal(quantize_str), rounding=ROUND_HALF_UP)


__all__ = [
    "WeightUnit",
    "DimensionUnit",
    "VolumeUnit",
    "weight_to_kg",
    "kg_to_weight",
    "convert_weight",
    "dimension_to_cm",
    "cm_to_dimension",
    "convert_dimension",
    "volume_to_liters",
]


"""
Tests for Units Transform.

Tests weight, dimension, and volume conversions.
NO MOCKS - Real calculations only.
"""

import pytest
from decimal import Decimal

from flexinexus.packs.ecommerce.transforms.units import (
    WeightUnit,
    DimensionUnit,
    VolumeUnit,
    weight_to_kg,
    kg_to_weight,
    convert_weight,
    dimension_to_cm,
    cm_to_dimension,
    convert_dimension,
    volume_to_liters,
)


# ============================================================================
# WEIGHT CONVERSIONS
# ============================================================================

class TestWeightConversions:
    """Test weight conversions."""
    
    def test_weight_to_kg_from_grams(self):
        """Test conversion from grams to kg."""
        result = weight_to_kg(1000, "g")
        assert result == Decimal("1.0000")
        
        result = weight_to_kg(500, "g")
        assert result == Decimal("0.5000")
    
    def test_weight_to_kg_from_pounds(self):
        """Test conversion from pounds to kg."""
        result = weight_to_kg(2.2046, "lb")
        assert result == Decimal("1.0000")
        
        result = weight_to_kg(1, "lb")
        assert result == Decimal("0.4536")
    
    def test_weight_to_kg_from_ounces(self):
        """Test conversion from ounces to kg."""
        result = weight_to_kg(35.274, "oz")
        assert result == Decimal("1.0000")
    
    def test_weight_to_kg_from_tons(self):
        """Test conversion from tons to kg."""
        result = weight_to_kg(1, "ton")
        assert result == Decimal("1000.0000")
    
    def test_weight_to_kg_same_unit(self):
        """Test conversion when already in kg."""
        result = weight_to_kg(5.5, "kg")
        assert result == Decimal("5.5000")
    
    def test_kg_to_weight_to_grams(self):
        """Test conversion from kg to grams."""
        result = kg_to_weight(1, "g")
        assert result == Decimal("1000.0000")
        
        result = kg_to_weight(0.5, "g")
        assert result == Decimal("500.0000")
    
    def test_kg_to_weight_to_pounds(self):
        """Test conversion from kg to pounds."""
        result = kg_to_weight(1, "lb")
        assert result == Decimal("2.2046")
    
    def test_convert_weight_oz_to_lb(self):
        """Test conversion from ounces to pounds."""
        result = convert_weight(16, "oz", "lb")
        assert result == Decimal("1.0000")
    
    def test_convert_weight_g_to_lb(self):
        """Test conversion from grams to pounds."""
        result = convert_weight(1000, "g", "lb")
        assert result == Decimal("2.2046")
    
    def test_weight_negative_value_raises(self):
        """Test that negative weight raises ValueError."""
        with pytest.raises(ValueError, match="cannot be negative"):
            weight_to_kg(-10, "kg")
    
    def test_weight_unknown_unit_raises(self):
        """Test that unknown unit raises ValueError."""
        with pytest.raises(ValueError, match="Unknown weight unit"):
            weight_to_kg(10, "invalid")


# ============================================================================
# DIMENSION CONVERSIONS
# ============================================================================

class TestDimensionConversions:
    """Test dimension conversions."""
    
    def test_dimension_to_cm_from_mm(self):
        """Test conversion from millimeters to cm."""
        result = dimension_to_cm(10, "mm")
        assert result == Decimal("1.00")
        
        result = dimension_to_cm(100, "mm")
        assert result == Decimal("10.00")
    
    def test_dimension_to_cm_from_meters(self):
        """Test conversion from meters to cm."""
        result = dimension_to_cm(1, "m")
        assert result == Decimal("100.00")
        
        result = dimension_to_cm(2.5, "m")
        assert result == Decimal("250.00")
    
    def test_dimension_to_cm_from_inches(self):
        """Test conversion from inches to cm."""
        result = dimension_to_cm(12, "in")
        assert result == Decimal("30.48")
        
        result = dimension_to_cm(1, "in")
        assert result == Decimal("2.54")
    
    def test_dimension_to_cm_from_feet(self):
        """Test conversion from feet to cm."""
        result = dimension_to_cm(1, "ft")
        assert result == Decimal("30.48")
        
        result = dimension_to_cm(3, "ft")
        assert result == Decimal("91.44")
    
    def test_dimension_to_cm_same_unit(self):
        """Test conversion when already in cm."""
        result = dimension_to_cm(50, "cm")
        assert result == Decimal("50.00")
    
    def test_cm_to_dimension_to_meters(self):
        """Test conversion from cm to meters."""
        result = cm_to_dimension(100, "m")
        assert result == Decimal("1.00")
        
        result = cm_to_dimension(250, "m")
        assert result == Decimal("2.50")
    
    def test_cm_to_dimension_to_inches(self):
        """Test conversion from cm to inches."""
        result = cm_to_dimension(30.48, "in")
        assert result == Decimal("12.00")
    
    def test_convert_dimension_in_to_cm(self):
        """Test conversion from inches to cm."""
        result = convert_dimension(12, "in", "cm")
        assert result == Decimal("30.48")
    
    def test_convert_dimension_m_to_cm(self):
        """Test conversion from meters to cm."""
        result = convert_dimension(1, "m", "cm")
        assert result == Decimal("100.00")
    
    def test_dimension_negative_value_raises(self):
        """Test that negative dimension raises ValueError."""
        with pytest.raises(ValueError, match="cannot be negative"):
            dimension_to_cm(-10, "cm")
    
    def test_dimension_unknown_unit_raises(self):
        """Test that unknown unit raises ValueError."""
        with pytest.raises(ValueError, match="Unknown dimension unit"):
            dimension_to_cm(10, "invalid")


# ============================================================================
# VOLUME CONVERSIONS
# ============================================================================

class TestVolumeConversions:
    """Test volume conversions."""
    
    def test_volume_to_liters_from_ml(self):
        """Test conversion from milliliters to liters."""
        result = volume_to_liters(1000, "ml")
        assert result == Decimal("1.0000")
        
        result = volume_to_liters(500, "ml")
        assert result == Decimal("0.5000")
    
    def test_volume_to_liters_from_gallons(self):
        """Test conversion from gallons to liters."""
        result = volume_to_liters(1, "gal")
        assert result == Decimal("3.7854")
    
    def test_volume_to_liters_from_fluid_ounces(self):
        """Test conversion from fluid ounces to liters."""
        result = volume_to_liters(33.814, "fl_oz")
        assert result == Decimal("1.0000")
    
    def test_volume_to_liters_from_cubic_meters(self):
        """Test conversion from cubic meters to liters."""
        result = volume_to_liters(1, "m3")
        assert result == Decimal("1000.0000")
    
    def test_volume_to_liters_from_cubic_cm(self):
        """Test conversion from cubic centimeters to liters."""
        result = volume_to_liters(1000, "cm3")
        assert result == Decimal("1.0000")
    
    def test_volume_to_liters_same_unit(self):
        """Test conversion when already in liters."""
        result = volume_to_liters(2.5, "L")
        assert result == Decimal("2.5000")
    
    def test_volume_negative_value_raises(self):
        """Test that negative volume raises ValueError."""
        with pytest.raises(ValueError, match="cannot be negative"):
            volume_to_liters(-10, "L")
    
    def test_volume_unknown_unit_raises(self):
        """Test that unknown unit raises ValueError."""
        with pytest.raises(ValueError, match="Unknown volume unit"):
            volume_to_liters(10, "invalid")


# ============================================================================
# PRECISION TESTS
# ============================================================================

class TestPrecision:
    """Test precision handling."""
    
    def test_weight_precision_default(self):
        """Test default precision (4 decimals)."""
        result = weight_to_kg(1.23456789, "kg")
        assert str(result) == "1.2346"  # Rounded to 4 decimals
    
    def test_weight_precision_custom(self):
        """Test custom precision."""
        result = weight_to_kg(1.23456789, "kg", precision=2)
        assert str(result) == "1.23"
    
    def test_dimension_precision_default(self):
        """Test default precision (2 decimals)."""
        result = dimension_to_cm(1.23456789, "cm")
        assert str(result) == "1.23"
    
    def test_dimension_precision_custom(self):
        """Test custom precision."""
        result = dimension_to_cm(1.23456789, "cm", precision=4)
        assert str(result) == "1.2346"


# ============================================================================
# EDGE CASES
# ============================================================================

class TestEdgeCases:
    """Test edge cases."""
    
    def test_weight_zero(self):
        """Test zero weight."""
        result = weight_to_kg(0, "kg")
        assert result == Decimal("0.0000")
    
    def test_dimension_zero(self):
        """Test zero dimension."""
        result = dimension_to_cm(0, "cm")
        assert result == Decimal("0.00")
    
    def test_volume_zero(self):
        """Test zero volume."""
        result = volume_to_liters(0, "L")
        assert result == Decimal("0.0000")
    
    def test_weight_very_large(self):
        """Test very large weight."""
        result = weight_to_kg(1000000, "kg")
        assert result == Decimal("1000000.0000")
    
    def test_weight_very_small(self):
        """Test very small weight."""
        result = weight_to_kg(0.0001, "kg")
        assert result == Decimal("0.0001")


# ============================================================================
# REAL-WORLD SCENARIOS
# ============================================================================

class TestRealWorldScenarios:
    """Test real-world e-commerce scenarios."""
    
    def test_product_weight_us_to_eu(self):
        """Test converting product weight from US (lb) to EU (kg)."""
        # Product weighs 5 lbs
        weight_kg = weight_to_kg(5, "lb")
        assert weight_kg == Decimal("2.2680")
    
    def test_product_dimensions_us_to_eu(self):
        """Test converting product dimensions from US (in) to EU (cm)."""
        # Product is 12 x 8 x 4 inches
        length_cm = dimension_to_cm(12, "in")
        width_cm = dimension_to_cm(8, "in")
        height_cm = dimension_to_cm(4, "in")
        
        assert length_cm == Decimal("30.48")
        assert width_cm == Decimal("20.32")
        assert height_cm == Decimal("10.16")
    
    def test_liquid_product_volume(self):
        """Test converting liquid product volume."""
        # Bottle is 16 fl oz
        volume_l = volume_to_liters(16, "fl_oz")
        assert volume_l == Decimal("0.4732")
    
    def test_oversized_detection(self):
        """Test detecting oversized products."""
        # Product dimensions in cm
        length_cm = dimension_to_cm(100, "in")  # 254 cm
        
        # Check if oversized (> 200 cm)
        assert length_cm > Decimal("200.00")
    
    def test_shipping_weight_calculation(self):
        """Test calculating shipping weight."""
        # Product: 2 lb, Packaging: 8 oz
        product_kg = weight_to_kg(2, "lb")
        packaging_kg = weight_to_kg(8, "oz")
        
        total_kg = product_kg + packaging_kg
        assert total_kg == Decimal("1.1340")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])


"""Unit tests for class generator."""

import pytest

from tronpy.class_generator import ClassRegistry, ObjectSignature


class TestObjectSignature:
    """Test cases for ObjectSignature class."""

    def test_signature_creation(self) -> None:
        """Test creating object signatures."""
        sig = ObjectSignature(("name", "age"))
        assert sig.properties == ("name", "age")

    def test_signature_equality(self) -> None:
        """Test that signatures with same properties are equal."""
        sig1 = ObjectSignature(("name", "age"))
        sig2 = ObjectSignature(("name", "age"))
        assert sig1 == sig2

    def test_signature_hashable(self) -> None:
        """Test that signatures can be used as dict keys."""
        sig1 = ObjectSignature(("name", "age"))
        sig2 = ObjectSignature(("name", "age"))
        sig3 = ObjectSignature(("email", "id"))

        registry = {sig1: "value1"}
        assert registry[sig2] == "value1"  # Same signature
        registry[sig3] = "value2"
        assert len(registry) == 2


class TestClassRegistry:
    """Test cases for ClassRegistry class."""

    def test_registry_initialization(self) -> None:
        """Test creating empty registry."""
        registry = ClassRegistry()
        assert len(registry.signatures) == 0
        assert len(registry.class_names) == 0

    def test_analyze_object(self) -> None:
        """Test analyzing object structure."""
        registry = ClassRegistry()
        obj = {"name": "Alice", "age": 30}
        sig = registry.analyze_object(obj)

        # Properties should be sorted
        assert sig.properties == ("age", "name")

    def test_record_object(self) -> None:
        """Test recording objects."""
        registry = ClassRegistry()
        obj1 = {"name": "Alice", "age": 30}
        obj2 = {"name": "Bob", "age": 25}

        sig1 = registry.record_object(obj1)
        sig2 = registry.record_object(obj2)

        # Same signature
        assert sig1 == sig2
        # Both recorded
        assert len(registry.signatures[sig1]) == 2

    def test_should_use_class_logic(self) -> None:
        """Test class usage decision logic."""
        registry = ClassRegistry()

        # Case 1: >1 property AND >1 occurrence - should use class
        obj1 = {"name": "Alice", "age": 30}
        obj2 = {"name": "Bob", "age": 25}
        sig = registry.record_object(obj1)
        registry.record_object(obj2)
        assert registry.should_use_class(sig) is True

        # Case 2: Single property, multiple occurrences - should NOT use class
        registry2 = ClassRegistry()
        obj3 = {"id": 1}
        obj4 = {"id": 2}
        sig2 = registry2.record_object(obj3)
        registry2.record_object(obj4)
        assert registry2.should_use_class(sig2) is False

        # Case 3: Multiple properties, single occurrence - should NOT use class
        registry3 = ClassRegistry()
        obj5 = {"name": "Alice", "age": 30}
        sig3 = registry3.record_object(obj5)
        assert registry3.should_use_class(sig3) is False

    def test_class_naming_sequence(self) -> None:
        """Test class name generation sequence."""
        registry = ClassRegistry()

        # First 26 should be A-Z
        names = [registry.generate_class_name() for _ in range(26)]
        assert names[0] == "A"
        assert names[25] == "Z"

        # Next should be A1, B1, etc.
        assert registry.generate_class_name() == "A1"
        assert registry.generate_class_name() == "B1"

    def test_assign_class_names(self) -> None:
        """Test assigning class names to signatures."""
        registry = ClassRegistry()

        # Record objects that should get classes
        obj1 = {"name": "Alice", "age": 30}
        obj2 = {"name": "Bob", "age": 25}
        sig1 = registry.record_object(obj1)
        registry.record_object(obj2)

        # Record objects that should NOT get classes (single property)
        obj3 = {"id": 1}
        obj4 = {"id": 2}
        sig2 = registry.record_object(obj3)
        registry.record_object(obj4)

        # Assign names
        registry.assign_class_names()

        # First signature should get a name
        assert sig1 in registry.class_names
        assert registry.class_names[sig1] == "A"

        # Second signature should NOT get a name (single property)
        assert sig2 not in registry.class_names

    def test_get_class_name(self) -> None:
        """Test retrieving class names."""
        registry = ClassRegistry()

        obj1 = {"name": "Alice", "age": 30}
        obj2 = {"name": "Bob", "age": 25}
        sig = registry.record_object(obj1)
        registry.record_object(obj2)

        # Before assignment
        assert registry.get_class_name(sig) is None

        # After assignment
        registry.assign_class_names()
        assert registry.get_class_name(sig) == "A"

    def test_get_class_definitions(self) -> None:
        """Test getting all class definitions."""
        registry = ClassRegistry()

        # Record multiple different structures
        obj1 = {"name": "Alice", "age": 30}
        obj2 = {"name": "Bob", "age": 25}
        registry.record_object(obj1)
        registry.record_object(obj2)

        obj3 = {"x": 1, "y": 2}
        obj4 = {"x": 3, "y": 4}
        registry.record_object(obj3)
        registry.record_object(obj4)

        registry.assign_class_names()

        definitions = registry.get_class_definitions()
        assert len(definitions) == 2
        assert definitions[0] == ("A", ("age", "name"))
        assert definitions[1] == ("B", ("x", "y"))

    def test_empty_object(self) -> None:
        """Test handling empty objects."""
        registry = ClassRegistry()
        obj = {}
        sig = registry.analyze_object(obj)
        assert sig.properties == ()

    def test_single_property_object(self) -> None:
        """Test single property objects."""
        registry = ClassRegistry()
        obj1 = {"id": 1}
        obj2 = {"id": 2}
        obj3 = {"id": 3}

        sig = registry.record_object(obj1)
        registry.record_object(obj2)
        registry.record_object(obj3)

        # Even with 3 occurrences, should not use class (only 1 property)
        assert registry.should_use_class(sig) is False

    def test_many_properties(self) -> None:
        """Test objects with many properties."""
        registry = ClassRegistry()
        obj1 = {f"prop{i}": i for i in range(20)}
        obj2 = {f"prop{i}": i * 2 for i in range(20)}

        sig = registry.record_object(obj1)
        registry.record_object(obj2)

        # Should use class (many properties, multiple occurrences)
        assert registry.should_use_class(sig) is True

    def test_class_naming_beyond_z(self) -> None:
        """Test class naming beyond Z."""
        registry = ClassRegistry()

        # Generate 30 names
        names = [registry.generate_class_name() for _ in range(30)]

        # Verify sequence
        assert names[0] == "A"
        assert names[25] == "Z"
        assert names[26] == "A1"
        assert names[27] == "B1"
        assert names[29] == "D1"

    def test_property_order_normalization(self) -> None:
        """Test that property order is normalized."""
        registry = ClassRegistry()

        # Different insertion order, same properties
        obj1 = {"z": 1, "a": 2, "m": 3}
        obj2 = {"a": 10, "m": 20, "z": 30}

        sig1 = registry.analyze_object(obj1)
        sig2 = registry.analyze_object(obj2)

        # Should be same signature (properties are sorted)
        assert sig1 == sig2
        assert sig1.properties == ("a", "m", "z")

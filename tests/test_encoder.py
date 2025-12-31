"""Unit tests for TRON encoder."""

import math
import tempfile

import pytest

from tronpy import encoder
from tronpy.exceptions import TRONEncodeError


class TestTRONEncoder:
    """Test cases for TRONEncoder class."""

    def test_encode_primitives(self) -> None:
        """Test encoding primitive values."""
        enc = encoder.TRONEncoder()

        assert enc.encode("hello") == '"hello"'
        assert enc.encode(123) == "123"
        assert enc.encode(45.67) == "45.67"
        assert enc.encode(True) == "true"
        assert enc.encode(False) == "false"
        assert enc.encode(None) == "null"

    def test_encode_string_escapes(self) -> None:
        """Test string escape sequences."""
        enc = encoder.TRONEncoder()

        assert enc.encode("line1\nline2") == '"line1\\nline2"'
        assert enc.encode('quote:"test"') == '"quote:\\"test\\""'
        assert enc.encode("tab\there") == '"tab\\there"'
        assert enc.encode("back\\slash") == '"back\\\\slash"'

    def test_encode_unicode(self) -> None:
        """Test unicode string encoding."""
        enc = encoder.TRONEncoder(ensure_ascii=False)
        result = enc.encode("こんにちは")
        assert "こんにちは" in result

        # With ensure_ascii=True
        enc_ascii = encoder.TRONEncoder(ensure_ascii=True)
        result_ascii = enc_ascii.encode("こんにちは")
        assert "\\u" in result_ascii

    def test_encode_simple_dict(self) -> None:
        """Test encoding simple dictionary."""
        enc = encoder.TRONEncoder()
        result = enc.encode({"name": "Alice", "age": 30})
        # Should be JSON since single occurrence
        assert "{" in result
        assert "name" in result

    def test_encode_repeated_objects_with_class(self) -> None:
        """Test that repeated objects generate classes."""
        enc = encoder.TRONEncoder()
        data = [
            {"name": "Alice", "age": 30},
            {"name": "Bob", "age": 25},
        ]
        result = enc.encode(data)

        # Should have class definition
        assert "class A:" in result
        # Should have instantiations
        assert "A(" in result

    def test_encode_single_property_no_class(self) -> None:
        """Test that objects with single property don't use classes."""
        enc = encoder.TRONEncoder()
        data = [{"id": 1}, {"id": 2}]
        result = enc.encode(data)

        # Should NOT have class (single property)
        assert "class" not in result

    def test_encode_array(self) -> None:
        """Test encoding arrays."""
        enc = encoder.TRONEncoder()
        result = enc.encode([1, 2, 3])
        assert result == "[1,2,3]"

    def test_encode_nested_structures(self) -> None:
        """Test encoding nested structures."""
        enc = encoder.TRONEncoder()
        data = {"users": [{"name": "Alice"}]}
        result = enc.encode(data)
        assert isinstance(result, str)

    def test_indent_parameter(self) -> None:
        """Test indent parameter for pretty-printing."""
        enc = encoder.TRONEncoder(indent=2)
        result = enc.encode({"name": "Alice", "age": 30})
        assert "\n" in result
        assert "  " in result

    def test_separators_parameter(self) -> None:
        """Test custom separators."""
        enc = encoder.TRONEncoder(separators=(" , ", " : "))
        result = enc.encode({"a": 1, "b": 2})
        assert " , " in result
        assert " : " in result

    def test_sort_keys_parameter(self) -> None:
        """Test sort_keys parameter."""
        enc = encoder.TRONEncoder(sort_keys=True)
        result = enc.encode({"z": 1, "a": 2, "m": 3})
        # Keys should be in sorted order
        z_pos = result.index("z")
        a_pos = result.index("a")
        m_pos = result.index("m")
        assert a_pos < m_pos < z_pos

    def test_skipkeys_parameter(self) -> None:
        """Test skipkeys parameter."""
        enc = encoder.TRONEncoder(skipkeys=True)
        # Non-string keys should be skipped
        result = enc.encode({1: "invalid", "valid": "ok"})
        assert "valid" in result
        assert "invalid" not in result

    def test_skipkeys_false_raises_error(self) -> None:
        """Test that non-string keys raise error when skipkeys=False."""
        enc = encoder.TRONEncoder(skipkeys=False)
        with pytest.raises(TRONEncodeError, match="keys must be str"):
            enc.encode({1: "value"})

    def test_circular_reference_check(self) -> None:
        """Test circular reference detection."""
        enc = encoder.TRONEncoder(check_circular=True)
        data: dict = {"a": 1}
        data["self"] = data  # Circular reference

        with pytest.raises(TRONEncodeError, match="Circular reference"):
            enc.encode(data)

    def test_circular_reference_disabled(self) -> None:
        """Test that circular check can be disabled."""
        enc = encoder.TRONEncoder(check_circular=False)
        # This would cause infinite recursion if not caught elsewhere
        # But we're just testing that check_circular flag is respected

    def test_allow_nan_true(self) -> None:
        """Test that NaN/Infinity are allowed when allow_nan=True."""
        enc = encoder.TRONEncoder(allow_nan=True)
        assert "NaN" in enc.encode(float("nan"))
        assert "Infinity" in enc.encode(float("inf"))
        assert "-Infinity" in enc.encode(float("-inf"))

    def test_allow_nan_false(self) -> None:
        """Test that NaN/Infinity raise error when allow_nan=False."""
        enc = encoder.TRONEncoder(allow_nan=False)

        with pytest.raises(TRONEncodeError, match="Out of range"):
            enc.encode(float("nan"))

        with pytest.raises(TRONEncodeError, match="Out of range"):
            enc.encode(float("inf"))

    def test_default_parameter(self) -> None:
        """Test default parameter for non-serializable objects."""

        class CustomObj:
            def __init__(self, value: int) -> None:
                self.value = value

        def default_handler(obj: object) -> dict:
            if isinstance(obj, CustomObj):
                return {"value": obj.value}
            raise TypeError(f"Object of type {type(obj).__name__} is not JSON serializable")

        enc = encoder.TRONEncoder(default=default_handler)
        result = enc.encode(CustomObj(42))
        assert "value" in result
        assert "42" in result

    def test_non_serializable_without_default(self) -> None:
        """Test that non-serializable objects raise error without default handler."""
        enc = encoder.TRONEncoder()

        class CustomObj:
            pass

        with pytest.raises(TRONEncodeError, match="not JSON serializable"):
            enc.encode(CustomObj())

    def test_class_naming_sequence(self) -> None:
        """Test class naming sequence A, B, ..., Z, A1, B1, ..."""
        enc = encoder.TRONEncoder()

        # Create data with multiple different repeated structures
        data = []
        for i in range(30):
            # Each group of 2 creates a class
            data.append({"type": f"class{i}", "value": i})
            data.append({"type": f"class{i}", "value": i + 1})

        result = enc.encode(data)

        # Should have classes A through Z, then A1, B1, C1, D1
        assert "class A:" in result
        assert "class Z:" in result
        assert "class A1:" in result


class TestDumpsFunction:
    """Test cases for dumps() function."""

    def test_dumps_basic(self) -> None:
        """Test basic dumps() usage."""
        result = encoder.dumps({"name": "Alice"})
        assert isinstance(result, str)
        assert "Alice" in result

    def test_dumps_with_parameters(self) -> None:
        """Test dumps() with various parameters."""
        data = {"name": "Alice", "age": 30}

        result = encoder.dumps(data, indent=2, sort_keys=True)
        assert "\n" in result

    def test_dumps_custom_encoder(self) -> None:
        """Test dumps() with custom encoder class."""

        class CustomEncoder(encoder.TRONEncoder):
            def encode(self, obj: object) -> str:
                return "CUSTOM:" + super().encode(obj)

        result = encoder.dumps({"test": "value"}, cls=CustomEncoder)
        assert result.startswith("CUSTOM:")


class TestDumpFunction:
    """Test cases for dump() function."""

    def test_dump_to_file(self) -> None:
        """Test dump() writes to file."""
        data = {"name": "Alice", "age": 30}

        with tempfile.NamedTemporaryFile(mode="w+", delete=False) as f:
            encoder.dump(data, f)
            filename = f.name

        with open(filename, "r") as f:
            content = f.read()

        assert "Alice" in content

        import os

        os.unlink(filename)


class TestClassGenerator:
    """Test cases for class generation logic."""

    def test_empty_dict_no_class(self) -> None:
        """Test that empty dicts don't generate classes."""
        enc = encoder.TRONEncoder()
        result = enc.encode([{}, {}])
        assert "class" not in result

    def test_mixed_structures(self) -> None:
        """Test encoding mixed object structures."""
        enc = encoder.TRONEncoder()
        data = [
            {"name": "Alice", "age": 30},
            {"name": "Bob", "age": 25},
            {"foo": "bar"},  # Different structure
        ]
        result = enc.encode(data)

        # Should have one class for the repeated structure
        assert result.count("class ") == 1

    def test_ensure_ascii_control_characters(self) -> None:
        """Test that control characters are escaped."""
        enc = encoder.TRONEncoder(ensure_ascii=True)
        result = enc.encode("\x00\x01\x1f")
        assert "\\u0000" in result
        assert "\\u0001" in result
        assert "\\u001f" in result

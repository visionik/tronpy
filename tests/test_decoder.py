"""Unit tests for TRON decoder."""

import tempfile

import pytest

from tronpy import decoder
from tronpy.exceptions import TRONDecodeError


class TestTRONDecoder:
    """Test cases for TRONDecoder class."""

    def test_decode_primitives(self) -> None:
        """Test decoding primitive values."""
        dec = decoder.TRONDecoder()

        assert dec.decode('"hello"') == "hello"
        assert dec.decode("123") == 123
        assert dec.decode("45.67") == 45.67
        assert dec.decode("true") is True
        assert dec.decode("false") is False
        assert dec.decode("null") is None

    def test_decode_array(self) -> None:
        """Test decoding arrays."""
        dec = decoder.TRONDecoder()
        assert dec.decode("[1, 2, 3]") == [1, 2, 3]
        assert dec.decode("[]") == []
        assert dec.decode('["a", "b"]') == ["a", "b"]

    def test_decode_object(self) -> None:
        """Test decoding objects."""
        dec = decoder.TRONDecoder()
        result = dec.decode('{"name": "Alice", "age": 30}')
        assert result == {"name": "Alice", "age": 30}

    def test_decode_class_instance(self) -> None:
        """Test decoding class instances."""
        dec = decoder.TRONDecoder()
        tron_str = 'class Person: name,age\nPerson("Alice", 30)'
        result = dec.decode(tron_str)
        assert result == {"name": "Alice", "age": 30}

    def test_object_hook(self) -> None:
        """Test object_hook parameter."""

        def hook(obj: dict) -> dict:
            obj["processed"] = True
            return obj

        dec = decoder.TRONDecoder(object_hook=hook)
        result = dec.decode('{"name": "Alice"}')
        assert result["processed"] is True

    def test_object_pairs_hook(self) -> None:
        """Test object_pairs_hook parameter."""
        from collections import OrderedDict

        def pairs_hook(pairs: list) -> OrderedDict:
            return OrderedDict(pairs)

        dec = decoder.TRONDecoder(object_pairs_hook=pairs_hook)
        result = dec.decode('{"b": 2, "a": 1}')
        assert isinstance(result, OrderedDict)

    def test_parse_float(self) -> None:
        """Test parse_float parameter."""
        from decimal import Decimal

        dec = decoder.TRONDecoder(parse_float=Decimal)
        result = dec.decode("3.14")
        assert isinstance(result, Decimal)
        assert result == Decimal("3.14")

    def test_parse_int(self) -> None:
        """Test parse_int parameter."""

        def custom_int(s: str) -> str:
            return f"INT:{s}"

        dec = decoder.TRONDecoder(parse_int=custom_int)
        result = dec.decode("42")
        assert result == "INT:42"

    def test_decode_with_comments(self) -> None:
        """Test that comments are properly ignored."""
        dec = decoder.TRONDecoder()
        tron_str = """
        # Comment at start
        class Person: name,age
        # Comment in middle
        [Person("Alice", 30), # inline comment
        Person("Bob", 25)]
        """
        result = dec.decode(tron_str)
        assert result == [{"name": "Alice", "age": 30}, {"name": "Bob", "age": 25}]

    def test_decode_trailing_commas(self) -> None:
        """Test that trailing commas are allowed."""
        dec = decoder.TRONDecoder()
        assert dec.decode("[1, 2, 3,]") == [1, 2, 3]
        assert dec.decode('{"a": 1, "b": 2,}') == {"a": 1, "b": 2}

    def test_decode_nested_class_instances(self) -> None:
        """Test decoding nested class instances."""
        dec = decoder.TRONDecoder()
        tron_str = """
        class Order: id,items
        class Item: product,qty
        Order("ord-1", [Item("Widget", 2), Item("Gadget", 1)])
        """
        result = dec.decode(tron_str)
        expected = {
            "id": "ord-1",
            "items": [
                {"product": "Widget", "qty": 2},
                {"product": "Gadget", "qty": 1},
            ],
        }
        assert result == expected

    def test_decode_error_invalid_syntax(self) -> None:
        """Test that invalid syntax raises TRONDecodeError."""
        dec = decoder.TRONDecoder()

        with pytest.raises(TRONDecodeError):
            dec.decode("{invalid}")

    def test_decode_error_position_info(self) -> None:
        """Test that errors include position information."""
        dec = decoder.TRONDecoder()

        try:
            dec.decode("{\n  invalid\n}")
        except TRONDecodeError as e:
            assert "line" in str(e)
            assert "column" in str(e)
        else:
            pytest.fail("Expected TRONDecodeError")


class TestLoadsFunction:
    """Test cases for loads() function."""

    def test_loads_basic(self) -> None:
        """Test basic loads() usage."""
        result = decoder.loads('{"name": "Alice"}')
        assert result == {"name": "Alice"}

    def test_loads_with_object_hook(self) -> None:
        """Test loads() with object_hook."""

        def hook(obj: dict) -> dict:
            if "name" in obj:
                obj["name"] = obj["name"].upper()
            return obj

        result = decoder.loads('{"name": "Alice"}', object_hook=hook)
        assert result["name"] == "ALICE"

    def test_loads_custom_decoder(self) -> None:
        """Test loads() with custom decoder class."""

        class CustomDecoder(decoder.TRONDecoder):
            def decode(self, s: str) -> str:
                return "CUSTOM:" + str(super().decode(s))

        result = decoder.loads('"test"', cls=CustomDecoder)
        assert result.startswith("CUSTOM:")

    def test_loads_tron_format(self) -> None:
        """Test loads() with TRON format."""
        tron_str = 'class A: x,y\n[A(1,2), A(3,4)]'
        result = decoder.loads(tron_str)
        assert result == [{"x": 1, "y": 2}, {"x": 3, "y": 4}]


class TestLoadFunction:
    """Test cases for load() function."""

    def test_load_from_file(self) -> None:
        """Test load() reads from file."""
        tron_str = 'class Person: name,age\n[Person("Alice", 30)]'

        with tempfile.NamedTemporaryFile(mode="w+", delete=False) as f:
            f.write(tron_str)
            filename = f.name

        with open(filename, "r") as f:
            result = decoder.load(f)

        assert result == [{"name": "Alice", "age": 30}]

        import os

        os.unlink(filename)

    def test_load_with_parameters(self) -> None:
        """Test load() with parameters."""

        def hook(obj: dict) -> dict:
            obj["loaded"] = True
            return obj

        tron_str = '{"test": "value"}'

        with tempfile.NamedTemporaryFile(mode="w+", delete=False) as f:
            f.write(tron_str)
            filename = f.name

        with open(filename, "r") as f:
            result = decoder.load(f, object_hook=hook)

        assert result["loaded"] is True

        import os

        os.unlink(filename)


class TestDecoderEdgeCases:
    """Test edge cases in decoder."""

    def test_decode_empty_structures(self) -> None:
        """Test decoding empty arrays and objects."""
        dec = decoder.TRONDecoder()
        assert dec.decode("[]") == []
        assert dec.decode("{}") == {}
        assert dec.decode('[[], {}]') == [[], {}]

    def test_decode_deeply_nested(self) -> None:
        """Test decoding deeply nested structures."""
        dec = decoder.TRONDecoder()
        nested = '{"a": {"b": {"c": {"d": "value"}}}}'
        result = dec.decode(nested)
        assert result["a"]["b"]["c"]["d"] == "value"

    def test_decode_unicode_strings(self) -> None:
        """Test decoding unicode strings."""
        dec = decoder.TRONDecoder()
        result = dec.decode('"こんにちは"')
        assert result == "こんにちは"

    def test_decode_escape_sequences(self) -> None:
        """Test decoding escape sequences."""
        dec = decoder.TRONDecoder()
        assert dec.decode('"line1\\nline2"') == "line1\nline2"
        assert dec.decode('"tab\\there"') == "tab\there"
        assert dec.decode('"quote:\\"test\\""') == 'quote:"test"'

    def test_decode_numbers(self) -> None:
        """Test decoding various number formats."""
        dec = decoder.TRONDecoder()
        assert dec.decode("0") == 0
        assert dec.decode("-123") == -123
        assert dec.decode("3.14") == 3.14
        assert dec.decode("1.5e10") == 1.5e10
        assert dec.decode("-2.5e-5") == -2.5e-5

    def test_decode_named_arguments(self) -> None:
        """Test decoding class instances with named arguments."""
        dec = decoder.TRONDecoder()
        tron_str = 'class Person: name,age\nPerson(age: 30, name: "Alice")'
        result = dec.decode(tron_str)
        assert result == {"name": "Alice", "age": 30}

    def test_multiple_class_definitions(self) -> None:
        """Test decoding multiple class definitions."""
        dec = decoder.TRONDecoder()
        tron_str = """
        class A: x,y
        class B: name,value
        {"data": [A(1,2), B("test", 99)]}
        """
        result = dec.decode(tron_str)
        expected = {
            "data": [
                {"x": 1, "y": 2},
                {"name": "test", "value": 99},
            ]
        }
        assert result == expected

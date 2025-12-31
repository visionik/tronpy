"""Tests for the TRON parser."""

import pytest

from tronpy.exceptions import TRONDecodeError
from tronpy.lexer import Lexer
from tronpy.parser import Parser


class TestParser:
    """Test cases for the Parser class."""

    def test_parse_primitives(self) -> None:
        """Test parsing primitive values."""
        # String
        lexer = Lexer('"hello"')
        parser = Parser(lexer)
        assert parser.parse() == "hello"

        # Number (int)
        lexer = Lexer("123")
        parser = Parser(lexer)
        assert parser.parse() == 123

        # Number (float)
        lexer = Lexer("45.67")
        parser = Parser(lexer)
        assert parser.parse() == 45.67

        # Boolean true
        lexer = Lexer("true")
        parser = Parser(lexer)
        assert parser.parse() is True

        # Boolean false
        lexer = Lexer("false")
        parser = Parser(lexer)
        assert parser.parse() is False

        # Null
        lexer = Lexer("null")
        parser = Parser(lexer)
        assert parser.parse() is None

    def test_parse_array(self) -> None:
        """Test parsing arrays."""
        source = '[1, 2, 3]'
        lexer = Lexer(source)
        parser = Parser(lexer)
        result = parser.parse()
        assert result == [1, 2, 3]

    def test_parse_array_mixed(self) -> None:
        """Test parsing arrays with mixed types."""
        source = '["hello", 123, true, null]'
        lexer = Lexer(source)
        parser = Parser(lexer)
        result = parser.parse()
        assert result == ["hello", 123, True, None]

    def test_parse_array_empty(self) -> None:
        """Test parsing empty array."""
        source = '[]'
        lexer = Lexer(source)
        parser = Parser(lexer)
        result = parser.parse()
        assert result == []

    def test_parse_array_trailing_comma(self) -> None:
        """Test parsing array with trailing comma."""
        source = '[1, 2, 3,]'
        lexer = Lexer(source)
        parser = Parser(lexer)
        result = parser.parse()
        assert result == [1, 2, 3]

    def test_parse_object(self) -> None:
        """Test parsing objects."""
        source = '{"name": "Alice", "age": 30}'
        lexer = Lexer(source)
        parser = Parser(lexer)
        result = parser.parse()
        assert result == {"name": "Alice", "age": 30}

    def test_parse_object_empty(self) -> None:
        """Test parsing empty object."""
        source = '{}'
        lexer = Lexer(source)
        parser = Parser(lexer)
        result = parser.parse()
        assert result == {}

    def test_parse_object_trailing_comma(self) -> None:
        """Test parsing object with trailing comma."""
        source = '{"name": "Alice", "age": 30,}'
        lexer = Lexer(source)
        parser = Parser(lexer)
        result = parser.parse()
        assert result == {"name": "Alice", "age": 30}

    def test_parse_nested_structures(self) -> None:
        """Test parsing nested arrays and objects."""
        source = '{"users": [{"name": "Alice"}, {"name": "Bob"}]}'
        lexer = Lexer(source)
        parser = Parser(lexer)
        result = parser.parse()
        expected = {"users": [{"name": "Alice"}, {"name": "Bob"}]}
        assert result == expected

    def test_parse_class_definition(self) -> None:
        """Test parsing a class definition."""
        source = 'class Person: name,age\n{"name": "Alice", "age": 30}'
        lexer = Lexer(source)
        parser = Parser(lexer)
        result = parser.parse()
        assert result == {"name": "Alice", "age": 30}
        assert "Person" in parser.class_registry
        assert parser.class_registry["Person"].properties == ["name", "age"]

    def test_parse_class_instance(self) -> None:
        """Test parsing a class instantiation."""
        source = 'class Person: name,age\nPerson("Alice", 30)'
        lexer = Lexer(source)
        parser = Parser(lexer)
        result = parser.parse()
        assert result == {"name": "Alice", "age": 30}

    def test_parse_class_instance_in_array(self) -> None:
        """Test parsing class instances in an array."""
        source = 'class Person: name,age\n[Person("Alice", 30), Person("Bob", 25)]'
        lexer = Lexer(source)
        parser = Parser(lexer)
        result = parser.parse()
        expected = [
            {"name": "Alice", "age": 30},
            {"name": "Bob", "age": 25}
        ]
        assert result == expected

    def test_parse_multiple_classes(self) -> None:
        """Test parsing multiple class definitions."""
        source = '''
        class Person: name,age
        class Address: street,city
        {"person": Person("Alice", 30), "address": Address("Main St", "NYC")}
        '''
        lexer = Lexer(source)
        parser = Parser(lexer)
        result = parser.parse()
        expected = {
            "person": {"name": "Alice", "age": 30},
            "address": {"street": "Main St", "city": "NYC"}
        }
        assert result == expected

    def test_parse_named_arguments(self) -> None:
        """Test parsing class instantiation with named arguments."""
        source = 'class Person: name,age\nPerson(name: "Alice", age: 30)'
        lexer = Lexer(source)
        parser = Parser(lexer)
        result = parser.parse()
        assert result == {"name": "Alice", "age": 30}

    def test_parse_with_comments(self) -> None:
        """Test parsing with comments."""
        source = '''
        # Define a Person class
        class Person: name,age
        # Create a person instance
        Person("Alice", 30)
        '''
        lexer = Lexer(source)
        parser = Parser(lexer)
        result = parser.parse()
        assert result == {"name": "Alice", "age": 30}

    def test_error_undefined_class(self) -> None:
        """Test error when using undefined class."""
        source = 'Person("Alice", 30)'
        lexer = Lexer(source)
        parser = Parser(lexer)
        with pytest.raises(TRONDecodeError, match="Undefined class: Person"):
            parser.parse()

    def test_error_wrong_argument_count(self) -> None:
        """Test error when wrong number of arguments."""
        source = 'class Person: name,age\nPerson("Alice")'
        lexer = Lexer(source)
        parser = Parser(lexer)
        with pytest.raises(TRONDecodeError, match="expects 2 arguments, got 1"):
            parser.parse()

    def test_error_duplicate_class(self) -> None:
        """Test error when class is defined twice."""
        source = 'class Person: name\nclass Person: age\n"test"'
        lexer = Lexer(source)
        parser = Parser(lexer)
        with pytest.raises(TRONDecodeError, match="Duplicate class definition"):
            parser.parse()

    def test_error_missing_value(self) -> None:
        """Test error when no value after class definitions."""
        source = 'class Person: name,age'
        lexer = Lexer(source)
        parser = Parser(lexer)
        with pytest.raises(TRONDecodeError, match="Expected value after class definitions"):
            parser.parse()

    def test_error_unexpected_token(self) -> None:
        """Test error on unexpected token."""
        source = '{"name": "Alice"} extra'
        lexer = Lexer(source)
        parser = Parser(lexer)
        with pytest.raises(TRONDecodeError, match="Unexpected token after value"):
            parser.parse()

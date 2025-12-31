"""Tests for the TRON lexer."""

import pytest

from tronpy.lexer import Lexer, Token, TokenType


class TestLexer:
    """Test cases for the Lexer class."""

    def test_empty_string(self) -> None:
        """Test lexing an empty string."""
        lexer = Lexer("")
        token = lexer.next_token()
        assert token.type == TokenType.EOF

    def test_single_tokens(self) -> None:
        """Test lexing single character tokens."""
        source = "(){}[],:":
        lexer = Lexer(source)

        expected_types = [
            TokenType.LPAREN,
            TokenType.RPAREN,
            TokenType.LBRACE,
            TokenType.RBRACE,
            TokenType.LBRACKET,
            TokenType.RBRACKET,
            TokenType.COMMA,
            TokenType.COLON,
            TokenType.EOF,
        ]

        for expected_type in expected_types:
            token = lexer.next_token()
            assert token.type == expected_type

    def test_keywords(self) -> None:
        """Test lexing keywords."""
        source = "class true false null"
        lexer = Lexer(source)

        assert lexer.next_token().type == TokenType.CLASS
        assert lexer.next_token().type == TokenType.TRUE
        assert lexer.next_token().type == TokenType.FALSE
        assert lexer.next_token().type == TokenType.NULL
        assert lexer.next_token().type == TokenType.EOF

    def test_identifiers(self) -> None:
        """Test lexing identifiers."""
        source = "foo bar_baz myClass123"
        lexer = Lexer(source)

        token = lexer.next_token()
        assert token.type == TokenType.IDENTIFIER
        assert token.value == "foo"

        token = lexer.next_token()
        assert token.type == TokenType.IDENTIFIER
        assert token.value == "bar_baz"

        token = lexer.next_token()
        assert token.type == TokenType.IDENTIFIER
        assert token.value == "myClass123"

    def test_strings(self) -> None:
        """Test lexing string literals."""
        source = '"hello" "world"'
        lexer = Lexer(source)

        token = lexer.next_token()
        assert token.type == TokenType.STRING
        assert token.value == "hello"

        token = lexer.next_token()
        assert token.type == TokenType.STRING
        assert token.value == "world"

    def test_string_escapes(self) -> None:
        """Test string escape sequences."""
        source = r'"hello\nworld" "quote:\"test\""'
        lexer = Lexer(source)

        token = lexer.next_token()
        assert token.type == TokenType.STRING
        assert token.value == "hello\nworld"

        token = lexer.next_token()
        assert token.type == TokenType.STRING
        assert token.value == 'quote:"test"'

    def test_numbers(self) -> None:
        """Test lexing numbers."""
        source = "123 45.67 -89 1.2e-10"
        lexer = Lexer(source)

        token = lexer.next_token()
        assert token.type == TokenType.NUMBER
        assert token.value == 123

        token = lexer.next_token()
        assert token.type == TokenType.NUMBER
        assert token.value == 45.67

        token = lexer.next_token()
        assert token.type == TokenType.NUMBER
        assert token.value == -89

        token = lexer.next_token()
        assert token.type == TokenType.NUMBER
        assert token.value == 1.2e-10

    def test_comments(self) -> None:
        """Test that comments are skipped."""
        source = "foo # this is a comment\nbar"
        lexer = Lexer(source)

        token = lexer.next_token()
        assert token.type == TokenType.IDENTIFIER
        assert token.value == "foo"

        token = lexer.next_token()
        assert token.type == TokenType.IDENTIFIER
        assert token.value == "bar"

    def test_whitespace(self) -> None:
        """Test that whitespace is skipped."""
        source = "  foo   \n\t  bar  "
        lexer = Lexer(source)

        token = lexer.next_token()
        assert token.type == TokenType.IDENTIFIER
        assert token.value == "foo"

        token = lexer.next_token()
        assert token.type == TokenType.IDENTIFIER
        assert token.value == "bar"

    def test_class_definition(self) -> None:
        """Test lexing a class definition."""
        source = "class Person: name,age"
        lexer = Lexer(source)

        assert lexer.next_token().type == TokenType.CLASS
        token = lexer.next_token()
        assert token.type == TokenType.IDENTIFIER
        assert token.value == "Person"
        assert lexer.next_token().type == TokenType.COLON
        token = lexer.next_token()
        assert token.type == TokenType.IDENTIFIER
        assert token.value == "name"
        assert lexer.next_token().type == TokenType.COMMA
        token = lexer.next_token()
        assert token.type == TokenType.IDENTIFIER
        assert token.value == "age"

    def test_tokenize_method(self) -> None:
        """Test the tokenize() method."""
        source = "true false null"
        lexer = Lexer(source)
        tokens = lexer.tokenize()

        assert len(tokens) == 4  # 3 keywords + EOF
        assert tokens[0].type == TokenType.TRUE
        assert tokens[1].type == TokenType.FALSE
        assert tokens[2].type == TokenType.NULL
        assert tokens[3].type == TokenType.EOF

    def test_position_tracking(self) -> None:
        """Test that line and column are tracked correctly."""
        source = "foo\nbar"
        lexer = Lexer(source)

        token = lexer.next_token()
        assert token.line == 1
        assert token.col == 1

        token = lexer.next_token()
        assert token.line == 2
        assert token.col == 1

    def test_invalid_character(self) -> None:
        """Test that invalid characters raise an error."""
        source = "foo @ bar"
        lexer = Lexer(source)

        lexer.next_token()  # foo
        with pytest.raises(ValueError, match="Unexpected character"):
            lexer.next_token()  # @

    def test_unterminated_string(self) -> None:
        """Test that unterminated strings raise an error."""
        source = '"unterminated'
        lexer = Lexer(source)

        with pytest.raises(ValueError, match="Unterminated string"):
            lexer.next_token()

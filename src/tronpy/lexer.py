"""TRON lexer (tokenizer) implementation."""

from dataclasses import dataclass
from enum import Enum, auto
from typing import Any, Optional


class TokenType(Enum):
    """Token types for TRON syntax."""

    # TRON-specific
    CLASS = auto()  # 'class' keyword

    # Identifiers and literals
    IDENTIFIER = auto()  # Variable/class names, property names
    STRING = auto()  # String literals
    NUMBER = auto()  # Numeric literals
    TRUE = auto()  # true
    FALSE = auto()  # false
    NULL = auto()  # null

    # Structural
    LPAREN = auto()  # (
    RPAREN = auto()  # )
    LBRACE = auto()  # {
    RBRACE = auto()  # }
    LBRACKET = auto()  # [
    RBRACKET = auto()  # ]
    COMMA = auto()  # ,
    COLON = auto()  # :

    # Special
    EOF = auto()  # End of file


@dataclass
class Token:
    """Represents a single token in the TRON syntax.
    
    Attributes:
        type: The type of token
        value: The value associated with the token
        pos: Character position in source
        line: Line number (1-indexed)
        col: Column number (1-indexed)
    """

    type: TokenType
    value: Any
    pos: int
    line: int
    col: int

    def __repr__(self) -> str:
        """Return string representation of token."""
        return f"Token({self.type.name}, {self.value!r}, {self.line}:{self.col})"


class Lexer:
    """TRON lexer for tokenizing TRON format strings.
    
    The lexer converts a TRON format string into a stream of tokens,
    handling JSON syntax, TRON-specific syntax (class definitions),
    comments, and whitespace.
    """

    def __init__(self, source: str) -> None:
        """Initialize the lexer with source text.
        
        Args:
            source: The TRON format string to tokenize
        """
        self.source = source
        self.pos = 0
        self.line = 1
        self.col = 1
        self._current_char: Optional[str] = source[0] if source else None

    def _advance(self) -> None:
        """Move to the next character in the source."""
        if self._current_char == "\n":
            self.line += 1
            self.col = 1
        else:
            self.col += 1

        self.pos += 1
        if self.pos < len(self.source):
            self._current_char = self.source[self.pos]
        else:
            self._current_char = None

    def _peek(self, offset: int = 1) -> Optional[str]:
        """Look ahead at character without consuming it.
        
        Args:
            offset: How many characters to look ahead
            
        Returns:
            The character at the offset, or None if past end
        """
        peek_pos = self.pos + offset
        if peek_pos < len(self.source):
            return self.source[peek_pos]
        return None

    def _skip_whitespace(self) -> None:
        """Skip whitespace characters."""
        while self._current_char is not None and self._current_char in " \t\n\r":
            self._advance()

    def _skip_comment(self) -> None:
        """Skip a comment (from # to end of line)."""
        if self._current_char == "#":
            while self._current_char is not None and self._current_char != "\n":
                self._advance()
            if self._current_char == "\n":
                self._advance()

    def _read_string(self) -> str:
        """Read a string literal.
        
        Handles escape sequences including:
        - \\", \\\\, \\/, \\b, \\f, \\n, \\r, \\t
        - \\uXXXX for unicode
        
        Returns:
            The parsed string value
            
        Raises:
            ValueError: If string is malformed
        """
        quote_char = self._current_char
        self._advance()  # Skip opening quote

        result = []
        while self._current_char is not None and self._current_char != quote_char:
            if self._current_char == "\\":
                self._advance()
                if self._current_char is None:
                    raise ValueError(f"Unterminated string at line {self.line}")

                # Handle escape sequences
                escape_map = {
                    '"': '"',
                    "'": "'",
                    "\\": "\\",
                    "/": "/",
                    "b": "\b",
                    "f": "\f",
                    "n": "\n",
                    "r": "\r",
                    "t": "\t",
                }

                if self._current_char in escape_map:
                    result.append(escape_map[self._current_char])
                    self._advance()
                elif self._current_char == "u":
                    # Unicode escape: \uXXXX
                    self._advance()
                    hex_digits = ""
                    for _ in range(4):
                        if self._current_char is None or self._current_char not in "0123456789abcdefABCDEF":
                            raise ValueError(f"Invalid unicode escape at line {self.line}")
                        hex_digits += self._current_char
                        self._advance()
                    result.append(chr(int(hex_digits, 16)))
                else:
                    raise ValueError(f"Invalid escape sequence \\{self._current_char} at line {self.line}")
            else:
                result.append(self._current_char)
                self._advance()

        if self._current_char != quote_char:
            raise ValueError(f"Unterminated string at line {self.line}")

        self._advance()  # Skip closing quote
        return "".join(result)

    def _read_number(self) -> float | int:
        """Read a number literal.
        
        Supports:
        - Integers: 123
        - Floats: 45.67
        - Scientific notation: 1.2e-10
        - Negative numbers: -123
        
        Returns:
            The parsed number (int or float)
        """
        start_pos = self.pos
        num_str = ""

        # Handle negative sign
        if self._current_char == "-":
            num_str += self._current_char
            self._advance()

        # Read integer part
        if self._current_char == "0":
            num_str += self._current_char
            self._advance()
        elif self._current_char and self._current_char.isdigit():
            while self._current_char and self._current_char.isdigit():
                num_str += self._current_char
                self._advance()

        # Read decimal part
        if self._current_char == ".":
            num_str += self._current_char
            self._advance()
            if not self._current_char or not self._current_char.isdigit():
                raise ValueError(f"Invalid number format at line {self.line}")
            while self._current_char and self._current_char.isdigit():
                num_str += self._current_char
                self._advance()

        # Read exponent part
        if self._current_char and self._current_char in "eE":
            num_str += self._current_char
            self._advance()
            if self._current_char and self._current_char in "+-":
                num_str += self._current_char
                self._advance()
            if not self._current_char or not self._current_char.isdigit():
                raise ValueError(f"Invalid number format at line {self.line}")
            while self._current_char and self._current_char.isdigit():
                num_str += self._current_char
                self._advance()

        # Convert to appropriate type
        if "." in num_str or "e" in num_str or "E" in num_str:
            return float(num_str)
        return int(num_str)

    def _read_identifier(self) -> str:
        """Read an identifier or keyword.
        
        Identifiers can contain letters, digits, and underscores,
        but must start with a letter or underscore.
        
        Returns:
            The identifier string
        """
        result = []
        while self._current_char and (self._current_char.isalnum() or self._current_char == "_"):
            result.append(self._current_char)
            self._advance()
        return "".join(result)

    def next_token(self) -> Token:
        """Get the next token from the source.
        
        Returns:
            The next token
            
        Raises:
            ValueError: If an invalid character or sequence is encountered
        """
        while self._current_char is not None:
            # Skip whitespace
            if self._current_char in " \t\n\r":
                self._skip_whitespace()
                continue

            # Skip comments
            if self._current_char == "#":
                self._skip_comment()
                continue

            # Save position for token
            token_pos = self.pos
            token_line = self.line
            token_col = self.col

            # String literals
            if self._current_char in '"\'':
                value = self._read_string()
                return Token(TokenType.STRING, value, token_pos, token_line, token_col)

            # Numbers
            if self._current_char.isdigit() or (
                self._current_char == "-" and self._peek() and self._peek().isdigit()  # type: ignore
            ):
                value = self._read_number()
                return Token(TokenType.NUMBER, value, token_pos, token_line, token_col)

            # Identifiers and keywords
            if self._current_char.isalpha() or self._current_char == "_":
                identifier = self._read_identifier()

                # Check for keywords
                keyword_map = {
                    "class": TokenType.CLASS,
                    "true": TokenType.TRUE,
                    "false": TokenType.FALSE,
                    "null": TokenType.NULL,
                }

                if identifier in keyword_map:
                    token_type = keyword_map[identifier]
                    value = identifier if token_type == TokenType.CLASS else None
                    return Token(token_type, value, token_pos, token_line, token_col)

                return Token(TokenType.IDENTIFIER, identifier, token_pos, token_line, token_col)

            # Single-character tokens
            single_char_map = {
                "(": TokenType.LPAREN,
                ")": TokenType.RPAREN,
                "{": TokenType.LBRACE,
                "}": TokenType.RBRACE,
                "[": TokenType.LBRACKET,
                "]": TokenType.RBRACKET,
                ",": TokenType.COMMA,
                ":": TokenType.COLON,
            }

            if self._current_char in single_char_map:
                token_type = single_char_map[self._current_char]
                self._advance()
                return Token(token_type, None, token_pos, token_line, token_col)

            # Invalid character
            raise ValueError(f"Unexpected character '{self._current_char}' at line {self.line}, column {self.col}")

        # End of file
        return Token(TokenType.EOF, None, self.pos, self.line, self.col)

    def tokenize(self) -> list[Token]:
        """Tokenize the entire source into a list of tokens.
        
        Returns:
            List of all tokens including EOF
        """
        tokens = []
        while True:
            token = self.next_token()
            tokens.append(token)
            if token.type == TokenType.EOF:
                break
        return tokens

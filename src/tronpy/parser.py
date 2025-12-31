"""TRON parser implementation."""

from dataclasses import dataclass
from typing import Any

from .exceptions import TRONDecodeError
from .lexer import Lexer, Token, TokenType


@dataclass
class ClassDef:
    """Represents a class definition in TRON.
    
    Example: class Order: index,items,total
    
    Attributes:
        name: The class name
        properties: List of property names in order
    """

    name: str
    properties: list[str]


@dataclass
class ClassInstance:
    """Represents an instantiation of a class.
    
    Example: Order("ord-123",[Product(1,"Widget",19.99)],109.96)
    
    Attributes:
        class_name: Name of the class being instantiated
        args: Positional arguments
        named_args: Named arguments (optional)
    """

    class_name: str
    args: list[Any]
    named_args: dict[str, Any] | None = None


class Parser:
    """TRON parser for converting tokens into Python objects.
    
    The parser uses a recursive descent approach to parse TRON syntax,
    including class definitions and class instantiations.
    """

    def __init__(self, lexer: Lexer) -> None:
        """Initialize the parser with a lexer.
        
        Args:
            lexer: The lexer to get tokens from
        """
        self.lexer = lexer
        self.current_token = self.lexer.next_token()
        self.class_registry: dict[str, ClassDef] = {}

    def _error(self, message: str) -> TRONDecodeError:
        """Create a TRONDecodeError with current position.
        
        Args:
            message: Error message
            
        Returns:
            TRONDecodeError with position information
        """
        return TRONDecodeError(
            message,
            self.lexer.source,
            self.current_token.pos,
        )

    def _advance(self) -> None:
        """Move to the next token."""
        self.current_token = self.lexer.next_token()

    def _expect(self, token_type: TokenType) -> Token:
        """Expect a specific token type and advance.
        
        Args:
            token_type: The expected token type
            
        Returns:
            The current token
            
        Raises:
            TRONDecodeError: If token type doesn't match
        """
        if self.current_token.type != token_type:
            raise self._error(
                f"Expected {token_type.name}, got {self.current_token.type.name}"
            )
        token = self.current_token
        self._advance()
        return token

    def _parse_class_definition(self) -> ClassDef:
        """Parse a class definition.
        
        Syntax: class ClassName: prop1,prop2,prop3
        
        Returns:
            ClassDef object
            
        Raises:
            TRONDecodeError: If syntax is invalid
        """
        self._expect(TokenType.CLASS)

        # Get class name
        name_token = self._expect(TokenType.IDENTIFIER)
        class_name = name_token.value

        # Expect colon
        self._expect(TokenType.COLON)

        # Parse property list
        properties = []
        if self.current_token.type == TokenType.IDENTIFIER:
            properties.append(self.current_token.value)
            self._advance()

            while self.current_token.type == TokenType.COMMA:
                self._advance()
                if self.current_token.type == TokenType.IDENTIFIER:
                    properties.append(self.current_token.value)
                    self._advance()
                else:
                    raise self._error("Expected property name after comma")

        if not properties:
            raise self._error("Class definition must have at least one property")

        return ClassDef(name=class_name, properties=properties)

    def _parse_class_instance(self, class_name: str) -> dict[str, Any]:
        """Parse a class instantiation and convert to dict.
        
        Syntax: ClassName(arg1,arg2,arg3)
        Or with named args: ClassName(name: "value", age: 30)
        
        Args:
            class_name: Name of the class
            
        Returns:
            Dictionary with properties mapped to values
            
        Raises:
            TRONDecodeError: If class not defined or syntax invalid
        """
        if class_name not in self.class_registry:
            raise self._error(f"Undefined class: {class_name}")

        class_def = self.class_registry[class_name]

        self._expect(TokenType.LPAREN)

        args: list[Any] = []
        named_args: dict[str, Any] = {}
        is_named = False

        if self.current_token.type != TokenType.RPAREN:
            # Check if first argument is named
            if self.current_token.type == TokenType.IDENTIFIER:
                # Peek ahead to see if there's a colon (named argument)
                saved_pos = self.lexer.pos
                saved_line = self.lexer.line
                saved_col = self.lexer.col
                saved_char = self.lexer._current_char

                identifier = self.current_token.value
                self._advance()

                if self.current_token.type == TokenType.COLON:
                    # Named argument
                    is_named = True
                    self._advance()
                    value = self._parse_value()
                    named_args[identifier] = value
                else:
                    # Restore state - it's a regular value
                    self.lexer.pos = saved_pos
                    self.lexer.line = saved_line
                    self.lexer.col = saved_col
                    self.lexer._current_char = saved_char
                    self.current_token = self.lexer.next_token()
                    args.append(self._parse_value())
            else:
                args.append(self._parse_value())

            # Parse remaining arguments
            while self.current_token.type == TokenType.COMMA:
                self._advance()

                if is_named:
                    # Named argument
                    name_token = self._expect(TokenType.IDENTIFIER)
                    self._expect(TokenType.COLON)
                    value = self._parse_value()
                    named_args[name_token.value] = value
                else:
                    args.append(self._parse_value())

        self._expect(TokenType.RPAREN)

        # Build result dictionary
        result: dict[str, Any] = {}

        if is_named:
            # Use named arguments
            for prop in class_def.properties:
                if prop in named_args:
                    result[prop] = named_args[prop]
                else:
                    raise self._error(f"Missing named argument: {prop}")
        else:
            # Use positional arguments
            if len(args) != len(class_def.properties):
                raise self._error(
                    f"Class {class_name} expects {len(class_def.properties)} arguments, "
                    f"got {len(args)}"
                )

            for prop, value in zip(class_def.properties, args):
                result[prop] = value

        return result

    def _parse_object(self) -> dict[str, Any]:
        """Parse a JSON object.
        
        Syntax: {key1: value1, key2: value2}
        
        Returns:
            Dictionary
        """
        self._expect(TokenType.LBRACE)

        result: dict[str, Any] = {}

        if self.current_token.type != TokenType.RBRACE:
            # Parse first key-value pair
            key_token = self._expect(TokenType.STRING)
            key = key_token.value
            self._expect(TokenType.COLON)
            value = self._parse_value()
            result[key] = value

            # Parse remaining pairs
            while self.current_token.type == TokenType.COMMA:
                self._advance()

                # Allow trailing comma
                if self.current_token.type == TokenType.RBRACE:
                    break

                key_token = self._expect(TokenType.STRING)
                key = key_token.value
                self._expect(TokenType.COLON)
                value = self._parse_value()
                result[key] = value

        self._expect(TokenType.RBRACE)
        return result

    def _parse_array(self) -> list[Any]:
        """Parse a JSON array.
        
        Syntax: [item1, item2, item3]
        
        Returns:
            List
        """
        self._expect(TokenType.LBRACKET)

        result: list[Any] = []

        if self.current_token.type != TokenType.RBRACKET:
            result.append(self._parse_value())

            while self.current_token.type == TokenType.COMMA:
                self._advance()

                # Allow trailing comma
                if self.current_token.type == TokenType.RBRACKET:
                    break

                result.append(self._parse_value())

        self._expect(TokenType.RBRACKET)
        return result

    def _parse_value(self) -> Any:
        """Parse any value (primitive, object, array, or class instance).
        
        Returns:
            The parsed value
            
        Raises:
            TRONDecodeError: If syntax is invalid
        """
        token = self.current_token

        # String
        if token.type == TokenType.STRING:
            self._advance()
            return token.value

        # Number
        if token.type == TokenType.NUMBER:
            self._advance()
            return token.value

        # Boolean true
        if token.type == TokenType.TRUE:
            self._advance()
            return True

        # Boolean false
        if token.type == TokenType.FALSE:
            self._advance()
            return False

        # Null
        if token.type == TokenType.NULL:
            self._advance()
            return None

        # Object
        if token.type == TokenType.LBRACE:
            return self._parse_object()

        # Array
        if token.type == TokenType.LBRACKET:
            return self._parse_array()

        # Class instance
        if token.type == TokenType.IDENTIFIER:
            class_name = token.value
            self._advance()

            if self.current_token.type == TokenType.LPAREN:
                return self._parse_class_instance(class_name)
            else:
                raise self._error(f"Unexpected identifier: {class_name}")

        raise self._error(f"Unexpected token: {token.type.name}")

    def parse(self) -> Any:
        """Parse the TRON document.
        
        First parses all class definitions, then parses the main value.
        
        Returns:
            The parsed value (can be any JSON-serializable type)
            
        Raises:
            TRONDecodeError: If syntax is invalid
        """
        # Parse class definitions
        while self.current_token.type == TokenType.CLASS:
            class_def = self._parse_class_definition()

            # Check for duplicate class names
            if class_def.name in self.class_registry:
                raise self._error(f"Duplicate class definition: {class_def.name}")

            self.class_registry[class_def.name] = class_def

        # Parse main value
        if self.current_token.type == TokenType.EOF:
            raise self._error("Expected value after class definitions")

        value = self._parse_value()

        # Ensure we're at EOF
        if self.current_token.type != TokenType.EOF:
            raise self._error(f"Unexpected token after value: {self.current_token.type.name}")

        return value

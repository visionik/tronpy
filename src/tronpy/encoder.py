"""TRON encoder implementation."""

import math
from typing import IO, Any, Callable, Optional, Tuple, Type, Union

from .class_generator import ClassRegistry, ObjectSignature
from .exceptions import TRONEncodeError


class TRONEncoder:
    """Extensible TRON encoder for Python data structures.
    
    Compatible with json.JSONEncoder interface while adding TRON-specific
    class generation for token efficiency.
    """

    def __init__(
        self,
        *,
        skipkeys: bool = False,
        ensure_ascii: bool = True,
        check_circular: bool = True,
        allow_nan: bool = True,
        sort_keys: bool = False,
        indent: Optional[Union[int, str]] = None,
        separators: Optional[Tuple[str, str]] = None,
        default: Optional[Callable[[Any], Any]] = None,
    ) -> None:
        """Initialize TRON encoder.
        
        Args:
            skipkeys: Skip keys that are not basic types
            ensure_ascii: Escape non-ASCII characters
            check_circular: Check for circular references
            allow_nan: Allow NaN and Infinity values
            sort_keys: Sort dictionary keys
            indent: Pretty-print indentation (int or string)
            separators: (item_separator, key_separator) tuple
            default: Function to handle non-serializable objects
        """
        self.skipkeys = skipkeys
        self.ensure_ascii = ensure_ascii
        self.check_circular = check_circular
        self.allow_nan = allow_nan
        self.sort_keys = sort_keys
        self.indent = indent
        self.separators = separators
        self.default = default

        # Set default separators
        if separators is None:
            if indent is None:
                self.item_separator = ","
                self.key_separator = ":"
            else:
                self.item_separator = ","
                self.key_separator = ": "
        else:
            self.item_separator, self.key_separator = separators

    def encode(self, obj: Any) -> str:
        """Encode obj to TRON format string.
        
        Uses two-pass encoding:
        1. Analyze object structure
        2. Generate TRON output with classes where beneficial
        
        Args:
            obj: Object to encode
            
        Returns:
            TRON formatted string
            
        Raises:
            TRONEncodeError: If encoding fails
        """
        # Pass 1: Analyze
        registry = ClassRegistry()
        self._analyze(obj, registry, set() if self.check_circular else None)
        registry.assign_class_names()

        # Pass 2: Serialize
        parts = []

        # Generate class definitions
        class_defs = registry.get_class_definitions()
        if class_defs:
            for class_name, properties in class_defs:
                props_str = ",".join(properties)
                parts.append(f"class {class_name}: {props_str}")

            # Add blank line after class definitions
            if self.indent is not None:
                parts.append("")

        # Serialize main value
        value_str = self._serialize(obj, registry, 0, set() if self.check_circular else None)
        parts.append(value_str)

        return "\n".join(parts)

    def _analyze(
        self, obj: Any, registry: ClassRegistry, seen: Optional[set[int]]
    ) -> None:
        """First pass: analyze object structure.
        
        Args:
            obj: Object to analyze
            registry: Class registry to record in
            seen: Set of object IDs for circular reference checking
            
        Raises:
            TRONEncodeError: If circular reference detected
        """
        # Check for circular references
        if seen is not None:
            obj_id = id(obj)
            if obj_id in seen:
                raise TRONEncodeError("Circular reference detected")

        if isinstance(obj, dict):
            # Record dictionary
            if obj:  # Only record non-empty dicts
                registry.record_object(obj)

            # Add to seen set
            if seen is not None:
                seen.add(id(obj))

            # Analyze values
            for value in obj.values():
                self._analyze(value, registry, seen)

            # Remove from seen set
            if seen is not None:
                seen.discard(id(obj))

        elif isinstance(obj, (list, tuple)):
            # Add to seen set
            if seen is not None:
                seen.add(id(obj))

            # Analyze items
            for item in obj:
                self._analyze(item, registry, seen)

            # Remove from seen set
            if seen is not None:
                seen.discard(id(obj))

    def _serialize(
        self,
        obj: Any,
        registry: ClassRegistry,
        depth: int,
        seen: Optional[set[int]],
    ) -> str:
        """Second pass: serialize to TRON format.
        
        Args:
            obj: Object to serialize
            registry: Class registry
            depth: Current indentation depth
            seen: Set of object IDs for circular reference checking
            
        Returns:
            TRON formatted string
            
        Raises:
            TRONEncodeError: If serialization fails
        """
        # None
        if obj is None:
            return "null"

        # Boolean
        if isinstance(obj, bool):
            return "true" if obj else "false"

        # Number
        if isinstance(obj, (int, float)):
            return self._encode_number(obj)

        # String
        if isinstance(obj, str):
            return self._encode_string(obj)

        # Dictionary
        if isinstance(obj, dict):
            return self._serialize_dict(obj, registry, depth, seen)

        # List/Tuple
        if isinstance(obj, (list, tuple)):
            return self._serialize_array(obj, registry, depth, seen)

        # Try default handler
        if self.default is not None:
            try:
                return self._serialize(self.default(obj), registry, depth, seen)
            except TypeError:
                pass

        # Can't serialize
        raise TRONEncodeError(
            f"Object of type {type(obj).__name__} is not JSON serializable"
        )

    def _encode_number(self, num: Union[int, float]) -> str:
        """Encode a number.
        
        Args:
            num: Number to encode
            
        Returns:
            String representation
            
        Raises:
            TRONEncodeError: If allow_nan is False and value is NaN/Infinity
        """
        if isinstance(num, float):
            if math.isnan(num) or math.isinf(num):
                if not self.allow_nan:
                    raise TRONEncodeError(
                        f"Out of range float values are not JSON compliant: {num}"
                    )
                # JSON standard doesn't support NaN/Infinity
                # But we allow it when allow_nan is True
                if math.isnan(num):
                    return "NaN"
                elif math.isinf(num):
                    return "Infinity" if num > 0 else "-Infinity"

        return repr(num)

    def _encode_string(self, s: str) -> str:
        """Encode a string with proper escaping.
        
        Args:
            s: String to encode
            
        Returns:
            JSON-encoded string
        """
        # Escape special characters
        escape_map = {
            '"': '\\"',
            "\\": "\\\\",
            "\b": "\\b",
            "\f": "\\f",
            "\n": "\\n",
            "\r": "\\r",
            "\t": "\\t",
        }

        result = ['"']
        for char in s:
            if char in escape_map:
                result.append(escape_map[char])
            elif self.ensure_ascii and ord(char) > 127:
                # Escape non-ASCII as \uXXXX
                result.append(f"\\u{ord(char):04x}")
            elif ord(char) < 32:
                # Control characters
                result.append(f"\\u{ord(char):04x}")
            else:
                result.append(char)

        result.append('"')
        return "".join(result)

    def _serialize_dict(
        self,
        obj: dict[str, Any],
        registry: ClassRegistry,
        depth: int,
        seen: Optional[set[int]],
    ) -> str:
        """Serialize a dictionary.
        
        Uses class instantiation if beneficial, otherwise JSON object syntax.
        
        Args:
            obj: Dictionary to serialize
            registry: Class registry
            depth: Current depth
            seen: Seen objects set
            
        Returns:
            TRON formatted string
        """
        if not obj:
            return "{}"

        # Check for circular reference
        if seen is not None:
            if id(obj) in seen:
                raise TRONEncodeError("Circular reference detected")
            seen.add(id(obj))

        try:
            # Check if should use class
            sig = registry.analyze_object(obj)
            class_name = registry.get_class_name(sig)

            if class_name:
                # Use class instantiation
                result = self._serialize_class_instance(
                    obj, class_name, sig, registry, depth, seen
                )
            else:
                # Use JSON object syntax
                result = self._serialize_json_object(obj, registry, depth, seen)

            return result
        finally:
            if seen is not None:
                seen.discard(id(obj))

    def _serialize_class_instance(
        self,
        obj: dict[str, Any],
        class_name: str,
        sig: ObjectSignature,
        registry: ClassRegistry,
        depth: int,
        seen: Optional[set[int]],
    ) -> str:
        """Serialize dictionary as class instantiation.
        
        Args:
            obj: Dictionary to serialize
            class_name: Class name to use
            sig: Object signature
            registry: Class registry
            depth: Current depth
            seen: Seen objects set
            
        Returns:
            Class instantiation string
        """
        # Serialize values in property order
        values = []
        for prop in sig.properties:
            value = obj[prop]
            value_str = self._serialize(value, registry, depth + 1, seen)
            values.append(value_str)

        values_str = self.item_separator.join(values)
        return f"{class_name}({values_str})"

    def _serialize_json_object(
        self,
        obj: dict[str, Any],
        registry: ClassRegistry,
        depth: int,
        seen: Optional[set[int]],
    ) -> str:
        """Serialize dictionary as JSON object.
        
        Args:
            obj: Dictionary to serialize
            registry: Class registry
            depth: Current depth
            seen: Seen objects set
            
        Returns:
            JSON object string
        """
        # Get keys
        keys = obj.keys()
        if self.sort_keys:
            keys = sorted(keys)

        # Filter keys if skipkeys is True
        if self.skipkeys:
            valid_keys = []
            for key in keys:
                if isinstance(key, str):
                    valid_keys.append(key)
            keys = valid_keys
        else:
            # Verify all keys are strings
            for key in keys:
                if not isinstance(key, str):
                    raise TRONEncodeError(f"keys must be str, not {type(key).__name__}")

        # Build key-value pairs
        pairs = []
        for key in keys:
            key_str = self._encode_string(key)
            value_str = self._serialize(obj[key], registry, depth + 1, seen)
            pairs.append(f"{key_str}{self.key_separator}{value_str}")

        # Format with or without indentation
        if self.indent is not None:
            return self._format_indented("{", pairs, "}", depth)
        else:
            return "{" + self.item_separator.join(pairs) + "}"

    def _serialize_array(
        self,
        obj: Union[list[Any], tuple[Any, ...]],
        registry: ClassRegistry,
        depth: int,
        seen: Optional[set[int]],
    ) -> str:
        """Serialize a list or tuple as JSON array.
        
        Args:
            obj: List or tuple to serialize
            registry: Class registry
            depth: Current depth
            seen: Seen objects set
            
        Returns:
            JSON array string
        """
        if not obj:
            return "[]"

        # Check for circular reference
        if seen is not None:
            if id(obj) in seen:
                raise TRONEncodeError("Circular reference detected")
            seen.add(id(obj))

        try:
            # Serialize items
            items = []
            for item in obj:
                item_str = self._serialize(item, registry, depth + 1, seen)
                items.append(item_str)

            # Format with or without indentation
            if self.indent is not None:
                return self._format_indented("[", items, "]", depth)
            else:
                return "[" + self.item_separator.join(items) + "]"
        finally:
            if seen is not None:
                seen.discard(id(obj))

    def _format_indented(
        self, open_char: str, items: list[str], close_char: str, depth: int
    ) -> str:
        """Format structure with indentation.
        
        Args:
            open_char: Opening character ({ or [)
            items: List of serialized items
            close_char: Closing character (} or ])
            depth: Current depth
            
        Returns:
            Indented string
        """
        if not items:
            return open_char + close_char

        # Determine indent string
        if isinstance(self.indent, int):
            indent_str = " " * self.indent
        else:
            indent_str = self.indent

        # Build indented structure
        lines = [open_char]
        for i, item in enumerate(items):
            line = indent_str * (depth + 1) + item
            if i < len(items) - 1:
                line += self.item_separator
            lines.append(line)
        lines.append(indent_str * depth + close_char)

        return "\n".join(lines)


def dumps(
    obj: Any,
    *,
    skipkeys: bool = False,
    ensure_ascii: bool = True,
    check_circular: bool = True,
    allow_nan: bool = True,
    cls: Optional[Type[TRONEncoder]] = None,
    indent: Optional[Union[int, str]] = None,
    separators: Optional[Tuple[str, str]] = None,
    default: Optional[Callable[[Any], Any]] = None,
    sort_keys: bool = False,
    **kw: Any,
) -> str:
    """Serialize obj to a TRON formatted string.
    
    Compatible with json.dumps() API.
    
    Args:
        obj: Object to serialize
        skipkeys: Skip keys that are not basic types
        ensure_ascii: Escape non-ASCII characters
        check_circular: Check for circular references
        allow_nan: Allow NaN and Infinity values
        cls: Custom encoder class
        indent: Pretty-print indentation
        separators: (item_separator, key_separator) tuple
        default: Function to handle non-serializable objects
        sort_keys: Sort dictionary keys
        **kw: Additional keyword arguments (ignored)
        
    Returns:
        TRON formatted string
        
    Raises:
        TRONEncodeError: If encoding fails
    """
    if cls is None:
        cls = TRONEncoder

    encoder = cls(
        skipkeys=skipkeys,
        ensure_ascii=ensure_ascii,
        check_circular=check_circular,
        allow_nan=allow_nan,
        sort_keys=sort_keys,
        indent=indent,
        separators=separators,
        default=default,
    )

    return encoder.encode(obj)


def dump(
    obj: Any,
    fp: IO[str],
    *,
    skipkeys: bool = False,
    ensure_ascii: bool = True,
    check_circular: bool = True,
    allow_nan: bool = True,
    cls: Optional[Type[TRONEncoder]] = None,
    indent: Optional[Union[int, str]] = None,
    separators: Optional[Tuple[str, str]] = None,
    default: Optional[Callable[[Any], Any]] = None,
    sort_keys: bool = False,
    **kw: Any,
) -> None:
    """Serialize obj as a TRON formatted stream to fp.
    
    Compatible with json.dump() API.
    
    Args:
        obj: Object to serialize
        fp: File-like object to write to
        skipkeys: Skip keys that are not basic types
        ensure_ascii: Escape non-ASCII characters
        check_circular: Check for circular references
        allow_nan: Allow NaN and Infinity values
        cls: Custom encoder class
        indent: Pretty-print indentation
        separators: (item_separator, key_separator) tuple
        default: Function to handle non-serializable objects
        sort_keys: Sort dictionary keys
        **kw: Additional keyword arguments (ignored)
        
    Raises:
        TRONEncodeError: If encoding fails
    """
    content = dumps(
        obj,
        skipkeys=skipkeys,
        ensure_ascii=ensure_ascii,
        check_circular=check_circular,
        allow_nan=allow_nan,
        cls=cls,
        indent=indent,
        separators=separators,
        default=default,
        sort_keys=sort_keys,
        **kw,
    )
    fp.write(content)

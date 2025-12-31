"""TRON decoder implementation."""

from typing import Any, Callable, IO, Optional, Type

from .exceptions import TRONDecodeError
from .lexer import Lexer
from .parser import Parser


class TRONDecoder:
    """Simple TRON decoder.
    
    Compatible with json.JSONDecoder interface while handling TRON-specific
    syntax like class definitions and instantiations.
    """

    def __init__(
        self,
        *,
        object_hook: Optional[Callable[[dict[str, Any]], Any]] = None,
        parse_float: Optional[Callable[[str], Any]] = None,
        parse_int: Optional[Callable[[str], Any]] = None,
        parse_constant: Optional[Callable[[str], Any]] = None,
        object_pairs_hook: Optional[Callable[[list[tuple[str, Any]]], Any]] = None,
    ) -> None:
        """Initialize TRON decoder.
        
        Args:
            object_hook: Function to call for every decoded object
            parse_float: Function to parse floats
            parse_int: Function to parse integers
            parse_constant: Function to parse constants (NaN, Infinity, -Infinity)
            object_pairs_hook: Function to call with ordered list of pairs
        """
        self.object_hook = object_hook
        self.parse_float = parse_float or float
        self.parse_int = parse_int or int
        self.parse_constant = parse_constant
        self.object_pairs_hook = object_pairs_hook

    def decode(self, s: str) -> Any:
        """Decode TRON format string to Python object.
        
        Args:
            s: TRON formatted string
            
        Returns:
            Decoded Python object
            
        Raises:
            TRONDecodeError: If decoding fails
        """
        try:
            lexer = Lexer(s)
            parser = Parser(lexer)
            ast = parser.parse()
            return self._process(ast)
        except TRONDecodeError:
            raise
        except Exception as e:
            # Convert other exceptions to TRONDecodeError
            raise TRONDecodeError(str(e), s, 0) from e

    def _process(self, obj: Any) -> Any:
        """Process parsed object with hooks.
        
        Args:
            obj: Parsed object from parser
            
        Returns:
            Processed object
        """
        # Handle primitive types
        if obj is None or isinstance(obj, (bool, str)):
            return obj

        # Handle numbers with custom parsers
        if isinstance(obj, int):
            if self.parse_int != int:
                return self.parse_int(str(obj))
            return obj

        if isinstance(obj, float):
            if self.parse_float != float:
                return self.parse_float(str(obj))
            return obj

        # Handle dictionaries
        if isinstance(obj, dict):
            # Process nested values first
            processed = {}
            for key, value in obj.items():
                processed[key] = self._process(value)

            # Apply hooks
            if self.object_pairs_hook:
                return self.object_pairs_hook(list(processed.items()))
            elif self.object_hook:
                return self.object_hook(processed)
            return processed

        # Handle lists
        if isinstance(obj, list):
            return [self._process(item) for item in obj]

        # Handle tuples (convert to list)
        if isinstance(obj, tuple):
            return [self._process(item) for item in obj]

        return obj


def loads(
    s: str,
    *,
    cls: Optional[Type[TRONDecoder]] = None,
    object_hook: Optional[Callable[[dict[str, Any]], Any]] = None,
    parse_float: Optional[Callable[[str], Any]] = None,
    parse_int: Optional[Callable[[str], Any]] = None,
    parse_constant: Optional[Callable[[str], Any]] = None,
    object_pairs_hook: Optional[Callable[[list[tuple[str, Any]]], Any]] = None,
    **kw: Any,
) -> Any:
    """Deserialize s (a string containing a TRON document) to a Python object.
    
    Compatible with json.loads() API.
    
    Args:
        s: TRON formatted string
        cls: Custom decoder class
        object_hook: Function to call for every decoded object
        parse_float: Function to parse floats
        parse_int: Function to parse integers
        parse_constant: Function to parse constants
        object_pairs_hook: Function to call with ordered list of pairs
        **kw: Additional keyword arguments (ignored)
        
    Returns:
        Decoded Python object
        
    Raises:
        TRONDecodeError: If decoding fails
    """
    if cls is None:
        cls = TRONDecoder

    decoder = cls(
        object_hook=object_hook,
        parse_float=parse_float,
        parse_int=parse_int,
        parse_constant=parse_constant,
        object_pairs_hook=object_pairs_hook,
    )

    return decoder.decode(s)


def load(
    fp: IO[str],
    *,
    cls: Optional[Type[TRONDecoder]] = None,
    object_hook: Optional[Callable[[dict[str, Any]], Any]] = None,
    parse_float: Optional[Callable[[str], Any]] = None,
    parse_int: Optional[Callable[[str], Any]] = None,
    parse_constant: Optional[Callable[[str], Any]] = None,
    object_pairs_hook: Optional[Callable[[list[tuple[str, Any]]], Any]] = None,
    **kw: Any,
) -> Any:
    """Deserialize fp (a file-like object containing a TRON document) to a Python object.
    
    Compatible with json.load() API.
    
    Args:
        fp: File-like object to read from
        cls: Custom decoder class
        object_hook: Function to call for every decoded object
        parse_float: Function to parse floats
        parse_int: Function to parse integers
        parse_constant: Function to parse constants
        object_pairs_hook: Function to call with ordered list of pairs
        **kw: Additional keyword arguments (ignored)
        
    Returns:
        Decoded Python object
        
    Raises:
        TRONDecodeError: If decoding fails
    """
    return loads(
        fp.read(),
        cls=cls,
        object_hook=object_hook,
        parse_float=parse_float,
        parse_int=parse_int,
        parse_constant=parse_constant,
        object_pairs_hook=object_pairs_hook,
        **kw,
    )

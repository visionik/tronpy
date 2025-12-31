"""tronpy: TRON (Token Reduced Object Notation) for Python.

A drop-in replacement for Python's json module that supports the TRON format
for reduced token usage in LLM applications.

TRON extends JSON with class definitions to reduce repetition of property names,
resulting in 30-40% token reduction for structured data with repeated objects.

Example usage:
    >>> import tronpy as json  # Drop-in replacement
    >>>
    >>> data = [
    ...     {"name": "Alice", "age": 30},
    ...     {"name": "Bob", "age": 25}
    ... ]
    >>>
    >>> tron_str = json.dumps(data)
    >>> print(tron_str)
    class A: age,name
    [A(30,"Alice"),A(25,"Bob")]
    >>>
    >>> decoded = json.loads(tron_str)
    >>> assert decoded == data

For more information, see: https://github.com/visionik/tronpy
"""

__version__ = "0.1.0"

# Public API
from .decoder import TRONDecoder, load, loads
from .encoder import TRONEncoder, dump, dumps
from .exceptions import TRONDecodeError, TRONEncodeError

__all__ = [
    "dump",
    "dumps",
    "load",
    "loads",
    "TRONEncoder",
    "TRONDecoder",
    "TRONDecodeError",
    "TRONEncodeError",
    "__version__",
]

# tronpy

**TRON (Token Reduced Object Notation) for Python**

A drop-in replacement for Python's `json` module that supports the TRON format for reduced token usage in LLM applications.

[![Python Version](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

## What is TRON?

TRON is a superset of JSON that allows defining "classes" (schemas) for objects, reducing repetition of property names. This results in **30-40% token reduction** for structured data with repeated objects - crucial for LLM applications where token usage directly impacts cost and context limits.

### Example

**Standard JSON:**
```json
[
  {"name": "Alice", "age": 30, "email": "alice@example.com"},
  {"name": "Bob", "age": 25, "email": "bob@example.com"},
  {"name": "Charlie", "age": 35, "email": "charlie@example.com"}
]
```

**TRON format:**
```tron
class A: age,email,name
[A(30,"alice@example.com","Alice"),A(25,"bob@example.com","Bob"),A(35,"charlie@example.com","Charlie")]
```

The TRON format is **significantly shorter** and uses fewer tokens, making it ideal for:
- LLM API calls (reduce costs)
- Context windows (fit more data)
- Data serialization (faster transmission)

## Features

- 🔄 **Drop-in replacement** for Python's `json` module
- 📦 **Full API compatibility** - works with existing json code
- 🎯 **Automatic optimization** - intelligently decides when to use classes
- 🚀 **Performance focused** - efficient encoding and decoding
- 🔒 **Type safe** - full type hints with mypy strict mode
- ✅ **Well tested** - ≥90% test coverage with fuzzing
- 📖 **Standards compliant** - implements full TRON specification

## Installation

```bash
pip install tronpy
```

Or install from source:

```bash
git clone https://github.com/visionik/tronpy.git
cd tronpy
pip install -e .
```

## Quick Start

### Basic Usage

```python
import tronpy as json  # Drop-in replacement

# Your data
data = [
    {"name": "Alice", "age": 30},
    {"name": "Bob", "age": 25},
    {"name": "Charlie", "age": 35}
]

# Encode to TRON format
tron_string = json.dumps(data)
print(tron_string)
# Output:
# class A: age,name
# [A(30,"Alice"),A(25,"Bob"),A(35,"Charlie")]

# Decode from TRON format
decoded = json.loads(tron_string)
print(decoded)
# Output: [{'name': 'Alice', 'age': 30}, ...]
```

### File Operations

```python
import tronpy

# Write to file
with open('data.tron', 'w') as f:
    tronpy.dump(data, f)

# Read from file
with open('data.tron', 'r') as f:
    data = tronpy.load(f)
```

### Pretty Printing

```python
import tronpy

data = {"users": [{"name": "Alice", "age": 30}]}

# Pretty-printed output
print(tronpy.dumps(data, indent=2))
```

### Standard JSON Compatibility

TRON is a superset of JSON, so it handles regular JSON perfectly:

```python
import tronpy

# Regular JSON works fine
json_string = '{"name": "Alice", "age": 30}'
data = tronpy.loads(json_string)  # Works!
```

## API Documentation

`tronpy` provides the same API as Python's `json` module:

### Functions

- `dumps(obj, **kwargs)` - Serialize obj to TRON format string
- `dump(obj, fp, **kwargs)` - Serialize obj to TRON format stream
- `loads(s, **kwargs)` - Deserialize TRON string to Python object
- `load(fp, **kwargs)` - Deserialize TRON stream to Python object

### Classes

- `TRONEncoder` - Extensible encoder (like `json.JSONEncoder`)
- `TRONDecoder` - Simple decoder (like `json.JSONDecoder`)

### Exceptions

- `TRONDecodeError` - Raised when decoding fails
- `TRONEncodeError` - Raised when encoding fails

## When Does TRON Help?

TRON provides the most benefit when you have:

1. **Repeated object structures** - Multiple objects with the same properties
2. **Multiple properties** - Objects with >1 property
3. **Large datasets** - More objects = more token savings

TRON automatically decides when to use classes based on these factors. Single-occurrence objects or objects with only one property stay as regular JSON.

## Development

### Setup

```bash
# Clone the repository
git clone https://github.com/visionik/tronpy.git
cd tronpy

# Create virtual environment
python3 -m venv venv
source venv/bin/activate  # or `venv\Scripts\activate` on Windows

# Install development dependencies
pip install -e ".[dev]"
```

### Using Taskfile

This project uses [Task](https://taskfile.dev/) for automation:

```bash
task --list              # List all available tasks
task py:install          # Install dependencies
task py:fmt              # Format code
task py:lint             # Lint code
task py:type             # Type check
task test                # Run tests
task test:coverage       # Run tests with coverage
task check               # Run all quality checks
```

### Running Tests

```bash
# Run all tests
task test

# Run with coverage
task test:coverage

# Run specific test file
pytest tests/test-encoder.py
```

### Code Quality

```bash
# Format code
task py:fmt

# Lint code
task py:lint

# Type check
task py:type

# Run all quality checks
task quality
```

## Project Status

This project is currently in **alpha** development. The API is stable but may change before v1.0.

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/amazing-feature`)
3. Run quality checks (`task check`)
4. Commit your changes (`git commit -m 'feat: add amazing feature'`)
5. Push to the branch (`git push origin feature/amazing-feature`)
6. Open a Pull Request

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Related Projects

- [TRON Format Specification](https://github.com/tron-format/tron-format.github.io)
- [tron-javascript](https://github.com/tron-format/tron-javascript) - JavaScript implementation
- [trongo](https://github.com/visionik/trongo) - Go implementation

## Acknowledgments

- TRON format specification by the TRON format team
- Inspired by JSON and Protocol Buffers

---

**Note:** This is an implementation of the TRON specification. For more details about the TRON format itself, visit the [official specification](https://github.com/tron-format/tron-format.github.io/blob/main/SPEC.md).

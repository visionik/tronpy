# tronpy Specification

## Overview

**tronpy** is a Python implementation of TRON (Token Reduced Object Notation), a data serialization format that extends JSON with class definitions to reduce token usage. This library provides a drop-in replacement for Python's standard `json` module with full API compatibility.

## Project Goals

1. **API Compatibility**: Provide the same interface as Python's standard `json` module
2. **Format Compliance**: Implement the complete TRON specification as defined at https://github.com/tron-format/tron-format.github.io/blob/main/SPEC.md
3. **High Quality**: Deliver production-ready, readable, maintainable code
4. **Performance**: Optimize for both encoding and decoding operations
5. **Type Safety**: Full type hint coverage with mypy strict mode compliance

## TRON Format

TRON is a superset of JSON that allows defining "classes" (schemas) for objects, reducing repetition of property names. Key features:

- **JSON Superset**: Any valid JSON is valid TRON
- **Class Definitions**: Define reusable object schemas
- **Token Efficiency**: Reduces token count for LLM applications
- **Named Arguments**: Optional named parameters for class instantiation
- **Comments**: Single-line comments with `#`
- **Trailing Commas**: Optional trailing commas in arrays and objects

### Example

```python
# TRON format with class definitions
class Order: index,items,total
class Product: index,name,price,quantity

Order("ord-123",[Product(1,"Widget",19.99,2),Product(2,"Gadget",29.99,1)],109.96)
```

Equivalent JSON:
```json
{"index":"ord-123","items":[{"index":1,"name":"Widget","price":19.99,"quantity":2},{"index":2,"name":"Gadget","price":29.99,"quantity":1}],"total":109.96}
```

## API Requirements

### Core Functions

The library must provide the following functions with signatures matching Python's `json` module:

```python
def dumps(obj: Any, *, skipkeys: bool = False, ensure_ascii: bool = True, 
          check_circular: bool = True, allow_nan: bool = True, 
          cls: Optional[Type[TRONEncoder]] = None, indent: Optional[Union[int, str]] = None,
          separators: Optional[Tuple[str, str]] = None, default: Optional[Callable] = None,
          sort_keys: bool = False, **kw: Any) -> str:
    """Serialize obj to a TRON formatted string."""

def dump(obj: Any, fp: IO[str], *, skipkeys: bool = False, ensure_ascii: bool = True,
         check_circular: bool = True, allow_nan: bool = True, 
         cls: Optional[Type[TRONEncoder]] = None, indent: Optional[Union[int, str]] = None,
         separators: Optional[Tuple[str, str]] = None, default: Optional[Callable] = None,
         sort_keys: bool = False, **kw: Any) -> None:
    """Serialize obj as a TRON formatted stream to fp."""

def loads(s: str, *, cls: Optional[Type[TRONDecoder]] = None, 
          object_hook: Optional[Callable] = None, parse_float: Optional[Callable] = None,
          parse_int: Optional[Callable] = None, parse_constant: Optional[Callable] = None,
          object_pairs_hook: Optional[Callable] = None, **kw: Any) -> Any:
    """Deserialize s (a string instance containing a TRON document) to a Python object."""

def load(fp: IO[str], *, cls: Optional[Type[TRONDecoder]] = None,
         object_hook: Optional[Callable] = None, parse_float: Optional[Callable] = None,
         parse_int: Optional[Callable] = None, parse_constant: Optional[Callable] = None,
         object_pairs_hook: Optional[Callable] = None, **kw: Any) -> Any:
    """Deserialize fp (a file-like object containing a TRON document) to a Python object."""
```

### Encoder/Decoder Classes

```python
class TRONEncoder:
    """Extensible TRON encoder for Python data structures."""
    
class TRONDecoder:
    """Simple TRON decoder."""
```

### Exceptions

```python
class TRONDecodeError(ValueError):
    """Raised when TRON decoding fails."""
    
class TRONEncodeError(TypeError):
    """Raised when TRON encoding fails."""
```

## Technical Requirements

### Python Standards (from warp-python.md)

1. **Python Version**: 3.11+
2. **Documentation**: PEP 257 docstrings for all public APIs
3. **Style**: PEP 8 compliance via ruff + black + isort
4. **Type Hints**: PEP 484 type hints for all functions/methods, mypy strict mode
5. **Line Length**: 100 characters

### Code Quality Standards (from warp.md)

1. **Modularity**: Follow DRY (Don't Repeat Yourself) principles
2. **Readability**: Clear, self-documenting code with appropriate comments
3. **Performance**: Optimize for speed without sacrificing readability
4. **File Naming**: Use hyphens instead of underscores (e.g., `tron-encoder.py`)
5. **Secrets Management**: All secrets in `secrets/` directory, never in code
6. **Documentation**: All markdown files in `docs/`, project history in `history/`

### Testing Requirements

1. **Framework**: pytest + pytest-cov + pytest-mock
2. **Coverage**: ≥90% overall and per-module coverage
3. **Test Types**:
   - Unit tests for all public functions
   - Integration tests for critical paths
   - Fuzzing tests for all input points
4. **Fuzzing**: Minimum 50 samples per input point using hypothesis or similar
5. **Exclusions**: Exclude `__main__`/entry points from coverage
6. **Test Location**: Tests in `tests/` directory, integration tests in `tests/integration/`
7. **fuzzing**: also implement fuzzing tests with the hypothesis module; at least 50 samples per input-point

### Task-Based Workflow (from warp-taskfile.md)

Use Taskfile for all repeatable operations:

```bash
task --list              # List all available tasks
task py:install          # Install dependencies
task py:fmt              # Format code (black + isort)
task py:lint             # Lint code (ruff)
task py:type             # Type check (mypy)
task test                # Run tests
task test:coverage       # Run tests with coverage report
task quality             # Run all quality checks
task check               # Run all checks before commit
```

### Commit Conventions (from warp.md)

Follow [Conventional Commits](https://www.conventionalcommits.org/en/v1.0.0/):

Format: `type(scope): description`

Types: `feat`, `fix`, `docs`, `style`, `refactor`, `test`, `chore`, `perf`, `ci`, `build`, `revert`

Example: `feat(encoder): add support for named arguments`

## Implementation Strategy

### Phase 1: Core Parser & Lexer
- Implement TRON lexer (tokenizer)
- Implement TRON parser
- Support all TRON syntax: classes, instantiation, named arguments, comments
- Handle all JSON types: strings, numbers, booleans, null, arrays, objects

### Phase 2: Encoder
- Implement class discovery and generation
- Implement token-efficient encoding strategies
- Support all json.dumps() parameters
- Optimize for minimal token count

### Phase 3: Decoder
- Implement TRON to Python object conversion
- Support all json.loads() parameters
- Handle error cases gracefully

### Phase 4: API Compatibility Layer
- Implement full json module API
- Add custom encoder/decoder support
- Support all json module parameters

### Phase 5: Testing & Validation
- Unit tests for all components
- Integration tests for end-to-end scenarios
- Fuzzing tests with hypothesis
- Performance benchmarks

## Project Structure

```
tronpy/
├── src/
│   └── tronpy/
│       ├── __init__.py          # Public API exports
│       ├── encoder.py           # TRON encoder implementation
│       ├── decoder.py           # TRON decoder implementation
│       ├── lexer.py             # Tokenizer
│       ├── parser.py            # Parser
│       ├── class-generator.py   # Class definition generation
│       └── exceptions.py        # Custom exceptions
├── tests/
│   ├── test-encoder.py
│   ├── test-decoder.py
│   ├── test-lexer.py
│   ├── test-parser.py
│   ├── test-api-compat.py
│   ├── test-fuzzing.py
│   └── integration/
│       └── test-end-to-end.py
├── docs/
│   ├── warp.md                  # Project-specific Warp guidelines
│   └── api.md                   # API documentation
├── history/                     # Archived plans and decisions
├── pyproject.toml               # Project configuration
├── Taskfile.yml                 # Task definitions
├── README.md                    # User-facing documentation
├── SPECIFICATION.md             # This file
└── LICENSE                      # MIT License
```

## Dependencies

### Production
- Python 3.11+

### Development
- pytest >= 7.4
- pytest-cov >= 4.1
- pytest-mock >= 3.12
- hypothesis >= 6.0 (for fuzzing)
- black >= 23
- isort >= 5.12
- ruff >= 0.1
- mypy >= 1.7

## Reference Implementations

### Go Implementation (trongo)
Repository: https://github.com/visionik/trongo

Key learnings:
- Matches `encoding/json` package API
- Provides `Marshal()`, `Unmarshal()`, `MarshalIndent()`
- Uses struct tags for field mapping
- Supports custom marshal/unmarshal methods
- Optimized for performance

### JavaScript Implementation
Repository: https://github.com/tron-format/tron-javascript

Key learnings:
- Provides parse() and stringify() functions matching JSON API
- Handles all TRON-specific syntax
- Browser and Node.js compatible

## Token Efficiency Strategy

The encoder should implement the following strategy for optimal token reduction:

1. **Class Naming**: Use single letters A-Z, then A1-Z1, A2-Z2, etc.
2. **Class Usage Decision**:
   - If object has 1 property OR appears once: use JSON syntax
   - If object has >1 properties AND appears >1 time: use class instantiation
3. **Class Ordering**: Define classes in order of first appearance (simpler than frequency-based)
4. **No Named Arguments**: Don't generate named arguments programmatically (for token efficiency)

## Quality Assurance Checklist

Before any release:

- [ ] All tests pass with ≥90% coverage
- [ ] Fuzzing tests run successfully (≥50 samples per input)
- [ ] `task py:fmt` - Code formatted
- [ ] `task py:lint` - No linting errors
- [ ] `task py:type` - No type checking errors
- [ ] `task check` - All quality checks pass
- [ ] Documentation is complete and accurate
- [ ] CHANGELOG updated
- [ ] Version bumped appropriately
- [ ] Commit messages follow conventional commits

## Performance Targets

- **Encoding**: Target 80% of standard json.dumps() speed for pure JSON
- **Decoding**: Target 70% of standard json.loads() speed for pure JSON
- **Token Reduction**: Average 30-40% token reduction for structured data with repeated objects
- **Memory**: No more than 2x memory usage compared to standard json module

## Future Enhancements

- Command-line tool for TRON conversion
- Pretty-printing with syntax highlighting
- Schema validation
- Streaming encoder/decoder for large datasets
- C extension for performance-critical paths
- Integration with popular frameworks (FastAPI, Django, Flask)

## Success Criteria

1. ✅ Drop-in replacement for Python's json module
2. ✅ Full TRON specification compliance
3. ✅ ≥90% test coverage
4. ✅ All quality checks passing
5. ✅ Comprehensive documentation
6. ✅ Performance within acceptable range
7. ✅ No security vulnerabilities
8. ✅ Follows all Warp guidelines from docs/warp*.md

## License

MIT License

## Maintainer

Vis (visionik)

---

**Note**: This specification is a living document and may be updated as the project evolves. All changes should be documented in the project history.

"""End-to-end integration tests for tronpy."""

import tronpy


class TestEndToEnd:
    """Integration tests for complete encode/decode cycles."""

    def test_simple_round_trip(self) -> None:
        """Test encoding and decoding simple data."""
        data = {"name": "Alice", "age": 30}
        encoded = tronpy.dumps(data)
        decoded = tronpy.loads(encoded)
        assert decoded == data

    def test_repeated_objects(self) -> None:
        """Test that repeated objects use class definitions."""
        data = [
            {"name": "Alice", "age": 30},
            {"name": "Bob", "age": 25},
            {"name": "Charlie", "age": 35},
        ]

        encoded = tronpy.dumps(data)
        
        # Should contain class definition
        assert "class A:" in encoded
        # Should use class instantiation
        assert "A(" in encoded

        # Round trip should preserve data
        decoded = tronpy.loads(encoded)
        assert decoded == data

    def test_mixed_structures(self) -> None:
        """Test encoding/decoding mixed data structures."""
        data = {
            "users": [
                {"name": "Alice", "age": 30},
                {"name": "Bob", "age": 25},
            ],
            "metadata": {
                "count": 2,
                "timestamp": "2024-01-01",
            },
        }

        encoded = tronpy.dumps(data)
        decoded = tronpy.loads(encoded)
        assert decoded == data

    def test_nested_repeated_objects(self) -> None:
        """Test nested structures with repeated objects."""
        data = {
            "orders": [
                {
                    "id": "ord-1",
                    "items": [
                        {"product": "Widget", "qty": 2},
                        {"product": "Gadget", "qty": 1},
                    ],
                },
                {
                    "id": "ord-2",
                    "items": [
                        {"product": "Widget", "qty": 1},
                        {"product": "Thing", "qty": 3},
                    ],
                },
            ]
        }

        encoded = tronpy.dumps(data)
        decoded = tronpy.loads(encoded)
        assert decoded == data

    def test_primitives(self) -> None:
        """Test all primitive types."""
        data = {
            "string": "hello",
            "number": 42,
            "float": 3.14,
            "bool_true": True,
            "bool_false": False,
            "null": None,
        }

        encoded = tronpy.dumps(data)
        decoded = tronpy.loads(encoded)
        assert decoded == data

    def test_empty_structures(self) -> None:
        """Test empty lists and objects."""
        data = {
            "empty_list": [],
            "empty_object": {},
            "nested": [[], {}],
        }

        encoded = tronpy.dumps(data)
        decoded = tronpy.loads(encoded)
        assert decoded == data

    def test_drop_in_replacement(self) -> None:
        """Test that tronpy can be used as a drop-in replacement for json."""
        import tronpy as json

        data = [
            {"name": "Alice", "age": 30},
            {"name": "Bob", "age": 25},
        ]

        # Use as drop-in replacement
        encoded = json.dumps(data)
        decoded = json.loads(encoded)
        assert decoded == data

    def test_indented_output(self) -> None:
        """Test pretty-printed output."""
        data = {"name": "Alice", "age": 30}
        
        encoded = tronpy.dumps(data, indent=2)
        assert "\n" in encoded  # Should have newlines
        
        decoded = tronpy.loads(encoded)
        assert decoded == data

    def test_file_operations(self) -> None:
        """Test dump() and load() with files."""
        import tempfile

        data = [
            {"name": "Alice", "age": 30},
            {"name": "Bob", "age": 25},
        ]

        # Write to file
        with tempfile.NamedTemporaryFile(mode="w+", delete=False, suffix=".tron") as f:
            tronpy.dump(data, f)
            filename = f.name

        # Read from file
        with open(filename, "r") as f:
            decoded = tronpy.load(f)

        assert decoded == data

        # Cleanup
        import os
        os.unlink(filename)

    def test_token_reduction(self) -> None:
        """Verify that TRON format reduces token count."""
        import json

        data = [
            {"name": "Alice", "age": 30, "email": "alice@example.com"},
            {"name": "Bob", "age": 25, "email": "bob@example.com"},
            {"name": "Charlie", "age": 35, "email": "charlie@example.com"},
        ]

        json_str = json.dumps(data)
        tron_str = tronpy.dumps(data)

        # TRON should be shorter
        assert len(tron_str) < len(json_str)
        
        # Verify correctness
        decoded = tronpy.loads(tron_str)
        assert decoded == data

    def test_no_class_for_single_occurrence(self) -> None:
        """Test that single-occurrence objects don't get classes."""
        data = [
            {"name": "Alice", "age": 30},
            {"foo": "bar"},  # Different structure, single occurrence
        ]

        encoded = tronpy.dumps(data)
        
        # Should only have one class (for repeated structure)
        class_count = encoded.count("class ")
        assert class_count == 1

        # Round trip
        decoded = tronpy.loads(encoded)
        assert decoded == data

    def test_no_class_for_single_property(self) -> None:
        """Test that objects with single property don't use classes."""
        data = [
            {"id": 1},
            {"id": 2},
            {"id": 3},
        ]

        encoded = tronpy.dumps(data)
        
        # Should NOT have class definitions (single property)
        assert "class" not in encoded

        # Round trip
        decoded = tronpy.loads(encoded)
        assert decoded == data

    def test_unicode_strings(self) -> None:
        """Test encoding/decoding unicode strings."""
        data = {
            "english": "Hello",
            "japanese": "こんにちは",
            "emoji": "😀",
            "mixed": "Hello 世界 🌍",
        }

        encoded = tronpy.dumps(data)
        decoded = tronpy.loads(encoded)
        assert decoded == data

    def test_escaped_strings(self) -> None:
        """Test strings with special characters."""
        data = {
            "newline": "line1\nline2",
            "tab": "col1\tcol2",
            "quote": 'He said "hello"',
            "backslash": "path\\to\\file",
        }

        encoded = tronpy.dumps(data)
        decoded = tronpy.loads(encoded)
        assert decoded == data

    def test_deeply_nested(self) -> None:
        """Test deeply nested structures."""
        data = {
            "level1": {
                "level2": {
                    "level3": {
                        "level4": {
                            "value": "deep",
                        }
                    }
                }
            }
        }

        encoded = tronpy.dumps(data)
        decoded = tronpy.loads(encoded)
        assert decoded == data

    def test_comments_preserved_in_parsing(self) -> None:
        """Test that comments in TRON input are properly handled."""
        tron_str = """
        # This is a comment
        class Person: name,age
        # Another comment
        [Person("Alice", 30), Person("Bob", 25)]
        """

        decoded = tronpy.loads(tron_str)
        expected = [
            {"name": "Alice", "age": 30},
            {"name": "Bob", "age": 25},
        ]
        assert decoded == expected

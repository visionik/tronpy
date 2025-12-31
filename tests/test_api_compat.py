"""API compatibility tests with standard json module."""

import json
import tempfile

import pytest

import tronpy


class TestAPICompatibility:
    """Test that tronpy API matches json module API."""

    def test_dumps_signature_compatible(self) -> None:
        """Verify dumps() accepts all json.dumps() parameters."""
        data = {"name": "Alice", "age": 30}

        # Test each parameter
        result = tronpy.dumps(data)
        assert isinstance(result, str)

        result = tronpy.dumps(data, skipkeys=True)
        assert isinstance(result, str)

        result = tronpy.dumps(data, ensure_ascii=True)
        assert isinstance(result, str)

        result = tronpy.dumps(data, check_circular=True)
        assert isinstance(result, str)

        result = tronpy.dumps(data, allow_nan=True)
        assert isinstance(result, str)

        result = tronpy.dumps(data, indent=2)
        assert isinstance(result, str)

        result = tronpy.dumps(data, separators=(",", ":"))
        assert isinstance(result, str)

        result = tronpy.dumps(data, sort_keys=True)
        assert isinstance(result, str)

        # Custom encoder
        result = tronpy.dumps(data, cls=tronpy.TRONEncoder)
        assert isinstance(result, str)

        # Default handler
        def default_handler(obj: object) -> str:
            return str(obj)

        result = tronpy.dumps(data, default=default_handler)
        assert isinstance(result, str)

        # Multiple parameters
        result = tronpy.dumps(
            data,
            indent=2,
            sort_keys=True,
            ensure_ascii=False,
        )
        assert isinstance(result, str)

    def test_dump_signature_compatible(self) -> None:
        """Verify dump() accepts all json.dump() parameters."""
        data = {"name": "Alice"}

        with tempfile.NamedTemporaryFile(mode="w+", delete=False) as f:
            tronpy.dump(
                data,
                f,
                indent=2,
                sort_keys=True,
                ensure_ascii=False,
            )
            filename = f.name

        with open(filename, "r") as f:
            content = f.read()
            assert "Alice" in content

        import os
        os.unlink(filename)

    def test_loads_signature_compatible(self) -> None:
        """Verify loads() accepts all json.loads() parameters."""
        data_str = '{"name": "Alice", "age": 30}'

        # Basic call
        result = tronpy.loads(data_str)
        assert isinstance(result, dict)

        # With object_hook
        def obj_hook(obj: dict) -> dict:
            return obj

        result = tronpy.loads(data_str, object_hook=obj_hook)
        assert isinstance(result, dict)

        # With parse_float
        result = tronpy.loads(data_str, parse_float=float)
        assert isinstance(result, dict)

        # With parse_int
        result = tronpy.loads(data_str, parse_int=int)
        assert isinstance(result, dict)

        # With object_pairs_hook
        def pairs_hook(pairs: list) -> dict:
            return dict(pairs)

        result = tronpy.loads(data_str, object_pairs_hook=pairs_hook)
        assert isinstance(result, dict)

        # Custom decoder
        result = tronpy.loads(data_str, cls=tronpy.TRONDecoder)
        assert isinstance(result, dict)

    def test_load_signature_compatible(self) -> None:
        """Verify load() accepts all json.load() parameters."""
        data_str = '{"test": "value"}'

        with tempfile.NamedTemporaryFile(mode="w+", delete=False) as f:
            f.write(data_str)
            filename = f.name

        with open(filename, "r") as f:
            result = tronpy.load(
                f,
                object_hook=lambda x: x,
                parse_float=float,
            )

        assert result == {"test": "value"}

        import os
        os.unlink(filename)

    def test_encoder_class_available(self) -> None:
        """Test that TRONEncoder class is available."""
        assert hasattr(tronpy, "TRONEncoder")
        encoder = tronpy.TRONEncoder()
        assert hasattr(encoder, "encode")

    def test_decoder_class_available(self) -> None:
        """Test that TRONDecoder class is available."""
        assert hasattr(tronpy, "TRONDecoder")
        decoder = tronpy.TRONDecoder()
        assert hasattr(decoder, "decode")

    def test_exceptions_available(self) -> None:
        """Test that exceptions are available."""
        assert hasattr(tronpy, "TRONDecodeError")
        assert hasattr(tronpy, "TRONEncodeError")
        assert issubclass(tronpy.TRONDecodeError, ValueError)
        assert issubclass(tronpy.TRONEncodeError, TypeError)

    def test_version_available(self) -> None:
        """Test that version is available."""
        assert hasattr(tronpy, "__version__")
        assert isinstance(tronpy.__version__, str)


class TestDropInReplacement:
    """Test tronpy as a drop-in replacement for json."""

    def test_import_as_json(self) -> None:
        """Test importing tronpy as json."""
        import tronpy as json_replacement

        data = {"test": "value"}
        encoded = json_replacement.dumps(data)
        decoded = json_replacement.loads(encoded)
        assert decoded == data

    def test_basic_json_workflow(self) -> None:
        """Test basic json workflow with tronpy."""
        # This is how users would migrate from json to tronpy
        import tronpy as json

        # Encode
        data = {"users": [{"name": "Alice"}, {"name": "Bob"}]}
        json_str = json.dumps(data)

        # Decode
        result = json.loads(json_str)
        assert result == data

    def test_backwards_compatible_with_json(self) -> None:
        """Test that tronpy can decode standard JSON."""
        # Standard JSON string
        json_str = json.dumps({"name": "Alice", "age": 30})

        # Should decode with tronpy
        result = tronpy.loads(json_str)
        assert result == {"name": "Alice", "age": 30}

    def test_file_operations_compatible(self) -> None:
        """Test file operations match json module."""
        import tronpy as json_lib

        data = {"test": "value"}

        # Write
        with tempfile.NamedTemporaryFile(mode="w+", delete=False) as f:
            json_lib.dump(data, f)
            filename = f.name

        # Read
        with open(filename, "r") as f:
            result = json_lib.load(f)

        assert result == data

        import os
        os.unlink(filename)


class TestParameterBehavior:
    """Test that parameters behave like json module."""

    def test_sort_keys_behavior(self) -> None:
        """Test sort_keys behaves like json module."""
        data = {"z": 1, "a": 2, "m": 3}

        # With sort_keys=True
        tron_sorted = tronpy.dumps(data, sort_keys=True)
        json_sorted = json.dumps(data, sort_keys=True)

        # Both should have keys in same order
        tron_decoded = tronpy.loads(tron_sorted)
        json_decoded = json.loads(json_sorted)
        assert tron_decoded == json_decoded

    def test_indent_behavior(self) -> None:
        """Test indent behaves like json module."""
        data = {"a": 1, "b": 2}

        # With indent
        tron_indented = tronpy.dumps(data, indent=2)
        assert "\n" in tron_indented
        assert "  " in tron_indented

        # Can decode back
        decoded = tronpy.loads(tron_indented)
        assert decoded == data

    def test_ensure_ascii_behavior(self) -> None:
        """Test ensure_ascii behaves similarly to json module."""
        data = {"text": "こんにちは"}

        # With ensure_ascii=False
        tron_result = tronpy.dumps(data, ensure_ascii=False)
        assert "こんにちは" in tron_result

        # With ensure_ascii=True
        tron_ascii = tronpy.dumps(data, ensure_ascii=True)
        assert "\\u" in tron_ascii

    def test_skipkeys_behavior(self) -> None:
        """Test skipkeys behaves like json module."""
        # With skipkeys=False (default), should raise error
        with pytest.raises(tronpy.TRONEncodeError):
            tronpy.dumps({1: "value"}, skipkeys=False)

        # With skipkeys=True, should skip non-string keys
        result = tronpy.dumps({1: "invalid", "valid": "ok"}, skipkeys=True)
        assert "valid" in result
        assert "invalid" not in result

    def test_allow_nan_behavior(self) -> None:
        """Test allow_nan behaves like json module."""
        # With allow_nan=False, should raise error
        with pytest.raises(tronpy.TRONEncodeError):
            tronpy.dumps(float("nan"), allow_nan=False)

        # With allow_nan=True, should encode (though not standard JSON)
        result = tronpy.dumps(float("nan"), allow_nan=True)
        assert "NaN" in result

    def test_check_circular_behavior(self) -> None:
        """Test check_circular behaves like json module."""
        data: dict = {"a": 1}
        data["self"] = data  # Circular reference

        # With check_circular=True, should raise error
        with pytest.raises(tronpy.TRONEncodeError, match="Circular"):
            tronpy.dumps(data, check_circular=True)

    def test_object_hook_behavior(self) -> None:
        """Test object_hook behaves like json module."""

        def hook(obj: dict) -> dict:
            if "name" in obj:
                obj["name"] = obj["name"].upper()
            return obj

        # Standard JSON
        json_str = '{"name": "alice"}'
        json_result = json.loads(json_str, object_hook=hook)

        # TRON
        tron_result = tronpy.loads(json_str, object_hook=hook)

        # Should behave the same
        assert json_result == tron_result == {"name": "ALICE"}

    def test_parse_float_behavior(self) -> None:
        """Test parse_float behaves like json module."""
        from decimal import Decimal

        json_str = '3.14'

        json_result = json.loads(json_str, parse_float=Decimal)
        tron_result = tronpy.loads(json_str, parse_float=Decimal)

        assert type(json_result) == type(tron_result) == Decimal
        assert json_result == tron_result

    def test_default_handler_behavior(self) -> None:
        """Test default parameter behaves like json module."""
        from datetime import datetime

        def default_handler(obj: object) -> str:
            if isinstance(obj, datetime):
                return obj.isoformat()
            raise TypeError(f"Object of type {type(obj).__name__} is not JSON serializable")

        now = datetime.now()
        data = {"timestamp": now}

        # Both should use default handler
        tron_result = tronpy.dumps(data, default=default_handler)
        assert now.isoformat() in tron_result


class TestExceptionCompatibility:
    """Test that exceptions behave like json module."""

    def test_decode_error_on_invalid_json(self) -> None:
        """Test that invalid JSON raises decode error."""
        with pytest.raises(tronpy.TRONDecodeError):
            tronpy.loads("{invalid json}")

        with pytest.raises(tronpy.TRONDecodeError):
            tronpy.loads("[1, 2, ")  # Incomplete

    def test_encode_error_on_invalid_data(self) -> None:
        """Test that non-serializable data raises encode error."""

        class CustomObject:
            pass

        with pytest.raises(tronpy.TRONEncodeError, match="not JSON serializable"):
            tronpy.dumps(CustomObject())

    def test_error_messages_informative(self) -> None:
        """Test that error messages are informative."""
        try:
            tronpy.loads('{"incomplete": ')
        except tronpy.TRONDecodeError as e:
            # Should have position information
            error_msg = str(e)
            assert "line" in error_msg or "char" in error_msg

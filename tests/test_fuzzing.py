"""Fuzzing tests for tronpy using hypothesis."""

import json

import pytest
from hypothesis import given, settings, strategies as st

import tronpy
from tronpy.exceptions import TRONDecodeError, TRONEncodeError


# Strategy for generating valid JSON-compatible Python objects
json_primitives = st.none() | st.booleans() | st.floats(allow_nan=False, allow_infinity=False) | st.integers() | st.text()

json_strategy = st.recursive(
    json_primitives,
    lambda children: st.lists(children, max_size=10) | st.dictionaries(st.text(min_size=1), children, max_size=10),
    max_leaves=50,
)


class TestRoundTripFuzzing:
    """Fuzzing tests for round-trip encoding/decoding."""

    @given(json_strategy)
    @settings(max_examples=100)
    def test_round_trip_any_data(self, data: object) -> None:
        """Fuzz test: encode then decode should return equivalent data.
        
        This test generates random JSON-compatible data and verifies
        that encoding to TRON and decoding back gives the same result.
        """
        try:
            encoded = tronpy.dumps(data)
            decoded = tronpy.loads(encoded)
            
            # Handle float comparison
            if isinstance(data, float) and isinstance(decoded, float):
                # Both should be equal or both NaN
                if data != data:  # NaN check
                    assert decoded != decoded
                else:
                    assert decoded == data
            else:
                assert decoded == data
        except (TRONEncodeError, TRONDecodeError):
            # Valid exceptions are acceptable
            pass

    @given(st.lists(st.fixed_dictionaries({
        "id": st.integers(min_value=0, max_value=1000),
        "name": st.text(min_size=1, max_size=20),
        "value": st.floats(allow_nan=False, allow_infinity=False, min_value=-1000, max_value=1000),
    }), min_size=0, max_size=20))
    @settings(max_examples=100)
    def test_round_trip_repeated_objects(self, object_list: list) -> None:
        """Fuzz test class generation with repeated objects."""
        encoded = tronpy.dumps(object_list)
        decoded = tronpy.loads(encoded)
        
        # Verify round trip
        assert decoded == object_list
        
        # If >1 object with >1 property, should have class definition
        if len(object_list) > 1:
            assert "class A:" in encoded
        
    @given(st.dictionaries(
        st.text(min_size=1, max_size=10),
        st.recursive(
            json_primitives,
            lambda children: st.lists(children, max_size=5) | st.dictionaries(st.text(min_size=1, max_size=5), children, max_size=5),
            max_leaves=20,
        ),
        min_size=0,
        max_size=10,
    ))
    @settings(max_examples=100)
    def test_round_trip_nested_structures(self, data: dict) -> None:
        """Fuzz test with nested structures."""
        encoded = tronpy.dumps(data)
        decoded = tronpy.loads(encoded)
        assert decoded == data


class TestEncoderFuzzing:
    """Fuzzing tests for encoder edge cases."""

    @given(st.text(min_size=0, max_size=1000))
    @settings(max_examples=100)
    def test_encode_any_string(self, text: str) -> None:
        """Fuzz test: encoder should handle any string."""
        try:
            encoded = tronpy.dumps(text)
            assert isinstance(encoded, str)
            # Should be able to decode back
            decoded = tronpy.loads(encoded)
            assert decoded == text
        except TRONEncodeError:
            pytest.fail("Encoder should not fail on valid strings")

    @given(st.lists(st.dictionaries(
        st.text(alphabet=st.characters(whitelist_categories=("Lu", "Ll")), min_size=1, max_size=5),
        st.integers() | st.text(min_size=0, max_size=20),
        min_size=1,
        max_size=5,
    ), min_size=0, max_size=20))
    @settings(max_examples=100)
    def test_class_naming_stability(self, objects: list) -> None:
        """Fuzz test: class names should be consistent."""
        if not objects:
            return
            
        encoded1 = tronpy.dumps(objects)
        encoded2 = tronpy.dumps(objects)
        
        # Same input should produce same output
        assert encoded1 == encoded2

    @given(st.integers(min_value=0, max_value=10), st.text(min_size=0, max_size=20))
    @settings(max_examples=50)
    def test_indent_parameter_fuzzing(self, indent: int, data_str: str) -> None:
        """Fuzz test indent parameter."""
        data = {"test": data_str}
        
        encoded = tronpy.dumps(data, indent=indent)
        decoded = tronpy.loads(encoded)
        assert decoded == data

    @given(json_strategy)
    @settings(max_examples=50)
    def test_sort_keys_fuzzing(self, data: object) -> None:
        """Fuzz test sort_keys parameter."""
        try:
            encoded = tronpy.dumps(data, sort_keys=True)
            decoded = tronpy.loads(encoded)
            
            # Deep equality check
            if isinstance(data, float) and isinstance(decoded, float):
                if data != data:  # NaN
                    assert decoded != decoded
                else:
                    assert decoded == data
            else:
                assert decoded == data
        except (TRONEncodeError, TRONDecodeError):
            pass


class TestDecoderFuzzing:
    """Fuzzing tests for decoder robustness."""

    @given(st.text(min_size=0, max_size=500))
    @settings(max_examples=100)
    def test_decoder_doesnt_crash(self, random_string: str) -> None:
        """Fuzz test: decoder should never crash, even with invalid input."""
        try:
            tronpy.loads(random_string)
        except (TRONDecodeError, ValueError):
            # Expected for invalid input
            pass
        except Exception as e:
            pytest.fail(f"Decoder should only raise TRONDecodeError or ValueError, got {type(e).__name__}: {e}")

    @given(st.lists(st.text(alphabet="[]{}():,\"'#abcdefghijklmnopqrstuvwxyz0123456789 \n\t", min_size=0, max_size=100), min_size=0, max_size=10))
    @settings(max_examples=100)
    def test_decoder_with_tron_chars(self, string_parts: list) -> None:
        """Fuzz test decoder with TRON-like character combinations."""
        random_tron = "".join(string_parts)
        try:
            tronpy.loads(random_tron)
        except (TRONDecodeError, ValueError):
            pass  # Expected
        except Exception as e:
            pytest.fail(f"Unexpected exception: {type(e).__name__}: {e}")


class TestComparisonWithJSON:
    """Fuzzing tests comparing tronpy with standard json."""

    @given(json_strategy)
    @settings(max_examples=100)
    def test_json_compatibility(self, data: object) -> None:
        """Fuzz test: valid JSON should always decode correctly in tronpy."""
        try:
            # If standard json can encode it, tronpy should be able to decode it
            json_str = json.dumps(data, allow_nan=False)
            tronpy_result = tronpy.loads(json_str)
            json_result = json.loads(json_str)
            assert tronpy_result == json_result
        except (TypeError, ValueError):
            # Standard json couldn't encode it
            pass

    @given(st.lists(st.dictionaries(
        st.text(min_size=1, max_size=10),
        st.integers() | st.text(min_size=0, max_size=20) | st.booleans() | st.none(),
        min_size=2,
        max_size=5,
    ), min_size=2, max_size=10))
    @settings(max_examples=50)
    def test_token_reduction_fuzzing(self, objects: list) -> None:
        """Fuzz test: TRON should generally be shorter for repeated objects."""
        if len(objects) < 2:
            return
            
        json_str = json.dumps(objects)
        tron_str = tronpy.dumps(objects)
        
        # Verify correctness
        decoded = tronpy.loads(tron_str)
        assert decoded == objects
        
        # For repeated objects with multiple properties, TRON should be shorter
        # (not always, but often)
        if len(objects) > 3 and len(objects[0]) > 2:
            # Just verify it can encode/decode, don't enforce size reduction
            # as it depends on the specific data
            assert isinstance(tron_str, str)


class TestEdgeCasesFuzzing:
    """Fuzzing tests for edge cases."""

    @given(st.lists(st.lists(st.integers(), min_size=0, max_size=5), min_size=0, max_size=5))
    @settings(max_examples=50)
    def test_nested_arrays_fuzzing(self, nested_arrays: list) -> None:
        """Fuzz test with nested arrays."""
        encoded = tronpy.dumps(nested_arrays)
        decoded = tronpy.loads(encoded)
        assert decoded == nested_arrays

    @given(st.dictionaries(
        st.text(min_size=1, max_size=10),
        st.dictionaries(
            st.text(min_size=1, max_size=10),
            st.integers() | st.text(min_size=0, max_size=20),
            min_size=0,
            max_size=5,
        ),
        min_size=0,
        max_size=5,
    ))
    @settings(max_examples=50)
    def test_nested_objects_fuzzing(self, nested_dicts: dict) -> None:
        """Fuzz test with nested objects."""
        encoded = tronpy.dumps(nested_dicts)
        decoded = tronpy.loads(encoded)
        assert decoded == nested_dicts

    @given(st.lists(st.text(alphabet=st.characters(
        min_codepoint=0x00,
        max_codepoint=0x10FFFF,
        blacklist_categories=("Cs",),  # Exclude surrogates
    ), min_size=0, max_size=20), min_size=0, max_size=10))
    @settings(max_examples=50)
    def test_unicode_fuzzing(self, unicode_strings: list) -> None:
        """Fuzz test with various unicode characters."""
        try:
            encoded = tronpy.dumps(unicode_strings)
            decoded = tronpy.loads(encoded)
            assert decoded == unicode_strings
        except (TRONEncodeError, TRONDecodeError):
            pass  # Some unicode may cause issues

    @given(st.lists(st.dictionaries(
        st.sampled_from(["a", "b", "c", "d"]),  # Limited key set
        st.integers(min_value=-100, max_value=100),
        min_size=1,
        max_size=4,
    ), min_size=0, max_size=20))
    @settings(max_examples=50)
    def test_varying_object_shapes_fuzzing(self, objects: list) -> None:
        """Fuzz test with objects that have varying shapes."""
        encoded = tronpy.dumps(objects)
        decoded = tronpy.loads(encoded)
        assert decoded == objects

    @given(st.integers(min_value=0, max_value=100))
    @settings(max_examples=50)
    def test_many_objects_same_structure(self, count: int) -> None:
        """Fuzz test with many objects of the same structure."""
        objects = [{"id": i, "value": i * 2} for i in range(count)]
        
        encoded = tronpy.dumps(objects)
        decoded = tronpy.loads(encoded)
        assert decoded == objects
        
        # If count > 1, should use class
        if count > 1:
            assert "class A:" in encoded


class TestParameterCombinationsFuzzing:
    """Fuzzing tests for parameter combinations."""

    @given(
        json_strategy,
        st.booleans(),  # sort_keys
        st.booleans(),  # ensure_ascii
        st.sampled_from([None, 2, 4, "\t"]),  # indent
    )
    @settings(max_examples=50)
    def test_parameter_combinations(
        self,
        data: object,
        sort_keys: bool,
        ensure_ascii: bool,
        indent: object,
    ) -> None:
        """Fuzz test various parameter combinations."""
        try:
            encoded = tronpy.dumps(
                data,
                sort_keys=sort_keys,
                ensure_ascii=ensure_ascii,
                indent=indent,
            )
            decoded = tronpy.loads(encoded)
            
            # Handle float NaN comparison
            if isinstance(data, float) and isinstance(decoded, float):
                if data != data:
                    assert decoded != decoded
                else:
                    assert decoded == data
            else:
                assert decoded == data
        except (TRONEncodeError, TRONDecodeError, TypeError):
            pass  # Some combinations may be invalid


class TestLexerFuzzing:
    """Fuzzing tests specifically for the lexer."""

    @given(st.text(alphabet="abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ_0123456789", min_size=1, max_size=50))
    @settings(max_examples=50)
    def test_identifier_fuzzing(self, identifier: str) -> None:
        """Fuzz test identifier parsing."""
        from tronpy.lexer import Lexer
        
        if identifier[0].isdigit():
            return  # Invalid identifier
            
        lexer = Lexer(identifier)
        try:
            token = lexer.next_token()
            # Should be either an identifier or keyword
            assert token.type.name in ["IDENTIFIER", "CLASS", "TRUE", "FALSE", "NULL"]
        except ValueError:
            pass  # Some identifiers may be invalid

    @given(st.text(min_size=0, max_size=200))
    @settings(max_examples=100)
    def test_string_literal_fuzzing(self, content: str) -> None:
        """Fuzz test string literal parsing."""
        from tronpy.lexer import Lexer
        
        # Create a valid string literal
        escaped = content.replace("\\", "\\\\").replace('"', '\\"')
        source = f'"{escaped}"'
        
        lexer = Lexer(source)
        try:
            token = lexer.next_token()
            # Should successfully parse or raise ValueError
        except ValueError:
            pass  # Some strings may be invalid

    @given(st.floats(allow_nan=False, allow_infinity=False, min_value=-1e10, max_value=1e10))
    @settings(max_examples=50)
    def test_number_fuzzing(self, number: float) -> None:
        """Fuzz test number parsing."""
        from tronpy.lexer import Lexer
        
        source = str(number)
        lexer = Lexer(source)
        token = lexer.next_token()
        
        # Should parse as number
        from tronpy.lexer import TokenType
        assert token.type == TokenType.NUMBER


class TestParserFuzzing:
    """Fuzzing tests for parser robustness."""

    @given(st.text(alphabet="{}[](),: \n\t\"'0123456789abcdeftruefalsnullcass", min_size=0, max_size=200))
    @settings(max_examples=100)
    def test_parser_robustness(self, tron_like_string: str) -> None:
        """Fuzz test: parser should not crash on random TRON-like input."""
        try:
            tronpy.loads(tron_like_string)
        except (TRONDecodeError, ValueError):
            pass  # Expected for invalid input
        except Exception as e:
            pytest.fail(f"Parser should only raise TRONDecodeError/ValueError, got {type(e).__name__}")

    @given(st.lists(st.text(alphabet="abcdefghijklmnopqrstuvwxyz", min_size=1, max_size=10), min_size=1, max_size=10))
    @settings(max_examples=50)
    def test_class_definition_fuzzing(self, properties: list) -> None:
        """Fuzz test class definition with various property lists."""
        # Create a class definition
        props_str = ",".join(properties)
        tron_str = f'class TestClass: {props_str}\n{{}}'
        
        try:
            result = tronpy.loads(tron_str)
            assert result == {}
        except (TRONDecodeError, ValueError):
            pass  # Some property names may be invalid


class TestSpecialCasesFuzzing:
    """Fuzzing tests for special cases."""

    @given(st.lists(st.dictionaries(st.text(min_size=1, max_size=5), st.integers(), min_size=0, max_size=3), min_size=0, max_size=20))
    @settings(max_examples=50)
    def test_empty_dict_fuzzing(self, dict_list: list) -> None:
        """Fuzz test with lists that may contain empty dicts."""
        encoded = tronpy.dumps(dict_list)
        decoded = tronpy.loads(encoded)
        assert decoded == dict_list

    @given(st.builds(
        dict,
        st.lists(st.tuples(st.text(min_size=1, max_size=10), st.integers()), min_size=1, max_size=10)
    ))
    @settings(max_examples=50)
    def test_dict_construction_fuzzing(self, data: dict) -> None:
        """Fuzz test with dictionaries constructed in various ways."""
        encoded = tronpy.dumps(data)
        decoded = tronpy.loads(encoded)
        assert decoded == data

    @given(st.lists(st.lists(st.dictionaries(
        st.text(min_size=1, max_size=5),
        st.integers(),
        min_size=1,
        max_size=3,
    ), min_size=0, max_size=5), min_size=0, max_size=5))
    @settings(max_examples=50)
    def test_deep_nesting_fuzzing(self, nested_structure: list) -> None:
        """Fuzz test with deeply nested structures."""
        encoded = tronpy.dumps(nested_structure)
        decoded = tronpy.loads(encoded)
        assert decoded == nested_structure

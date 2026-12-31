"""
Testing extra function an utilities from the toml.py module
"""

import pytest
import comprehensiveconfig.toml


def test_escape_no_fail():
    """Test all chars (ensures no crashes)"""
    for i in range(128):
        _ = comprehensiveconfig.toml.escape("abc\t\n\r\f\x1b'\"" + chr(i))


def test_escape_w_known_cases():
    """Test with some known cases"""
    print(len(comprehensiveconfig.toml.escape("abc\t\x0c")))
    assert comprehensiveconfig.toml.escape("abc\t\x0c") == "abc\\t\\f"
    assert comprehensiveconfig.toml.escape('abc"\x1f') == 'abc\\"\\x1f'
    assert comprehensiveconfig.toml.escape("abc'\x7fabc") == "abc\\'\\x7fabc"
    assert comprehensiveconfig.toml.escape("abc\n\x03abc") == "abc\\n\\x03abc"
    assert comprehensiveconfig.toml.escape("abc\n\x1eabc") == "abc\\n\\x1eabc"
    assert comprehensiveconfig.toml.escape("abcabc") == "abcabc"

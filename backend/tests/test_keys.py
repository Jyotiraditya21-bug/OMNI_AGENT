def test_mask_key_standard():
    from keys import mask_key
    key = "gsk_1234567890abcdef"
    masked = mask_key(key)
    assert masked.startswith("gsk_")
    assert "1234567890abcdef" not in masked
    assert masked.endswith("••••••••")


def test_mask_key_empty():
    from keys import mask_key
    assert mask_key("") == ""
    assert mask_key(None) == ""


def test_mask_key_short():
    from keys import mask_key
    assert mask_key("abc") == "••••••••"
    assert mask_key("1234") == "••••••••"
    assert "abc" not in mask_key("abc")


def test_save_user_keys_strips_whitespace():
    import os
    import tempfile
    from unittest.mock import patch
    import keys

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_keys = os.path.join(tmpdir, "keys.json")
        with patch.object(keys, "KEYS_FILE", tmp_keys):
            keys.save_user_keys("user-1", "  gsk_abc123 \n", "\t tvly_xyz789  ")
            loaded = keys.get_user_keys("user-1")
            assert loaded == {"groq_key": "gsk_abc123", "tavily_key": "tvly_xyz789"}

            keys.save_user_keys("user-2", None, "   ")
            loaded_empty = keys.get_user_keys("user-2")
            assert loaded_empty == {"groq_key": "", "tavily_key": ""}


if __name__ == "__main__":
    test_mask_key_standard()
    test_mask_key_empty()
    test_mask_key_short()
    test_save_user_keys_strips_whitespace()
    print("All unit tests passed successfully.")

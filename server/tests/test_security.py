from app.security import generate_api_key, hash_key

def test_generated_key_has_prefix_and_matching_hash():
    raw, prefix, key_hash = generate_api_key()
    assert raw.startswith("pg_live_")
    assert raw.startswith(prefix)
    assert hash_key(raw) == key_hash
    assert len(key_hash) == 64
    
    
def test_keys_are_unique():
    assert generate_api_key()[0] != generate_api_key()[0]

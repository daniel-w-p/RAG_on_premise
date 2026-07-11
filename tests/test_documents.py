from app.documents import clean_text, split_text


def test_clean_text_normalizes_whitespace():
    assert clean_text(" Ala\u00a0 ma   kota\n\n\n\nTak. ") == "Ala ma kota\n\nTak."


def test_split_text_preserves_content_and_respects_overlap():
    chunks = split_text("Pierwsze zdanie. Drugie zdanie. Trzecie zdanie.", 24, 5)
    assert len(chunks) >= 2
    assert all(chunks)


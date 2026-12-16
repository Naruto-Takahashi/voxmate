from server import join_reply_parts


def test_japanese_sentences_join_without_space():
    assert join_reply_parts(["マスター。", "14時から会議です。"]) == "マスター。14時から会議です。"


def test_latin_sentences_keep_space():
    assert join_reply_parts(["OK.", "Next step."]) == "OK. Next step."


def test_empty_parts_are_skipped():
    assert join_reply_parts(["", " はい。 ", "  "]) == "はい。"

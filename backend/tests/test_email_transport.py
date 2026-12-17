from email_transport import build_email_message, html_to_text


def test_html_to_text_extracts_readable_content():
    assert html_to_text("<h1>Hello</h1><p>World <strong>today</strong></p>") == "Hello\n\nWorld \ntoday"


def test_message_contains_text_and_html_alternatives():
    message = build_email_message(
        to=["reader@example.com"],
        subject="WorldLoom update",
        html="<p>The Loom is moving.</p>",
        from_name="T!DEMarch Studios",
        from_email="updates@example.com",
        reply_to="press@example.com",
    )
    assert message["To"] == "reader@example.com"
    assert message["Reply-To"] == "press@example.com"
    assert message.get_content_type() == "multipart/alternative"
    parts = list(message.iter_parts())
    assert parts[0].get_content_type() == "text/plain"
    assert "The Loom is moving." in parts[0].get_content()
    assert parts[1].get_content_type() == "text/html"


def test_idempotency_key_produces_stable_message_id():
    args = {
        "to": ["reader@example.com"],
        "subject": "Hello",
        "html": "<p>Hello</p>",
        "from_name": "T!DEMarch Studios",
        "from_email": "updates@example.com",
        "idempotency_key": "welcome-123",
    }
    first = build_email_message(**args)
    second = build_email_message(**args)
    other = build_email_message(**{**args, "idempotency_key": "welcome-456"})
    assert first["Message-ID"] == second["Message-ID"]
    assert first["Message-ID"] != other["Message-ID"]

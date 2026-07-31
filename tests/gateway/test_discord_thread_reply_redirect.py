"""Focused tests for message-anchored Discord reply redirects."""

from gateway.discord_thread_routing import (
    clear_thread_redirects,
    consume_thread_redirect,
    get_thread_redirect,
    register_thread_redirect,
)


def setup_function():
    clear_thread_redirects()


def teardown_function():
    clear_thread_redirects()


def test_redirect_is_scoped_to_parent_channel_and_message():
    register_thread_redirect("parent-1", "message-1", "thread-1")

    assert get_thread_redirect("parent-1", "message-1") == "thread-1"
    assert get_thread_redirect("parent-2", "message-1") is None
    assert get_thread_redirect("parent-1", "message-2") is None


def test_redirect_remains_until_matching_consume():
    register_thread_redirect("parent-1", "message-1", "thread-1")

    assert get_thread_redirect("parent-1", "message-1") == "thread-1"
    assert consume_thread_redirect("parent-1", "message-1", "other-thread") is False
    assert get_thread_redirect("parent-1", "message-1") == "thread-1"
    assert consume_thread_redirect("parent-1", "message-1", "thread-1") is True
    assert get_thread_redirect("parent-1", "message-1") is None


def test_expired_redirect_is_not_returned(monkeypatch):
    import gateway.discord_thread_routing as routing

    now = [100.0]
    monkeypatch.setattr(routing.time, "monotonic", lambda: now[0])
    register_thread_redirect("parent-1", "message-1", "thread-1", ttl_seconds=30)

    now[0] = 131.0
    assert get_thread_redirect("parent-1", "message-1") is None


def test_blank_identifiers_are_rejected():
    assert register_thread_redirect("", "message-1", "thread-1") is False
    assert register_thread_redirect("parent-1", "", "thread-1") is False
    assert register_thread_redirect("parent-1", "message-1", "") is False
    assert get_thread_redirect("parent-1", "message-1") is None

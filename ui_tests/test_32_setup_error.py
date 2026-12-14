import pytest
from playwright.sync_api import APIRequestContext, Browser

from ui_tests.auth import create_login_state


@pytest.mark.offline
def test_failed_login_closes_temporary_context(browser: Browser, monkeypatch):
    previous_contexts = browser.contexts.copy()

    def unavailable(*args, **kwargs):
        assert len(browser.contexts) == len(previous_contexts) + 1
        raise TimeoutError("Login unavailable")

    monkeypatch.setattr(APIRequestContext, "post", unavailable)
    with pytest.raises(TimeoutError, match="Login unavailable"):
        create_login_state(browser)

    assert browser.contexts == previous_contexts

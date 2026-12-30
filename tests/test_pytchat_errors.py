import time

import httpx
import pytest

from thememasterchat import exceptions, util
from thememasterchat.core.pytchat import MAX_RETRY, PytchatCore

VID = "abcdefghijk"
UC = "UC" + "a" * 22


def test_first_error_is_kept_when_retries_are_exhausted(monkeypatch):
    """The secondary parser error must not overwrite RetryExceedMaxCount."""
    monkeypatch.setattr(util, "get_channelid", lambda client, video_id: UC)
    monkeypatch.setattr(time, "sleep", lambda seconds: None)

    class AlwaysFailingClient:
        def __init__(self):
            self.calls = 0

        def post(self, url, json=None):
            self.calls += 1
            raise httpx.ConnectError("connection refused")

    client = AlwaysFailingClient()
    chat = PytchatCore(VID, client=client, interruptable=False)

    chat.get()

    assert client.calls == MAX_RETRY + 1
    assert not chat.is_alive()
    with pytest.raises(exceptions.RetryExceedMaxCount):
        chat.raise_for_status()

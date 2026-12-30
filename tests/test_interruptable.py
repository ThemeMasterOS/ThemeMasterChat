import inspect
import signal
import threading
import time

import pytest

from thememasterchat import LiveChat, LiveChatAsync, util
from thememasterchat.core.pytchat import PytchatCore

VID = "abcdefghijk"
UC = "UC" + "a" * 22


def _construct(**kwargs):
    return PytchatCore(VID, client=object(), **kwargs)


def _in_thread(fn):
    outcome = {}

    def target():
        try:
            outcome["result"] = fn()
        except BaseException as exc:
            outcome["error"] = exc

    thread = threading.Thread(target=target)
    thread.start()
    thread.join()
    return outcome


@pytest.fixture
def quiet_setup(monkeypatch):
    monkeypatch.setattr(util, "get_channelid", lambda client, video_id: UC)
    monkeypatch.setattr(time, "sleep", lambda seconds: None)


@pytest.fixture
def default_sigint(monkeypatch):
    monkeypatch.setattr(
        signal, "getsignal", lambda signum: signal.default_int_handler)


def test_auto_constructs_from_background_thread(quiet_setup, monkeypatch):
    calls = []
    monkeypatch.setattr(signal, "signal", lambda *args: calls.append(args))

    outcome = _in_thread(lambda: _construct(interruptable="auto"))

    assert "error" not in outcome
    assert calls == []


def test_auto_on_main_thread_registers_handler(
        quiet_setup, default_sigint, monkeypatch):
    calls = []
    monkeypatch.setattr(
        signal, "signal", lambda sig, handler: calls.append((sig, handler)))

    chat = _construct(interruptable="auto")

    assert len(calls) == 1
    sig, handler = calls[0]
    assert sig == signal.SIGINT
    assert callable(handler)
    handler(sig, None)
    assert not chat.is_alive()


def test_auto_does_not_replace_existing_custom_handler(quiet_setup, monkeypatch):
    calls = []
    custom_handler = lambda signum, frame: None
    monkeypatch.setattr(signal, "getsignal", lambda signum: custom_handler)
    monkeypatch.setattr(signal, "signal", lambda *args: calls.append(args))

    chat = _construct(interruptable="auto")

    assert chat.is_alive()
    assert calls == []


def test_true_still_raises_off_main_thread(quiet_setup):
    outcome = _in_thread(lambda: _construct(interruptable=True))

    assert isinstance(outcome.get("error"), ValueError)


def test_false_never_registers(quiet_setup, monkeypatch):
    calls = []
    monkeypatch.setattr(signal, "signal", lambda *args: calls.append(args))

    _construct(interruptable=False)
    outcome = _in_thread(lambda: _construct(interruptable=False))

    assert "error" not in outcome
    assert calls == []


@pytest.mark.parametrize("value", ["Auto", "AUTO", None, 1, 0, "yes"])
def test_invalid_interruptable_raises(value):
    with pytest.raises(ValueError):
        _construct(interruptable=value)


def test_auto_tolerates_signal_value_error(
        quiet_setup, default_sigint, monkeypatch):
    def unavailable(sig, handler):
        raise ValueError("signals unavailable here")

    monkeypatch.setattr(signal, "signal", unavailable)

    chat = _construct(interruptable="auto")

    assert chat.is_alive()


@pytest.mark.parametrize("cls", [PytchatCore, LiveChat, LiveChatAsync])
def test_interruptable_defaults_to_auto(cls):
    assert inspect.signature(cls).parameters["interruptable"].default == "auto"

"""SIGINT handler registration shared by the chat cores."""

import signal
import threading
from typing import Callable, Literal, Union

Interruptable = Union[bool, Literal["auto"]]


def validate_interruptable(value: object) -> Interruptable:
    """Return ``value`` if it is ``True``, ``False`` or ``"auto"``.

    Booleans are checked by identity on purpose: ``1`` and ``0`` are not
    accepted as ``True``/``False``.
    """
    if value is True or value is False:
        return value
    if isinstance(value, str) and value == "auto":
        return value
    raise ValueError(
        f'interruptable must be True, False, or "auto", got {value!r}')


def register_sigint_handler(interruptable: Interruptable,
                            handler: Callable[..., object],
                            logger=None) -> None:
    """Install ``handler`` for SIGINT according to ``interruptable``.

    ``False``: never install.
    ``True``: always attempt installation; ``ValueError`` propagates
    (previous behaviour).
    ``"auto"``: install only on the main thread and only when no custom
    SIGINT handler is already installed; treat ``ValueError`` as non-fatal.
    """
    if interruptable is False:
        return

    if interruptable == "auto":
        if threading.current_thread() is not threading.main_thread():
            if logger is not None:
                logger.debug(
                    'interruptable="auto": not in the main thread; '
                    "SIGINT handler not installed.")
            return
        if signal.getsignal(signal.SIGINT) is not signal.default_int_handler:
            if logger is not None:
                logger.debug(
                    'interruptable="auto": a custom SIGINT handler is '
                    "already installed; leaving it untouched.")
            return

    try:
        signal.signal(signal.SIGINT, handler)
    except ValueError as exc:
        if interruptable is True:
            raise
        if logger is not None:
            logger.debug(
                f'interruptable="auto": SIGINT handler not installed: {exc}')

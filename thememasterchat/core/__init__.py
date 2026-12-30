from .pytchat import PytchatCore
from .. util import extract_video_id


def create(video_id: str, **kwargs) -> PytchatCore:
    """Create a :class:`PytchatCore`.

    Keyword arguments are forwarded to :class:`PytchatCore`; notably
    ``interruptable`` defaults to ``"auto"``.
    """
    _vid = extract_video_id(video_id)
    return PytchatCore(_vid, **kwargs)

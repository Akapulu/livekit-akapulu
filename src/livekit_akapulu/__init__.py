"""LiveKit Agents plugin for an Akapulu avatar."""

from livekit_akapulu.avatar import AvatarSession
from livekit_akapulu.call import (
    LIVEKIT_AVATAR_IDENTITY,
    LIVEKIT_AVATAR_NAME,
    LIVEKIT_BROWSER_IDENTITY,
    LIVEKIT_BROWSER_NAME,
    SAMPLE_RATE,
    create_akapulu_livekit_call,
    mint_avatar_token,
    mint_participant_token,
    post_akapulu_livekit_session,
)

__all__ = [
    "AvatarSession",
    "LIVEKIT_AVATAR_IDENTITY",
    "LIVEKIT_AVATAR_NAME",
    "LIVEKIT_BROWSER_IDENTITY",
    "LIVEKIT_BROWSER_NAME",
    "SAMPLE_RATE",
    "create_akapulu_livekit_call",
    "mint_avatar_token",
    "mint_participant_token",
    "post_akapulu_livekit_session",
]
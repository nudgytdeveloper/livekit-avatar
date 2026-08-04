"""Provider-agnostic avatar layer for the Nudgyt simulation product.

Application code imports from here and never from a vendor SDK.

    from nudgyt_avatar import AvatarSessionConfig, start_avatar

    started = await start_avatar(
        AvatarSessionConfig(avatar_id="...", display_name="Coach"),
        agent_session,
        ctx.room,
    )
"""

from . import providers  # noqa: F401  -- registers the built-in adapters
from .base import AvatarProvider
from .registry import (
    assign_tenant,
    available,
    get,
    register,
    resolve,
    resolve_chain,
    resolve_id,
)
from .session import attach_metrics, start_avatar
from .types import (
    AvatarCapabilities,
    AvatarError,
    AvatarSessionConfig,
    AvatarStartError,
    CapabilityError,
    IntegrationMode,
    MissingCredentials,
    ProviderNotRegistered,
    StartedAvatar,
)

__all__ = [
    "AvatarCapabilities",
    "AvatarError",
    "AvatarProvider",
    "AvatarSessionConfig",
    "AvatarStartError",
    "CapabilityError",
    "IntegrationMode",
    "MissingCredentials",
    "ProviderNotRegistered",
    "StartedAvatar",
    "assign_tenant",
    "attach_metrics",
    "available",
    "get",
    "register",
    "resolve",
    "resolve_chain",
    "resolve_id",
    "start_avatar",
]

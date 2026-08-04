"""Provider-agnostic types for the Nudgyt avatar abstraction layer.

Nothing in this module imports a vendor SDK. Application code should be able to
depend on this module alone and never see `livekit.plugins.anam` or
`livekit.plugins.tavus`.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class IntegrationMode(str, Enum):
    """How the conversation loop is split between us and the vendor.

    Only AUDIO_PASSTHROUGH is reachable through LiveKit avatar plugins. See
    addendum §3 Q2 — PROVIDER_MANAGED is defined here so capability checks can
    reject it with a clear message rather than failing deep in a vendor call.
    """

    AUDIO_PASSTHROUGH = "audio_passthrough"
    PROVIDER_MANAGED = "provider_managed"


@dataclass(frozen=True)
class AvatarCapabilities:
    """What a provider can actually do.

    Declared per adapter. Checked before any vendor call (FR-14). Add a field
    here when a real capability difference bites us -- not speculatively.
    """

    audio_passthrough: bool = True
    provider_managed_llm: bool = False
    custom_avatar_upload: bool = False
    configurable_resolution: bool = False
    expressive_style: bool = False
    #: Provider needs a persona/replica prepared out of band before first use.
    requires_prepared_persona: bool = False
    node_sdk: bool = False

    def supports_mode(self, mode: IntegrationMode) -> bool:
        if mode is IntegrationMode.AUDIO_PASSTHROUGH:
            return self.audio_passthrough
        return self.provider_managed_llm


@dataclass
class AvatarSessionConfig:
    """Normalized session config. No vendor types (FR-6)."""

    #: Vendor-side avatar identifier. Anam avatarId, Tavus replica_id.
    avatar_id: str

    #: Display name for the avatar. Surfaced to the vendor where supported and
    #: used to derive the room participant name.
    display_name: str = "Avatar"

    mode: IntegrationMode = IntegrationMode.AUDIO_PASSTHROUGH

    #: Output resolution. Both or neither -- providers reject partial pairs.
    video_width: int | None = None
    video_height: int | None = None

    #: How long to wait for the avatar worker to join and publish video.
    join_timeout_s: float = 20.0

    #: Baseline expressive style, where the provider supports it.
    style_preset: str | None = None
    expressivity: float | None = None

    #: Typed escape hatch for vendor-specific fields (FR-6). Keys are namespaced
    #: by provider id, so one config can carry options for a fallback chain.
    #: e.g. {"tavus": {"persona_id": "p123"}, "anam": {"avatarModel": "cara-4"}}
    provider_options: dict[str, dict[str, Any]] = field(default_factory=dict)

    #: Free-form tags attached to metrics and logs (tenant, scenario, ab arm).
    labels: dict[str, str] = field(default_factory=dict)

    def options_for(self, provider_id: str) -> dict[str, Any]:
        return dict(self.provider_options.get(provider_id, {}))

    def participant_name(self, provider_id: str) -> str:
        return f"{provider_id}-avatar"


@dataclass
class StartedAvatar:
    """Handle returned once an avatar worker is live in the room."""

    provider_id: str
    #: The vendor's own AvatarSession object. Deliberately untyped -- callers
    #: outside the adapter layer should not touch this.
    handle: Any
    join_latency_ms: float | None = None
    degraded: bool = False

    @classmethod
    def degraded_audio_only(cls) -> StartedAvatar:
        """No avatar. The session continues as voice-only (FR-15)."""
        return cls(provider_id="none", handle=None, degraded=True)


class AvatarError(Exception):
    """Base for everything this layer raises."""


class ProviderNotRegistered(AvatarError):
    pass


class CapabilityError(AvatarError):
    """Requested config is not supported by the selected provider (FR-14)."""


class MissingCredentials(AvatarError):
    """Required env vars for the provider are absent (FR-13)."""


class AvatarStartError(AvatarError):
    """Provider failed to establish a session in time."""

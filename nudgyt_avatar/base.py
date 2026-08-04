"""The AvatarProvider interface (revised FR-5).

Deliberately thin. LiveKit's AgentSession already owns audio routing,
interruption, the event stream, and teardown -- uniformly across every avatar
plugin. Re-abstracting those would add indirection with no benefit.

An adapter does three things:
  1. declare capabilities
  2. translate AvatarSessionConfig into vendor constructor arguments
  3. start the vendor session and wait for the worker to join
"""

from __future__ import annotations

import logging
import os
import time
from abc import ABC, abstractmethod
from typing import Any, ClassVar

from .types import (
    AvatarCapabilities,
    AvatarSessionConfig,
    AvatarStartError,
    CapabilityError,
    MissingCredentials,
    StartedAvatar,
)

logger = logging.getLogger(__name__)


class AvatarProvider(ABC):
    """Base class for every avatar vendor adapter.

    To add a provider (FR-12): subclass this, set the three class vars,
    implement `_build`, and register it. Nothing else in the codebase changes.
    """

    #: Stable config key. Matches the AVATAR_PROVIDER value.
    id: ClassVar[str]

    capabilities: ClassVar[AvatarCapabilities]

    #: Env vars that must be present. Checked before any network call (FR-13).
    required_env: ClassVar[tuple[str, ...]] = ()

    # ---- subclass contract -------------------------------------------------

    @abstractmethod
    def _build(self, config: AvatarSessionConfig) -> Any:
        """Construct the vendor's AvatarSession from normalized config.

        This is the only place vendor types are allowed to appear.
        """

    # ---- shared behaviour --------------------------------------------------

    def validate(self, config: AvatarSessionConfig) -> None:
        """Fail fast, before touching the vendor (FR-14).

        Raises CapabilityError or MissingCredentials with a message that names
        the provider and the specific mismatch.
        """
        missing = [k for k in self.required_env if not os.environ.get(k)]
        if missing:
            raise MissingCredentials(
                f"provider '{self.id}' requires {', '.join(missing)}"
            )

        if not self.capabilities.supports_mode(config.mode):
            raise CapabilityError(
                f"provider '{self.id}' does not support mode "
                f"'{config.mode.value}'"
            )

        has_width = config.video_width is not None
        has_height = config.video_height is not None
        if has_width != has_height:
            raise CapabilityError(
                "video_width and video_height must be set together or not at all"
            )
        if has_width and not self.capabilities.configurable_resolution:
            raise CapabilityError(
                f"provider '{self.id}' does not support configurable resolution"
            )

        wants_style = config.style_preset is not None or config.expressivity is not None
        if wants_style and not self.capabilities.expressive_style:
            raise CapabilityError(
                f"provider '{self.id}' does not support expressive style controls"
            )

    async def start(
        self,
        config: AvatarSessionConfig,
        agent_session: Any,
        room: Any,
    ) -> StartedAvatar:
        """Validate, construct, start, and wait for the worker to join.

        Returns once the avatar participant has published its video track, so
        the caller can start the agent session without a silent-video gap.
        """
        self.validate(config)

        avatar = self._build(config)
        started = time.perf_counter()

        try:
            await avatar.start(agent_session, room=room)
            # Available on LiveKit avatar sessions from 1.5. Guarded because
            # not every third-party plugin has caught up.
            wait_for_join = getattr(avatar, "wait_for_join", None)
            if wait_for_join is not None:
                await wait_for_join(timeout=config.join_timeout_s)
        except Exception as exc:  # noqa: BLE001 - normalized on purpose (NFR-3)
            raise AvatarStartError(
                f"provider '{self.id}' failed to start: {exc}"
            ) from exc

        join_latency_ms = (time.perf_counter() - started) * 1000
        logger.info(
            "avatar started",
            extra={
                "provider": self.id,
                "join_latency_ms": round(join_latency_ms, 1),
                "mode": config.mode.value,
                **config.labels,
            },
        )

        return StartedAvatar(
            provider_id=self.id,
            handle=avatar,
            join_latency_ms=join_latency_ms,
        )

"""Session start with fallback and degraded mode (FR-15, FR-16, NFR-3).

LiveKit's FallbackAdapter covers STT, LLM, and TTS -- but not avatars. This is
the piece we have to supply ourselves.

Policy: try each provider in the chain in order. If all fail, return a degraded
handle rather than raising, so the simulation continues as voice-only instead of
dropping the learner out of the session. A training exercise without a face is
degraded; a training exercise that crashes is lost work.
"""

from __future__ import annotations

import logging
from typing import Any, Sequence

from .base import AvatarProvider
from .registry import resolve_chain
from .types import AvatarError, AvatarSessionConfig, StartedAvatar

logger = logging.getLogger(__name__)


async def start_avatar(
    config: AvatarSessionConfig,
    agent_session: Any,
    room: Any,
    *,
    session_override: str | None = None,
    tenant_id: str | None = None,
    chain: Sequence[AvatarProvider] | None = None,
    allow_degraded: bool = True,
) -> StartedAvatar:
    """Start an avatar, falling back through the chain then to audio-only.

    `session_override` is the A/B testing hook -- pass a provider id to pin a
    single session to a specific vendor without touching config.
    """
    providers = list(
        chain
        if chain is not None
        else resolve_chain(session_override=session_override, tenant_id=tenant_id)
    )

    failures: list[str] = []

    for provider in providers:
        try:
            return await provider.start(config, agent_session, room)
        except AvatarError as exc:
            failures.append(f"{provider.id}: {exc}")
            logger.warning(
                "avatar provider failed, trying next",
                extra={"provider": provider.id, "error": str(exc), **config.labels},
            )

    if not allow_degraded:
        raise AvatarError("all avatar providers failed: " + "; ".join(failures))

    logger.error(
        "all avatar providers failed, continuing audio-only",
        extra={"failures": failures, **config.labels},
    )
    return StartedAvatar.degraded_audio_only()


def attach_metrics(started: StartedAvatar, config: AvatarSessionConfig) -> None:
    """Tag LiveKit's built-in AvatarMetrics with provider and labels (NFR-2).

    LiveKit emits join latency and playback latency automatically for every
    avatar plugin. All we add is the provider id and our own labels, so sessions
    are comparable side by side without per-plugin instrumentation.
    """
    if started.degraded or started.handle is None:
        return

    on = getattr(started.handle, "on", None)
    if on is None:  # mock, or a plugin without the event emitter
        return

    def _forward(metrics: Any) -> None:
        logger.info(
            "avatar_metrics",
            extra={
                "provider": started.provider_id,
                "metrics": metrics,
                **config.labels,
            },
        )

    on("metrics_collected", _forward)

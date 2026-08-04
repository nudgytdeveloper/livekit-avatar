"""Mock adapter -- no vendor SDK, no network (NFR-4, AC-2).

Doubles as the proof of AC-2: this file plus one import line is the entire cost
of adding a provider. Also useful for local frontend work without burning
per-minute avatar credits.

Set AVATAR_PROVIDER=mock to use it.
"""

from __future__ import annotations

import asyncio
from typing import Any

from ..base import AvatarProvider
from ..registry import register
from ..types import AvatarCapabilities, AvatarSessionConfig


class _MockAvatarSession:
    """Stands in for a vendor AvatarSession. Records calls for assertions."""

    def __init__(self, *, participant_name: str, join_delay_s: float = 0.0):
        self.participant_name = participant_name
        self.join_delay_s = join_delay_s
        self.started = False
        self.joined = False
        self.fail_on_start = False

    async def start(self, agent_session: Any, room: Any) -> None:
        if self.fail_on_start:
            raise RuntimeError("mock: simulated start failure")
        self.started = True

    async def wait_for_join(self, timeout: float | None = None) -> None:
        if self.join_delay_s:
            await asyncio.wait_for(asyncio.sleep(self.join_delay_s), timeout)
        self.joined = True


@register
class MockProvider(AvatarProvider):
    id = "mock"

    capabilities = AvatarCapabilities(
        audio_passthrough=True,
        provider_managed_llm=False,
        custom_avatar_upload=False,
        configurable_resolution=True,
        expressive_style=True,
        requires_prepared_persona=False,
        node_sdk=False,
    )

    required_env = ()

    def _build(self, config: AvatarSessionConfig) -> Any:
        extra = config.options_for(self.id)
        session = _MockAvatarSession(
            participant_name=config.participant_name(self.id),
            join_delay_s=float(extra.get("join_delay_s", 0.0)),
        )
        session.fail_on_start = bool(extra.get("fail_on_start", False))
        return session

"""Tavus adapter.

Vendor API verified against LiveKit Agents 1.5 docs, 2026-08-04.

Setup dependency (see addendum R2): the persona referenced by `persona_id` must
be created through the Tavus API with `pipeline_mode: "echo"` and a transport
layer of `transport_type: "livekit"`. Without those two settings the avatar will
not work with LiveKit Agents. Because `pipeline_mode: echo` puts Tavus in
render-only mode, there is no dual-room topology on this path -- that only
applies to the Pipecat/Daily integration.

    curl -X POST https://tavusapi.com/v2/personas \
      -H "Content-Type: application/json" \
      -H "x-api-key: $TAVUS_API_KEY" \
      -d '{"persona_name": "nudgyt-sim",
           "pipeline_mode": "echo",
           "layers": {"transport": {"transport_type": "livekit"}}}'
"""

from __future__ import annotations

from typing import Any

from ..base import AvatarProvider
from ..registry import register
from ..types import AvatarCapabilities, AvatarSessionConfig, CapabilityError


@register
class TavusProvider(AvatarProvider):
    id = "tavus"

    capabilities = AvatarCapabilities(
        audio_passthrough=True,
        provider_managed_llm=False,  # echo mode by requirement
        custom_avatar_upload=True,  # replica training, out of band
        configurable_resolution=False,
        expressive_style=False,
        requires_prepared_persona=True,
        node_sdk=True,
    )

    required_env = ("TAVUS_API_KEY",)

    def validate(self, config: AvatarSessionConfig) -> None:
        super().validate(config)
        if not config.options_for(self.id).get("persona_id"):
            raise CapabilityError(
                "tavus requires provider_options['tavus']['persona_id'], "
                "pointing at a persona created with pipeline_mode='echo' and "
                "transport_type='livekit' (see module docstring)"
            )

    def _build(self, config: AvatarSessionConfig) -> Any:
        from livekit.plugins import tavus

        extra = config.options_for(self.id)
        persona_id = extra.pop("persona_id")

        return tavus.AvatarSession(
            replica_id=config.avatar_id,
            persona_id=persona_id,
            avatar_participant_name=config.participant_name(self.id),
            **extra,
        )

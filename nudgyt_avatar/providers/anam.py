"""Anam adapter.

Vendor API verified against LiveKit Agents 1.5 docs, 2026-08-04.
Pin the plugin version exactly (NFR-6) -- do not float.
"""

from __future__ import annotations

from typing import Any

from ..base import AvatarProvider
from ..registry import register
from ..types import AvatarCapabilities, AvatarSessionConfig


@register
class AnamProvider(AvatarProvider):
    id = "anam"

    capabilities = AvatarCapabilities(
        audio_passthrough=True,
        provider_managed_llm=False,  # not reachable via the LiveKit plugin
        custom_avatar_upload=True,  # via Anam Lab, out of band
        configurable_resolution=True,  # session_options video_width/height
        expressive_style=True,  # director notes, cara-4 only
        requires_prepared_persona=False,
        node_sdk=True,
    )

    required_env = ("ANAM_API_KEY",)

    def _build(self, config: AvatarSessionConfig) -> Any:
        from livekit.plugins import anam

        extra = config.options_for(self.id)
        avatar_model = extra.pop("avatarModel", None)

        persona_kwargs: dict[str, Any] = {
            "name": config.display_name,
            "avatarId": config.avatar_id,
        }
        if avatar_model:
            persona_kwargs["avatarModel"] = avatar_model

        # Director notes require the cara-4 model. Silently skipping would make
        # an unstyled avatar look like a config bug, so surface it instead.
        if config.style_preset is not None or config.expressivity is not None:
            if avatar_model != "cara-4":
                raise ValueError(
                    "anam: style_preset/expressivity require "
                    "provider_options['anam']['avatarModel'] == 'cara-4'"
                )
            note_kwargs: dict[str, Any] = {}
            if config.style_preset is not None:
                note_kwargs["presetStyle"] = config.style_preset
            if config.expressivity is not None:
                note_kwargs["expressivity"] = config.expressivity
            persona_kwargs["directorNotes"] = anam.DirectorNotes(**note_kwargs)

        persona_kwargs.update(extra)

        kwargs: dict[str, Any] = {
            "persona_config": anam.PersonaConfig(**persona_kwargs),
            "avatar_participant_name": config.participant_name(self.id),
        }

        if config.video_width is not None:
            kwargs["session_options"] = anam.SessionOptions(
                video_width=config.video_width,
                video_height=config.video_height,
            )

        return anam.AvatarSession(**kwargs)

"""Normalizing LiveKit's avatar metrics into flat log fields.

Two gotchas this module absorbs, both verified against livekit-agents 1.6.8:

1. `AvatarMetrics` is NOT re-exported from `livekit.agents.metrics`. It only
   exists at `livekit.agents.metrics.base.AvatarMetrics`.
2. The same metric is emitted twice, in two different shapes. The avatar session
   emits a bare `AvatarMetrics`; the agent session emits it wrapped in a
   `MetricsCollectedEvent`. `unwrap_metrics` accepts either.

There is also no `join_latency` field. Join latency is derived:
`avatar_joined_time - session_started_time`.
"""

from __future__ import annotations

from typing import Any

#: Import from `.base` -- see gotcha 1 above.
from livekit.agents.metrics.base import AvatarMetrics


def unwrap_metrics(event: Any) -> Any:
    """Return the metrics object from either emission shape."""
    return getattr(event, "metrics", event)


def avatar_metrics_fields(event: Any) -> dict[str, Any] | None:
    """Flatten an avatar metrics emission into log-ready fields.

    Returns None for non-avatar metrics, so a single `metrics_collected`
    handler can filter on it.
    """
    metrics = unwrap_metrics(event)
    if not isinstance(metrics, AvatarMetrics):
        return None

    fields: dict[str, Any] = {}

    # Only present on the join emission.
    started = metrics.session_started_time
    joined = metrics.avatar_joined_time
    if started is not None and joined is not None:
        fields["join_latency_ms"] = round((joined - started) * 1000, 1)

    # Only meaningful on the per-utterance emission.
    if metrics.playback_latency:
        fields["playback_latency_ms"] = round(metrics.playback_latency * 1000, 1)

    metadata = getattr(metrics, "metadata", None)
    if metadata is not None:
        fields["model_provider"] = getattr(metadata, "model_provider", None)

    return fields

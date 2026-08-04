# Task 570 — Provider-Agnostic Avatar Integration (Nudgyt)

## What this is

Scaffolding for making avatar vendors (Anam, Tavus, and others) swappable via
config in the Nudgyt simulation product, using LiveKit Agents 1.5.

Read `docs/spec-addendum-v1.1.md` first. It supersedes the original Notion spec
in several places — most importantly, LiveKit already provides most of the
abstraction the original spec proposed building, so the scope is much smaller
than the spec suggests.

## Decisions already made (do not re-litigate)

- **LiveKit Agents only.** Pipecat is out of scope. See ADR-001 in the addendum.
- **Audio-passthrough only.** Provider-managed mode is unreachable through
  LiveKit avatar plugins. The original FR-4 is deleted.
- **Thin adapters.** Adapters declare capabilities, translate config into vendor
  constructor args, and start the session. They do NOT handle audio frames,
  interruption, events, or teardown — LiveKit owns all of that uniformly.
- **Raw RTC only.** The vendor widget/iframe path is out of scope.

## Verified vendor APIs (as of 2026-08-04)

```python
# Anam
anam.AvatarSession(
    persona_config=anam.PersonaConfig(name=..., avatarId=..., avatarModel="cara-4"),
    session_options=anam.SessionOptions(video_width=..., video_height=...),
    avatar_participant_name=...,
)

# Tavus — persona MUST be created with pipeline_mode="echo" and
# layers.transport.transport_type="livekit"
tavus.AvatarSession(replica_id=..., persona_id=..., avatar_participant_name=...)

# Both, identically:
await avatar.start(agent_session, room=room)
await avatar.wait_for_join(timeout=...)
```

LiveKit Agents 1.5 uses the `AgentServer` + `@server.rtc_session()` entry point.
Older `WorkerOptions` / `cli.run_app` examples are out of date.

## Layout

```
docs/          Reference documents. Read-only context, not code.
nudgyt_avatar/ The package. This is the deliverable.
agent_example.py  Reference usage. Shows app code with zero vendor imports.
tests/         Runs with no network and no vendor SDK.
```

## Constraints

- No vendor SDK import anywhere outside `nudgyt_avatar/providers/`. If app code
  needs to import `livekit.plugins.anam`, the abstraction has failed.
- Vendor plugin versions are pinned exactly, never floated.
- Tests must pass without network access or vendor credentials.
- Latency is the hard constraint: the abstraction layer itself must add under
  100ms. Measure with LiveKit's built-in `AvatarMetrics`, don't assume.

## Open question that gates everything

Where does the current production Anam integration live? If it is client-side
(Anam browser SDK / Agent API), the real work is relocating STT/LLM/TTS and
turn-taking into a server-side agent process — a much bigger job than the
adapter layer. Establish this before estimating anything.

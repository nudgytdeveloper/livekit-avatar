# Task 570 — Provider-Agnostic Avatar Integration

Deliverables for Notion task 570 (Livekit/Pipecat Integration for Avatar Builds).

| File | What it is |
|---|---|
| `01-spec-addendum-v1.1.md` | Docs verification, ADR-001 (framework choice), resolved open questions, requirement-by-requirement disposition |
| `02-plan-to-11-aug.md` | Day-by-day plan, cut order, dependencies |
| `nudgyt_avatar/` | Reference implementation of the revised FR-5 |
| `agent_example.py` | AC-1 proof — no vendor imports in application code |
| `tests/test_avatar_layer.py` | AC-2 and AC-3 coverage, no network required |

## Quick start

```bash
uv add "livekit-agents[anam,tavus]~=1.5"
python -m pytest tests/ -v

AVATAR_PROVIDER=mock  python agent_example.py    # no credits burned
AVATAR_PROVIDER=anam  python agent_example.py
AVATAR_PROVIDER=tavus python agent_example.py
```

## Layout

```
nudgyt_avatar/
  types.py          normalized config, capabilities, errors (no vendor types)
  base.py           AvatarProvider ABC: validate + start
  registry.py       registration and scoped resolution (session > tenant > env > global)
  session.py        fallback chain and degraded audio-only mode
  providers/
    anam.py         PersonaConfig, director notes, session options
    tavus.py        replica_id + persona_id, echo-mode persona requirement
    mock.py         no SDK, no network -- CI and AC-2 proof
```

## Adding a provider

Subclass `AvatarProvider`, set `id` / `capabilities` / `required_env`, implement
`_build`, add one import to `providers/__init__.py`. Nothing else changes.

## Env vars

| Var | Purpose |
|---|---|
| `AVATAR_PROVIDER` | Environment default (`anam`, `tavus`, `mock`) |
| `AVATAR_FALLBACK_PROVIDERS` | Comma-separated fallback chain |
| `AVATAR_ID` | Anam `avatarId` or Tavus `replica_id` |
| `ANAM_API_KEY` / `TAVUS_API_KEY` | Vendor credentials |
| `TAVUS_PERSONA_ID` | Persona with `pipeline_mode: echo`, `transport_type: livekit` |

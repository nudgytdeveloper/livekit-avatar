# Changelog

## 2026-08-04

### Added
- `phase0_anam_agent.py` — minimal LiveKit Agents project running a single Anam avatar directly, no abstraction layer
- `constants/avatar.py` — env var names, event names, and pipeline/avatar defaults
- `utils/metrics.py` — normalizes LiveKit `AvatarMetrics` into flat log fields and derives join latency
- `pyproject.toml` — uv-managed project, Python 3.12, pytest config with `pythonpath` and `asyncio_mode`

### Changed
- Pinned `livekit-agents[anam,tavus]` exactly to `1.6.8` in `requirements.txt` and `pyproject.toml`; `~=1.5` was floating

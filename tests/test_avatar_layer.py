"""Tests for the avatar abstraction layer. No vendor SDK, no network (NFR-4).

Run: python -m pytest tests/ -v
"""

from __future__ import annotations

import asyncio

import pytest

from nudgyt_avatar import (
    AvatarCapabilities,
    AvatarProvider,
    AvatarSessionConfig,
    CapabilityError,
    IntegrationMode,
    MissingCredentials,
    ProviderNotRegistered,
    available,
    get,
    register,
    resolve_id,
    start_avatar,
)


def cfg(**kwargs) -> AvatarSessionConfig:
    kwargs.setdefault("avatar_id", "test-avatar")
    return AvatarSessionConfig(**kwargs)


# --- registry -------------------------------------------------------------


def test_builtin_providers_registered():
    assert {"anam", "tavus", "mock"} <= set(available())


def test_unknown_provider_names_the_alternatives():
    with pytest.raises(ProviderNotRegistered) as exc:
        get("heygen")
    assert "anam" in str(exc.value)


def test_resolution_precedence(monkeypatch):
    monkeypatch.setenv("AVATAR_PROVIDER", "mock")
    assert resolve_id() == "mock"
    # session override wins over environment
    assert resolve_id(session_override="tavus") == "tavus"


def test_env_default_falls_back_to_global(monkeypatch):
    monkeypatch.delenv("AVATAR_PROVIDER", raising=False)
    assert resolve_id() == "anam"


# --- capability negotiation (FR-14) ---------------------------------------


def test_provider_managed_mode_rejected_before_vendor_call():
    with pytest.raises(CapabilityError, match="provider_managed"):
        get("anam").validate(cfg(mode=IntegrationMode.PROVIDER_MANAGED))


def test_missing_credentials_detected(monkeypatch):
    monkeypatch.delenv("ANAM_API_KEY", raising=False)
    with pytest.raises(MissingCredentials, match="ANAM_API_KEY"):
        get("anam").validate(cfg())


def test_tavus_requires_persona_id(monkeypatch):
    monkeypatch.setenv("TAVUS_API_KEY", "sk-test")
    with pytest.raises(CapabilityError, match="persona_id"):
        get("tavus").validate(cfg())

    # supplied -> passes
    get("tavus").validate(cfg(provider_options={"tavus": {"persona_id": "p1"}}))


def test_resolution_rejected_where_unsupported(monkeypatch):
    monkeypatch.setenv("TAVUS_API_KEY", "sk-test")
    with pytest.raises(CapabilityError, match="resolution"):
        get("tavus").validate(
            cfg(
                video_width=512,
                video_height=512,
                provider_options={"tavus": {"persona_id": "p1"}},
            )
        )


def test_partial_resolution_pair_rejected():
    with pytest.raises(CapabilityError, match="together"):
        get("mock").validate(cfg(video_width=512))


# --- AC-2: adding a provider touches nothing else -------------------------


def test_third_party_provider_needs_only_a_class():
    @register
    class DummyProvider(AvatarProvider):
        id = "dummy-ac2"
        capabilities = AvatarCapabilities()
        required_env = ()

        def _build(self, config):
            from nudgyt_avatar.providers.mock import _MockAvatarSession

            return _MockAvatarSession(participant_name="dummy")

    assert "dummy-ac2" in available()
    assert resolve_id(session_override="dummy-ac2") == "dummy-ac2"


# --- AC-3: failure surfaces and falls back --------------------------------


def test_fallback_chain_then_degraded():
    async def scenario():
        failing = cfg(provider_options={"mock": {"fail_on_start": True}})
        started = await start_avatar(
            failing, agent_session=None, room=None, chain=[get("mock")]
        )
        assert started.degraded is True
        assert started.provider_id == "none"

    asyncio.run(scenario())


def test_healthy_provider_starts_and_reports_latency():
    async def scenario():
        started = await start_avatar(
            cfg(), agent_session=None, room=None, chain=[get("mock")]
        )
        assert started.degraded is False
        assert started.provider_id == "mock"
        assert started.join_latency_ms is not None
        assert started.handle.started and started.handle.joined

    asyncio.run(scenario())


def test_chain_falls_through_to_second_provider():
    """Primary fails, secondary takes over -- no degraded mode."""

    @register
    class BackupProvider(AvatarProvider):
        id = "backup-test"
        capabilities = AvatarCapabilities()
        required_env = ()

        def _build(self, config):
            from nudgyt_avatar.providers.mock import _MockAvatarSession

            return _MockAvatarSession(participant_name="backup")

    async def scenario():
        # `fail_on_start` is namespaced to "mock", so only the primary reads it
        config = cfg(provider_options={"mock": {"fail_on_start": True}})

        started = await start_avatar(
            config, None, None, chain=[get("mock"), get("backup-test")]
        )
        assert started.degraded is False
        assert started.provider_id == "backup-test"

    asyncio.run(scenario())

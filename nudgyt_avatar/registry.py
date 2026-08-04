"""Provider registry and scoped resolution (FR-10, FR-11).

Resolution precedence, highest first:
    1. explicit per-session override   -- A/B testing, bake-offs
    2. per-tenant assignment           -- customer-specific vendor
    3. per-environment default         -- AVATAR_PROVIDER env var
    4. global default                  -- module constant

Adding a provider never requires editing this file beyond one import in
providers/__init__.py.
"""

from __future__ import annotations

import os
from typing import Iterable

from .base import AvatarProvider
from .types import ProviderNotRegistered

GLOBAL_DEFAULT = "anam"

_REGISTRY: dict[str, type[AvatarProvider]] = {}

#: Tenant -> provider id. Backed by a config store in production; a dict here
#: keeps the reference implementation dependency-free.
_TENANT_ASSIGNMENTS: dict[str, str] = {}


def register(provider_cls: type[AvatarProvider]) -> type[AvatarProvider]:
    """Register an adapter. Usable as a decorator."""
    provider_id = getattr(provider_cls, "id", None)
    if not provider_id:
        raise ValueError(f"{provider_cls.__name__} must define a class-level `id`")
    if provider_id in _REGISTRY and _REGISTRY[provider_id] is not provider_cls:
        raise ValueError(f"provider id '{provider_id}' is already registered")
    _REGISTRY[provider_id] = provider_cls
    return provider_cls


def available() -> list[str]:
    return sorted(_REGISTRY)


def get(provider_id: str) -> AvatarProvider:
    """Instantiate a registered adapter by id."""
    try:
        return _REGISTRY[provider_id]()
    except KeyError:
        raise ProviderNotRegistered(
            f"unknown avatar provider '{provider_id}'. "
            f"registered: {', '.join(available()) or '<none>'}"
        ) from None


def assign_tenant(tenant_id: str, provider_id: str) -> None:
    if provider_id not in _REGISTRY:
        raise ProviderNotRegistered(f"unknown avatar provider '{provider_id}'")
    _TENANT_ASSIGNMENTS[tenant_id] = provider_id


def resolve_id(
    *,
    session_override: str | None = None,
    tenant_id: str | None = None,
) -> str:
    """Resolve which provider id applies, without instantiating it."""
    if session_override:
        return session_override
    if tenant_id and tenant_id in _TENANT_ASSIGNMENTS:
        return _TENANT_ASSIGNMENTS[tenant_id]
    return os.environ.get("AVATAR_PROVIDER") or GLOBAL_DEFAULT


def resolve(
    *,
    session_override: str | None = None,
    tenant_id: str | None = None,
) -> AvatarProvider:
    return get(resolve_id(session_override=session_override, tenant_id=tenant_id))


def resolve_chain(
    *,
    session_override: str | None = None,
    tenant_id: str | None = None,
    fallbacks: Iterable[str] | None = None,
) -> list[AvatarProvider]:
    """Primary provider followed by any configured fallbacks (FR-15).

    Fallbacks default to AVATAR_FALLBACK_PROVIDERS, a comma-separated list.
    Duplicates and unknown ids are dropped rather than raising, so a typo in
    ops config degrades the chain instead of taking down sessions.
    """
    primary_id = resolve_id(session_override=session_override, tenant_id=tenant_id)
    chain_ids = [primary_id]

    if fallbacks is None:
        raw = os.environ.get("AVATAR_FALLBACK_PROVIDERS", "")
        fallbacks = [part.strip() for part in raw.split(",") if part.strip()]

    for provider_id in fallbacks:
        if provider_id not in chain_ids and provider_id in _REGISTRY:
            chain_ids.append(provider_id)

    return [get(provider_id) for provider_id in chain_ids]

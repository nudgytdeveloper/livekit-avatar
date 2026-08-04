# Delivery plan — Task 570, to 11 Aug 2026

**Working days available:** 6 (Tue 4 Aug → Tue 11 Aug, excluding the weekend)
**Assumes:** ADR-001 signed off Tuesday. Every day of delay pushes the whole plan.

---

## What the deadline can and can't hold

The v1.0 spec describes a multi-sprint build. Six working days buys Phase 0 and
Phase 1, with Phase 2 as a realistic stretch because the LiveKit findings make
the second adapter cheap.

| Acceptance criterion | By 11 Aug | Why |
|---|---|---|
| **AC-1** — same code, both providers, config switch only | **Likely** | Adapter work is small; Tavus account provisioning is the risk |
| **AC-2** — third provider = one file + registry entry | **Yes** | Mock adapter already proves it |
| **AC-3** — mid-session kill triggers fallback | **Partial** | Start-time fallback done; true mid-session failover needs Phase 3 |
| **AC-4** — 2-week dashboard comparison | **No** | The window alone is longer than the deadline |
| **AC-5** — adapter authoring docs | **Stretch** | Half a day if Phase 2 lands early |

Recommend telling Shao Yong: **Phase 0 + Phase 1 committed, AC-1 targeted,
AC-3 to AC-5 scheduled for the following sprint.**

---

## Day plan

### Tue 4 Aug — decisions and unblocking
- Get ADR-001 signed off. Nothing else starts cleanly until this lands.
- **Answer R1: where does the current Anam integration actually live?** If it's
  client-side (Anam browser SDK / Agent API), the real work is relocating the
  conversation loop server-side, and this plan needs rewriting. Half a day of
  code reading, and it's the highest-value thing to do today.
- Kick off Tavus account + API key. Create the `pipeline_mode: echo` /
  `transport_type: livekit` persona — this is an external dependency with
  unknown lead time, so start it before you need it.
- Confirm LiveKit Cloud vs self-hosted with whoever owns infra.

### Wed 5 Aug — Phase 0
- Bare LiveKit Agents 1.5 project. Anam only, no abstraction, direct plugin use.
- Wire the existing STT/LLM/TTS choices into `AgentSession`.
- Get one real simulation scenario talking end to end.
- **Exit test:** avatar speaks, interruption works, learner hears the right voice.

### Thu 6 Aug — Phase 0 frontend + baseline
- Render the avatar worker track via `useVoiceAssistant()` (or the
  `lk.publish_on_behalf` attribute directly if the frontend isn't React).
- Capture baseline latency from the built-in `AvatarMetrics` — join latency and
  playback latency.
- **Compare against the current production Anam integration.** This number is
  what tells you whether LiveKit costs or saves latency. It matters more than
  anything else this week, because a latency regression sinks the whole approach.
- **Exit test:** measured baseline, side by side with production.

### Fri 7 Aug — Phase 1
- Drop in `nudgyt_avatar/` (attached). Refactor the Phase 0 agent behind it.
- Anam adapter + registry + capability validation.
- Wire secrets through the existing secrets manager, keyed by provider id.
- **Exit test:** Phase 0 behaviour unchanged, but no vendor import in app code.
  Re-measure latency to confirm the adapter adds nothing (NFR-1).

### Mon 10 Aug — Phase 2
- Tavus adapter against the persona created on Tuesday.
- Prove `AVATAR_PROVIDER=tavus` switches providers with no other change.
- Run the mock adapter in CI.
- **Exit test:** AC-1 and AC-2.

### Tue 11 Aug — demo and handover
- Live demo: same scenario, both providers, one env var.
- Short writeup: latency comparison, what's done, what's deferred.
- Update the Notion task and the v1.0 spec with the v1.1 decisions.

---

## Buffer and cut order

There is no slack in this plan. If something slips, cut in this order:

1. **Frontend polish** — the Agent Console is enough to demo.
2. **Tavus adapter (Phase 2)** — ship Phase 1 with Anam and the mock. AC-2 still
   holds via the mock, and AC-1 moves to the following week.
3. **Never cut the Day 3 latency baseline.** Without it there's no evidence the
   migration is safe, and that's the question your boss will actually ask.

---

## Dependencies outside your control

| Dependency | Owner | Risk if late |
|---|---|---|
| ADR-001 sign-off | Shao Yong | Blocks everything from Wed |
| Tavus account, credits, persona | Vendor + procurement | AC-1 slips to next week |
| LiveKit Cloud vs self-host | Infra | Deployment only; build can proceed |
| Access to current Anam integration code | Team | Blocks the R1 answer, which gates the plan |

---

## What to say in the standup

> Task 570 scope has changed based on a docs check. LiveKit Agents 1.5 already
> provides the uniform avatar interface the spec was going to build, so about
> two-thirds of the requirements are satisfied by the framework. Recommending we
> drop Pipecat, delete provider-managed mode, and build a thin config layer
> instead. Targeting Phase 0 and Phase 1 by 11 Aug, with the Anam/Tavus config
> switch as a stretch. The open question I need answered first is whether our
> current Anam integration runs client-side — if it does, the real work is moving
> the conversation loop server-side, and that's a bigger job than the adapter.

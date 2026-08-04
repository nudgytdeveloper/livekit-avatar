# Spec Addendum v1.1 — Provider-Agnostic Avatar Integration

**Task:** 570 · Livekit/Pipecat Integration for Avatar Builds
**Amends:** Requirements Specification Draft v1.0 (tt.chan@nudgyt.com, 2026-07-30)
**Prepared:** 2026-08-04
**Status:** For review — contains decisions that need sign-off before build starts

---

## 0. Bottom line

The v1.0 spec is well-reasoned but **over-scoped**, because it was written against an
assumption that is no longer true: that LiveKit and Pipecat provide only *partial*
abstraction and that a normalized avatar interface has to be built on top.

LiveKit Agents 1.5 already ships a **uniform `AvatarSession` contract across all 15+
avatar plugins**. Anam and Tavus expose the same class, the same `start(session, room)`
call, the same `wait_for_join()`, the same automatic teardown, the same frontend
rendering pattern, and the same built-in latency metrics. The *only* thing that differs
between providers is the constructor arguments.

That collapses roughly two-thirds of the functional requirements. What remains genuinely
worth building is a thin config-and-capability layer — perhaps 300 lines — not a full
provider abstraction framework.

**Three recommendations:**

1. **Standardize on LiveKit Agents. Drop Pipecat from scope.** (ADR-001 below.)
2. **Rewrite FR-5 as a thin adapter.** Remove `send_audio_frame`, `interrupt`, and the
   normalized event stream — LiveKit owns all three. Keep capabilities, config
   translation, and the registry.
3. **Re-scope the 11 Aug deadline to Phase 0 + Phase 1.** AC-1 is achievable; AC-3
   through AC-5 are not.

---

## 1. Documentation verification (as of 4 Aug 2026)

Every claim in v1.0 §2 was re-checked against current vendor docs. Findings below.

| v1.0 claim | Verdict | What's actually true today |
|---|---|---|
| Each provider exposes a different SDK, session model, and transport convention | **Outdated for LiveKit** | Under LiveKit Agents, every provider exposes the identical `AvatarSession` class with the same lifecycle. Only constructor args differ. |
| Anam ships official Pipecat and LiveKit plugins | **Partly** | The LiveKit plugin is first-party (`livekit-agents[anam]~=1.5`, maintained in the LiveKit monorepo). The Pipecat one is a *separate community repo* (`anam-org/pipecat-anam`), not in Pipecat core. |
| Anam supports audio-passthrough and Anam-managed modes | **Not via LiveKit** | The LiveKit plugin is passthrough-only. There is no `enable_audio_passthrough` parameter — passthrough is the architecture. Anam-managed mode only exists on Anam's own Agent API. |
| Tavus requires `replica_id` and `persona_id` | **Confirmed** | Both still required by `tavus.AvatarSession`. |
| Tavus creates a dual-room architecture | **Pipecat/Daily only** | Under LiveKit, the Tavus persona must be created with `transport_type: livekit` and `pipeline_mode: echo`, which puts Tavus in single-room render-only mode. **No dual room.** |
| Anam `PersonaConfig` vs Tavus `replica_id`/`persona_id` is the divergence | **Confirmed, and that's the whole of it** | This is genuinely the only difference the adapter needs to absorb. |
| Provider-inherent latency ~180ms–500ms median | **Confirmed** | Anam publishes 180ms; Tavus publishes sub-500ms end-to-end. |
| At least one Anam transport path is alpha | **Stale** | This referred to the Pipecat/Daily path. The LiveKit plugin is on the stable `~=1.5` line alongside every other plugin. NFR-6's version-pinning rationale weakens considerably if we drop Pipecat. |

### New facts not in v1.0

- **LiveKit Agents is on 1.5**, with a new `AgentServer` + `@server.rtc_session()` entry
  point that replaces the older `WorkerOptions` / `cli.run_app` pattern. Any code written
  from pre-1.5 examples will need adjusting.
- **`AvatarMetrics` is built in.** Every avatar plugin automatically emits join latency
  and playback latency via the session's `metrics_collected` event, with no per-plugin
  code. This covers a large share of NFR-2 for free.
- **Frontend rendering is already generic.** The avatar joins as a separate participant
  identifiable by the `lk.publish_on_behalf` attribute; React's `useVoiceAssistant()`
  hook returns the right tracks automatically. **FR-17 is satisfied by the framework.**
- **Teardown is automatic.** The avatar participant is removed when the agent job shuts
  down. No manual vendor resource cleanup needed.
- **LiveKit's `FallbackAdapter` covers STT, LLM, and TTS — but not avatars.** This is a
  real gap. FR-15 stands as genuine work we have to do ourselves.
- **The plugin catalogue includes every candidate from the cost report** — Anam, Simli,
  Beyond Presence, LemonSlice, plus D-ID, bitHuman, Runway, LiveAvatar, TruGen and more.
  This is the strongest argument for the whole task: the render-only providers we wanted
  to bake off against Anam are all already one constructor swap away.

---

## 2. ADR-001: Orchestration framework

**Status:** Proposed
**Date:** 2026-08-04
**Deciders:** tt.chan, Shao Yong Chew

### Context

v1.0 §9 leaves open whether to standardize on LiveKit Agents, Pipecat, or support both
behind one interface. This is the decision that gates everything else — G1 explicitly
says a decision is required, and the registry/adapter design differs substantially
depending on the answer.

Constraints: one engineer, deadline of 11 Aug for a first milestone, a production
simulation product on Anam today, and a standing objective from the cost report to bake
off render-only providers against Anam without a rewrite each time.

### Decision

**Standardize on LiveKit Agents. Remove Pipecat from scope for v1.**

### Options considered

#### Option A — LiveKit Agents only *(recommended)*

| Dimension | Assessment |
|---|---|
| Complexity | Low — the abstraction largely exists already |
| Provider coverage | 15+ first-party avatar plugins, including all cost-report candidates |
| Cost | LiveKit Cloud or self-host; media routing already needed regardless |
| Team familiarity | Already the assumed interface layer in the cost report |

**Pros:** Uniform `AvatarSession` across all providers. Built-in avatar metrics.
Generic frontend rendering. Automatic teardown. Widest provider catalogue. Python and
Node both supported for Anam and Tavus.
**Cons:** Ties media routing to LiveKit. No provider-managed mode via avatar plugins.

#### Option B — Pipecat only

| Dimension | Assessment |
|---|---|
| Complexity | Medium — more assembly required per provider |
| Provider coverage | Materially narrower; Anam plugin is community-maintained |
| Cost | Comparable |
| Team familiarity | Lower |

**Pros:** Finer-grained pipeline control. Genuinely transport-neutral. Tavus integration
is first-party.
**Cons:** Anam support lives in a third-party repo. The Daily path drags in the dual-room
topology that FR-8 was written to paper over. Fewer avatar providers, so the bake-off
objective is weaker.

#### Option C — Both, behind one interface

| Dimension | Assessment |
|---|---|
| Complexity | High |
| Provider coverage | Union of both, at the cost of lowest-common-denominator design |
| Cost | Roughly double the build and maintenance |
| Team familiarity | Lowest |

**Pros:** Maximum optionality.
**Cons:** Forces the adapter down to whatever both frameworks share, which is less than
what LiveKit alone gives us. Doubles the surface to test and pin. No current business
need justifies it.

### Trade-off analysis

The case for Pipecat rests on pipeline control we don't currently need — our
STT/LLM/TTS choices are already made and LiveKit exposes the same swappable slots.
The case against Option C is that it would *reduce* capability: normalizing across two
frameworks means giving up LiveKit's built-in metrics, teardown, and frontend pattern,
because Pipecat surfaces them differently. Optionality here costs more than it's worth.

### Consequences

- **Easier:** adding a provider becomes a constructor swap; frontend needs no
  per-provider code; latency comparison data arrives without instrumentation work.
- **Harder:** if we ever need provider-managed mode (vendor owns the LLM loop), it can't
  ride the avatar plugin path and needs a separate integration category.
- **Revisit if:** a provider we want is Pipecat-only, or we need pipeline control LiveKit
  can't express. The adapter boundary keeps that door open at moderate cost.

### Action items

1. [ ] Sign-off from Shao Yong on LiveKit-only scope
2. [ ] Confirm LiveKit Cloud vs self-hosted (affects deployment work, not adapter design)
3. [ ] Update v1.0 §1, §2, §3 (G1) and §9 to reflect the decision

---

## 3. Remaining open questions — recommendations

### Q2. Default integration mode

**Recommendation: audio-passthrough only. Drop provider-managed mode (FR-4) from v1.**

Not a preference — a constraint. LiveKit avatar plugins are passthrough by architecture:
the agent session routes its audio output to the avatar worker. Tavus must be configured
with `pipeline_mode: echo` for compatibility. Provider-managed mode is unreachable
through this path.

This is also the right outcome for a training product. Passthrough means we keep control
of the voice, the LLM, and the conversation logic, so switching avatar vendors changes
only the face — not how the simulation behaves. Provider-managed mode would make every
vendor switch a behaviour change, which is exactly the quality regression risk the cost
report flagged.

**Spec change:** delete FR-4. Amend G4 to state passthrough-only for v1 and note that
provider-managed is a separate integration category if ever needed.

### Q3. Scope of switchability

**Recommendation: per-session resolution, defaulting down a chain. Cheap to build now.**

Resolution order: explicit session override → tenant assignment → environment default →
global default. Because the adapter resolves at session start anyway, supporting the full
chain costs a few extra lines versus supporting only the global default. Building it in
now avoids a refactor when the bake-off needs A/B routing.

**Spec change:** FR-11 confirmed as written; add the explicit precedence order.

### Q4. Widget vs raw RTC

**Recommendation: raw RTC only. Rule the widget path out of scope explicitly.**

v1.0 already assumes this and is right to. The widget/Agent API path is a different
product surface — it can't participate in the adapter interface, it hands conversation
control to the vendor, and it defeats the purpose of the task. Worth stating as a
non-goal rather than leaving open.

**Spec change:** add to §4 Non-goals.

### Q5. Multi-avatar rooms

**Recommendation: out of scope for v1, but reserve the seam.**

No current simulation scenario needs two avatars in one room. LiveKit's participant model
would support it — each avatar worker publishes on behalf of its agent — so this is
deferrable without a redesign. Set `avatar_participant_name` per session from the start
so identity is already unique when we need it.

**Spec change:** add to §4 Non-goals with a note that FR-8 would need extending.

---

## 4. Requirement-by-requirement disposition

| Req | Disposition | Reason |
|---|---|---|
| FR-1 | **Keep** | Core to the task |
| FR-2 | **Free** | LiveKit `AgentSession` already exposes all slots |
| FR-3 | **Free** | Passthrough is the LiveKit architecture |
| FR-4 | **Delete** | Unreachable via avatar plugins (Q2) |
| FR-5 | **Rewrite** | Drop `send_audio_frame`, `interrupt`, `on_event` — LiveKit owns them. See §5 |
| FR-6 | **Keep** | Genuinely needed; this is the real work |
| FR-7 | **Keep, narrowed** | Translation is constructor-args only |
| FR-8 | **Mostly moot** | No dual room under LiveKit. Reduces to participant naming |
| FR-9 | **Free** | LiveKit emits a uniform event stream across plugins |
| FR-10 | **Keep** | Real work |
| FR-11 | **Keep** | Real work; precedence order specified in Q3 |
| FR-12 | **Keep** | This is the acceptance test that matters |
| FR-13 | **Keep** | Standard secrets handling, keyed by provider id |
| FR-14 | **Keep** | Real work — capability declaration is ours to build |
| FR-15 | **Keep** | Real work — LiveKit's `FallbackAdapter` does not cover avatars |
| FR-16 | **Mostly free** | Framework surfaces errors; we add the failover policy |
| FR-17 | **Free** | `lk.publish_on_behalf` + `useVoiceAssistant()` |
| FR-18 | **Keep as docs** | Reduces to a capability flag once widget path is out of scope |
| NFR-1 | **Keep** | Adapter adds no runtime hops, so the <100ms budget should be easy. Measure anyway |
| NFR-2 | **Mostly free** | `AvatarMetrics` gives join + playback latency automatically |
| NFR-3 | **Keep** | Real work |
| NFR-4 | **Keep** | Mock provider covers this |
| NFR-5 | **Keep** | Should now be well under a day per provider |
| NFR-6 | **Keep, downgraded** | Alpha concern was Pipecat-specific. Still pin exact versions |
| NFR-7 | **Keep** | Session duration × provider rate; needs the billing side too |

**Net:** of 18 functional requirements, 6 are satisfied by the framework, 1 should be
deleted, 2 shrink substantially, and 9 remain real work.

---

## 5. Revised FR-5 — thin adapter interface

The v1.0 interface models the adapter as owning the media path. It doesn't. LiveKit
routes agent audio to the avatar worker internally; an adapter that exposes
`send_audio_frame` would either be a dead passthrough or would have to intercept the
pipeline for no benefit.

The adapter's real job is three things: **declare what the provider can do**, **translate
normalized config into vendor constructor arguments**, and **start it**.

```
AvatarProvider:
    id: str                            # "anam", "tavus", "mock"
    capabilities: AvatarCapabilities
    required_env: tuple[str, ...]      # for FR-13 preflight

    validate(config) -> None           # FR-14, fails fast before any vendor call
    async start(config, agent_session, room) -> StartedAvatar
```

Everything else in v1.0's FR-5 — `send_audio_frame`, `interrupt`, `end_session`,
`on_event` — is deleted, because LiveKit's `AgentSession` already provides it uniformly
across every plugin.

Reference implementation accompanies this addendum (`nudgyt_avatar/`), with Anam, Tavus,
and mock adapters, the registry, capability validation, and avatar-specific fallback.

---

## 6. Risks

**R1 — Where does the current Anam integration actually live? (High, unresolved)**

This is the biggest unknown and it isn't addressed anywhere in v1.0. If the simulation
product currently uses Anam's browser SDK or Agent API, the conversation loop is
client-side, and moving to LiveKit Agents means relocating STT, LLM, TTS, and turn-taking
into a server-side agent process. That is a substantially larger job than adding an
adapter, and it would dominate the timeline. **This needs answering before the plan below
can be trusted.**

**R2 — Tavus persona provisioning (Medium)**

The LiveKit path needs a persona created via the Tavus API with `pipeline_mode: echo` and
`transport_type: livekit`. Not hard, but it's an account-and-credit dependency with
unknown lead time. Start it today.

**R3 — Quality regression (High, carried over from the cost report)**

Unchanged and still the primary risk. The adapter makes switching cheap, which makes it
easier to switch badly. Every provider swap still needs a quality bake-off on real
simulation audio before it reaches learners.

**R4 — LiveKit deployment decision (Medium)**

Cloud versus self-hosted affects cost and ops but not adapter design. Can proceed in
parallel.

---

## 7. Sign-off needed

1. LiveKit-only scope (ADR-001) — **blocks all build work**
2. Deletion of FR-4 (provider-managed mode)
3. Re-scoped 11 Aug milestone: Phase 0 + Phase 1, with AC-1 as stretch
4. Answer to R1 — where the current Anam integration lives

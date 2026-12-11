# M0 · Harness Design Has Two Altitudes (the LLD ↔ HLD corollary)

> **Module question:** Is "agent design" an LLD problem or an HLD problem?
> **Cross-cutting threads:** Failure modes · Tradeoff ledger
> **Reference:** the LLD/HLD tool catalogues in `DEVELOPER-NOTES/system-design/{low,high}-level-design/`

---

## The corollary in one line

**Harness design is a *domain*, not a level.** Like "parking lot" or "messaging", the same product can be asked at two altitudes — and the tool vocabulary changes with the altitude.

- **LLD altitude** — design the harness *in-process*: the agent loop, tool contracts, session/state shape, memory objects, callback seams, guardrail checks. → compose **LLD tools** (State, Strategy, Factory, Chain of Responsibility, Decorator, interfaces, concurrency primitives).
- **HLD altitude** — design the harness *distributed*: the model gateway, session/memory/retrieval stores, eval platform, observability stack, sandbox, runtime. → compose **HLD tools** (cache, DB, queue, circuit breaker, rate limiter, tracing).

The LLD/HLD tool catalogues are the two vocabularies. The tree-of-thought method is altitude-agnostic; only the catalogue it pulls from changes.

## The layer-by-layer corollary

Each of the nine harness layers (M1's stack) has both altitudes:

| Harness layer | **LLD** (in-process design) | **HLD** (distributed infra) |
|---|---|---|
| **Context assembly** (M4–5) | chunking / ranking as Strategy; token budget as a struct / sliding window | vector DB, retrieval pipeline, context cache, CDN, sharded index |
| **Memory & state** (M7) | conversation State machine; session dict; TTL | session store (Redis/DynamoDB), vector memory store, shard by user, TTL |
| **Instruction layer** (M6) | the policy itself — *content, not design* | *(none — you can't shard a prompt)* |
| **Tool interfaces** (M8–9) | tool contract interface; Factory registry; Chain of Resp validation | MCP server, tool gateway, per-tool authn/z, rate limiting, sandbox |
| **Orchestration** (M10–11) | agent loop (while + stop conditions); handoff via Strategy / State | message queue for long runs, checkpoint/resume runtime, fan-out, spend caps |
| **Evaluation** (M12) | eval harness (cases + assertions); Strategy for metrics | eval platform, distributed runs, CI gating, dataset store |
| **Reliability** (M13) | retry / backoff; Decorator wrapping model & tool calls | circuit breaker, rate limiter, fallback provider, bulkhead |
| **Security & guardrails** (M14–15) | input/output validation; Chain of Resp sanitizers | injection defense, sandbox, policy engine, deterministic controls |
| **Observability & cost** (M16) | Event struct; structured logging | distributed tracing (OTel), metrics (Prometheus), cost metering |

## Where this course sits

The course roughly walks the **in-process (LLD)** design first (M4–M7), then the **distributed (HLD)** design (M9–M16). That is why *"which cache / which DB / which eval framework / session state / memory / observability"* — the HLD-altitude choices — haven't appeared before M7: they are the back half of the course.

## The ADK primitive map (restating M3 through this lens)

| ADK primitive | Harness layer | Altitude |
|---|---|---|
| `LlmAgent` | the agent | both |
| `Model` | model layer | LLD (swap the string) / HLD (gateway) |
| `Tool` | tool interfaces | LLD (contract) / HLD (MCP, sandbox) |
| `Session` + `State` | memory & state | LLD (dict / state machine) / HLD (store) |
| `Memory` + `MemoryService` | long-term memory | HLD (vector store) |
| `Event` | observability | LLD (struct) / HLD (tracing) |
| `Runner` + `SessionService` | orchestration + runtime | HLD |
| `Callback` | cross-cutting seams | LLD |

## The two one-liners

- **LLD equivalent of "agent design"** = design the in-process harness: the agent loop, tool registry, session state machine, guardrail pipeline — *the same LLD tools applied to agent internals instead of a parking lot.*
- **HLD equivalent** = design the distributed harness: model gateway, session/memory/retrieval stores, eval platform, observability — *the same HLD tools applied to agent infrastructure instead of a URL shortener.*

# GTM Data Pipeline Writeup

## Architecture and Approach

The core of my approach was to first abstract out the challenges of interacting with the mock server. By building a `RobustAPIClient` (`api_client.py`) that centrally handles exponential backoff for 5xx errors and parses `Retry-After` headers for 429 rate limits, the rest of the pipeline can cleanly request data without needing to bloat its business logic with boilerplate connection retries.

The pipeline orchestrates via `pipeline.py` through distinct logical phases:
1. **Ingestion & Deduplication**: Fetches all raw firm records sequentially respecting pagination. It deduplicates based primarily on the firm's `domain`, falling back to its pre-normalized `name`.
2. **Enrichment**: Iterates through unique firms. The `enricher.py` file handles both the firmographic data retrieval and formatting, gracefully smoothing out schema inconsistencies (e.g. standardizing `num_lawyers` vs `lawyer_count` to a single `employee_count` field). Optional missing fields gracefully default to empty values.
3. **Scoring, Routing, & Experimentation**: For each enriched firm, `scorer.py` evaluates it based on weights configurable in `config.yaml`. Based on the final `ICP Score` (0.0 to 1.0), `router.py` groups the lead as High Intent, Nurture, or Disqualified. Concurrently, `experiment.py` ensures consistent, deterministic A/B assignment by assigning buckets to the md5 hash parity of the CRM lead ID.
4. **Webhook Delivery**: Finally, the structured representation is handed to `webhook.py`, which leverages the existing `RobustAPIClient` to securely format and shoot payloads to both CRM and Email endpoints, resilient against their respective 5% failure rates. 

## Trade-offs and Decisions
1. **Synchronous Execution**: I elected to design the pipeline to process connections synchronously. While `asyncio` could speed up raw I/O fetching dramatically, the underlying provider (the Mock Server) imposes strict rate limits of `20 requests/minute`. Processing rapidly async would merely bottleneck instantly at the rate-limit barrier, so a straightforward iterative loop made edge case detection significantly easier with minimal performance cost.
2. **Deterministic A/B Assignment**: For A/B testing, I derived the test cohort by hashing the `firm_id` modulo the number of active variants mapped in `config.yaml`. This guarantees consistent reproducible variant assignment across pipeline reruns for identically keyed leads, eliminating split-brain behaviors.
3. **RobustAPIClient Design**: My unified client intentionally reuses a single connection pool natively via `httpx.Client()` and provides shared retry functionality.

## What I'd Do with More Time
- **Parallel processing with Rate-Limit awareness**: If downstream rates allowed it, I would rewrite `fetch_firmographic` and `fetch_contact` to use `asyncio.gather` so that for a particular firm, the requests hit simultaneously, tracking a global rate semaphore. 
- **Persisted Store/Idempotency**: Adding an SQLite or Redis instance to check if a specific company's specific version payload was already fired to the webhooks previously, saving API calls entirely. 
- **Advanced Deduplication**: Adding `FuzzyWuzzy` for phonetic and lexical similarity between law firm variations rather than strictly depending on domain matching strings.

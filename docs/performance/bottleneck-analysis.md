# Interpreting the two limits

**Admission came first.** The single IP hit the 5/s generation rule with a burst of 20. The 29 immediate 429s were recoverable. Each logical job had at most one paced retry using the same idempotency key. Fifty successful admissions plus exactly fifty owned ledger reservations rule out additional charges for the rejected attempts.

**Worker slots dominated batch time.** In C the two slots accumulated 2,971.96 processing seconds across a 1,514.62-second batch. Dividing by twice the batch duration gives 98.11% occupancy. This includes sleeping. Ready depth reached 48 and mean creation-to-start wait was 695.49 seconds, over eleven times mean processing. All planned sleeps together required 2,971 seconds. Even perfect scheduling on two slots needs at least 1,485.5 seconds. That lower bound explains most of the observed makespan.

The peak sampled unpublished outbox held eight items and drained. Database sessions peaked at nine in C. There was no observed lease expiry or worker retry. These observations do not rule out transient connection or lock delays. The coarse CPU samples include a high transient peak across containers. They cannot establish a sustained CPU bottleneck.

**Recovery implications.** The existing 180-second stale-job criterion can classify a healthy backlog as a recovery candidate. The held-reservation gauge peaked at 3, 42 and 34 in B, C and D. All returned to zero without invoking repair. No lease expired. Inspect heartbeat, queue progress and ledger state before reconciling queued work. A stale-hold alert by itself does not prove a lost job. No threshold or alert was relaxed.

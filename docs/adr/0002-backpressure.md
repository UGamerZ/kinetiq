# ADR 0002 · Fail-fast admission
Use positive-capacity standard channels and one state lock to coordinate queue slots, the pending budget and close. An atomic all-subscriber transaction would couple slow receivers. Blocking sends can deadlock handler cycles. Instead, return ordered per-target receipts, keep the original envelope and allow addressed re-offers.

The worker group accounts for progress separately so a large clone cannot block settlement. A bounded [return channel](../architecture.md#ownership-and-synchronization) allows publishers to reclaim selected copies after settlement. The [two-route model](../../model/README.md) checks that cached counts cannot overcommit either limit.

# Cooper development notes

See the [application guides](./README.md) if you are building with Cooper.

## Architecture Decision Records

Use the [decision records](./adrs/) when working on Cooper itself. The records
preserve the rationale for changes to Cooper's design. Read the `Related`
section for decisions that supersede an earlier record.

### Add an ADR

1. Choose the next four-digit sequence number.
2. Create `docs/adrs/NNNN-short-title.md` with `Status`, `Context`, `Decision`,
   `Consequences`, and `Related` headings.
3. Start an unresolved decision as `Proposed`. To replace an accepted decision,
   write a new record and link the old one from `Related`.

## Benchmarks and implementation history

The [benchmark guide](../benchmarks/README.md) describes how to run benchmarks
and where results go. [Performance checkpoints](./performance-optimization.md)
describe the revisions they measured, not current main.

## Conventions

State the behavior or decision being documented and link relevant declarations
or upstream changes. Add focused headless or PTY coverage when documenting
executable behavior. Keep generated benchmark data outside Git.

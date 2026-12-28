<!-- dikt:start -->
## DIKT project memory

This project keeps durable decisions, ideas, knowledge and tasks in `dikt/`, managed by the `dikt` CLI (`scripts/dikt.sh`).

- **Search before you answer.** Before answering any question or starting any task, including everyday and personal ones (not only code or research), run `scripts/dikt.sh search "<the question in plain words>"` (one search per topic), then `scripts/dikt.sh get <ID> --full` for matches. The records hold the user's earlier decisions, plans, preferences and facts, so the answer may already be there, and a search takes a moment. If the results say `No good match`, carry on. To enumerate records (all open tasks, say), use `scripts/dikt.sh list` with filters.
- Write items only through `scripts/dikt.sh`; never hand-edit files in `dikt/tasks`, `ideas`, `knowledge` or `decisions`. Load the `dikt` skill for command details.
- Preserve only verified, reusable knowledge and meaningful decisions; log real progress on tasks; never mark a decision accepted without the user's approval.
- Full rules: [dikt/AGENTS.md](dikt/AGENTS.md). Placement: [dikt/STRUCTURE.md](dikt/STRUCTURE.md).
<!-- dikt:end -->

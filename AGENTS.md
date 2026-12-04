# Agent instructions

These rules apply to every coding agent working in this repository, Claude and opencode alike.

## Merge to dev, not main

Never merge to `main` until a new release is minted. Work happens in branches. When a line of work is complete, merge its branch into `dev`. 

## Do not co-sign commits

Never add a `Co-Authored-By` trailer or any other agent attribution (such as "Generated with ...") to commit messages, merge requests or pull requests. Commits are authored by the user alone.

## Work in a git worktree

Never edit code in the main checkout. Every code change happens in a git worktree on its own branch, created with `git worktree add` (or the agent's built-in worktree isolation). This includes subagents: each one gets its own worktree so parallel work never collides. Never use `git stash` to move work around; use a worktree or `git diff`.

## Orchestrate, do not implement

The main agent plans, delegates, reviews and verifies. It does not write the first draft of the code.

1. **Split the work.** Break the task into independent pieces with clear file boundaries and a precise brief for each: what to change, where, and what done looks like.
2. **Implement with cheap subagents in parallel.** Hand each piece to a subagent on the cheapest capable model (Haiku under Claude, the smallest mini model under Codex). Launch independent pieces at the same time, each in its own worktree.
3. **Review centrally.** When the subagents finish, the main agent reads every diff itself: correctness, consistency across pieces, and fit with the surrounding code. Merge the pieces together only after this review.
4. **Run checks centrally.** Only after review does the main agent run tests, builds, linters and type checks, once, on the combined result.
5. **Delegate fixes.** Problems found in review or checks go back to cheap subagents with a specific brief, again in parallel where possible. Repeat review and checks.
6. **Fix it yourself only at the very end.** The main agent edits code directly only for the last small corrections, once delegation has stopped paying off.


## Edge cases and over-engineering

Before adding complexity for a speculative or vanishingly unlikely race or security edge case, explain the concrete failure mode, likelihood, and complexity cost to the user and get their buy-in. Do not silently expand scope for theoretical robustness.

## Subagents do not run tests or checks

Subagents must not run tests, builds, linters, type checkers, formatters that rewrite other files, or any other verification command. They write code and report what they changed. Say so explicitly in every subagent brief. All verification belongs to the main agent after review.

## Project guidelines

### Technical stack

- **Storage**: S3 file system, Parquet format.
- **Compute**: DuckDB, called from an R client.
- **Query style**: write SQL, not dbplyr, unless explicitly asked otherwise.
- **Runtime**: code runs in a container with a basic Linux and R ecosystem.

### Dependencies

Do not add or assume any library, package or system tool beyond what the container already provides. If something more is needed, stop and ask whether it is feasible to use it before writing code that depends on it.

### Scope

Stay inside this repository. Do not read, modify or create anything outside it unless explicitly asked.

### S3 is read-only

**Never write to, update or delete anything on S3. No exceptions.**

This covers every route, direct or indirect:

- writing, overwriting or appending Parquet files or any other dataset;
- DuckDB statements that persist data to S3 (`COPY ... TO 's3://...'`, `CREATE TABLE` or `INSERT` on an S3-backed database, `EXPORT DATABASE`);
- R functions or CLI commands that upload, move, copy, rename or remove S3 objects;
- changing S3 configuration, such as bucket policies, lifecycle rules or permissions.

Reading is allowed (`SELECT`, `read_parquet`, listing objects). If a task seems to require a write to S3, do not attempt it: describe what you would write and where, and let the user run it.

When in doubt about whether a command could write to S3, treat it as if it does and ask first.

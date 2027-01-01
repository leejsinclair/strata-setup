---
name: local-helpers
description: Local helper commands backed by a small Strata model. Use when running a test suite or build whose output may be long, when drafting a commit message, or when the user asks about Strata review results or low-priority SonarQube issues.
---

These commands are on the PATH. They use a small, slow local model, so treat what it writes as unconfirmed.

- **Long test or build output:** `strata-run -- npm test`. Keeps the exit code. Short output is unchanged; long output is saved to a file and shortened to the failing lines. On a failure it can take up to 90 seconds longer, so allow for that in the command timeout. For a pipeline use `strata-run -- bash -c '...'`. Not for servers or watch modes: it prints only when the command ends.
- **Commit message draft:** `strata-commit-msg` after staging. Prints a draft and never commits. Check it against the diff and correct it.
- **Explain low-priority SonarQube issues:** `strata-explain`. Writes `docs/.strata-review/explanations.md`.
- **Is the background review useful?** `strata-review stats`.

After a background review, record a verdict for every hint with `strata-review verdict ID... confirmed|dismissed`. Base it on the code, not on how plausible the hint sounds.

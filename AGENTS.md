# Working on Slantpath

Until the maintainer indicates that the library has users, prefer a simpler
design even when it breaks compatibility. Update affected examples, tests,
and documentation in the same change.

Read [ARCHITECTURE.md](ARCHITECTURE.md) before planning, implementing, or
reviewing changes to the Python API, numerical models, native bindings, tests,
packaging, or release workflow. It records the intended design. Check the
current implementation before assuming a planned feature exists.

Keep design decisions in `ARCHITECTURE.md`. When a change revises a decision,
update the relevant section and explain why in the same change.

Read [ROADMAP.md](ROADMAP.md) for the planned progression and
[TODO.md](TODO.md) for immediate tasks before planning, implementing, or
reviewing work. Keep both current in the same change as the work they track.
Update the roadmap when capabilities, priorities, or milestone scope change.
Remove completed tasks from the checklist, revise remaining tasks, and add
the next concrete steps as milestones advance.

Use [README.md](README.md) for the current uv development and verification
commands. Consult the [ITU-R catalog](itu-r/CATALOG.md) for model revisions,
data sources, and validation caveats when working on propagation models.

## Roadmap and pull request workflow

- When resuming, check the branch, working tree, and open PRs. Follow up
  on an existing PR before starting its successor. After a merge, fast-forward
  `main` from upstream and create a dedicated feature branch. Preserve local
  data and unrelated changes.
- Choose one reviewable step from the active milestone. Commit at logical
  intervals. Leave independent tasks for later PRs and add a concrete TODO
  for any unfinished part of a task.
- Ask about consequential ambiguities. If a proposed change would break a
  model assumption or weaken correctness, explain the problem and offer an
  alternative before implementing it.
- When authorized to publish a PR, use the configured GitHub App bot and
  request a GitHub review from `bryanwweber` at creation so the maintainer
  gets notified. Leave approval and merging to humans.
- At PR creation, also spawn an independent high-reasoning reviewer with
  fresh context. Give it the PR, repository instructions, and review task
  without briefing it on the author's reasoning. Have it post findings
  directly on the PR, or a short summary if it finds no issues. Prefix
  every reviewer comment with `Reviewer #N`. Number reviewers from 1 on
  each PR and keep the same number for all comments by that reviewer.
- Evaluate both human and agent feedback. Address findings, verify fixes,
  push authorized updates, and reply on GitHub where useful. Check CI
  and report outstanding failures or pending checks.

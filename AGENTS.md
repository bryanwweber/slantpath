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

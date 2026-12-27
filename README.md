# slantpath

Slantpath focuses on radio-wave propagation and atmospheric attenuation along
Earth–satellite paths. The project currently collects ITU-R recommendations,
digital maps, model coefficients and validation examples for modeling the
effects of rain, clouds, atmospheric gases and scintillation on satellite links.

The [ITU-R catalog](itu-r/CATALOG.md) lists the available PDFs, model inputs,
verification files and known differences between model revisions and validation
examples.

See the [architecture principles](ARCHITECTURE.md) for the design and the
[implementation checklist](TODO.md) for planned work.

## Python development

Use [uv](https://docs.astral.sh/uv/) with Python 3.11 or later. From the
repository root, run

```sh
uv sync --locked
uv run --locked pytest
uv run --locked ruff check
uv run --locked ruff format --check
uv run --locked ty check
uv run --locked tombi lint
uv run --locked tombi format --check
uv run --locked rumdl check .
uv build
```

Format TOML with `uv run tombi format` and Markdown with `uv run rumdl fmt .`.

The Python package lives in `src/slantpath/`. The wheel and source archive in
`dist/` exclude the reference material in `itu-r/`. The current build uses
setuptools and requires no Zig compiler.

## Releases

Before the first release, register a
[pending publisher on PyPI](https://pypi.org/manage/account/publishing/) for
`slantpath`. Use GitHub owner `bryanwweber`, repository `slantpath`, workflow
`ci.yml`, and environment `pypi`. Restrict deployment to release tags in the
GitHub environment settings.

Update the project version with `uv version` (for example,
`uv version --bump patch`), commit the version and lockfile changes, then push a
matching tag such as `v0.1.0` or `0.1.0`. After all three CI jobs pass, GitHub
Actions checks the tag against the package version, builds the wheel and source
distribution, and publishes both to public PyPI using Trusted Publishing.

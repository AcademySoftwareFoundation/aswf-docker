# ASWF Python Utilities

[![Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff) [![Coverage](https://sonarcloud.io/api/project_badges/measure?project=AcademySoftwareFoundation_aswf-docker&metric=coverage)](https://sonarcloud.io/dashboard?id=AcademySoftwareFoundation_aswf-docker)

The `aswfdocker` command line tool is available to help with package and
image builds.

## Installation

### For users and developers

Install [uv](https://docs.astral.sh/uv/). `aswfdocker` requires Python 3.11 or newer, which uv
installs if no suitable Python is found:

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

Then clone this repository and install the project and its dependencies:

```bash
git clone https://github.com/AcademySoftwareFoundation/aswf-docker
cd aswf-docker
```

For users, install the dependencies for `aswfdocker`:

```bash
uv sync
```

For developers, install the `aswfdocker` dependencies and additional tools:

```bash
uv sync --all-extras
```

Run the `aswfdocker` command via `uv run`:

```bash
uv run aswfdocker --help
```

## Usage

### Activating the venv created by `uv`

`uv` creates a venv which you can explicitly activate to avoid having to prefix
every invocation of `aswfdocker` with `uv run`:

```bash
source .venv/bin/activate
aswfdocker --version
```

On Windows, they're stored slightly differently in `Scripts`:

```powershell
. .\.venv\Scripts\activate
aswfdocker --version
```

### List packages and images

List all known packages:

```bash
uv run aswfdocker packages
```

List all known images:

```bash
uv run aswfdocker images
```

## Development

### Process

First install the [pre-commit](https://pre-commit.com/) hooks by running
`uv run pre-commit install`.

The pre-commit hooks will run the following commands, which can be run
individually as well:
* Run [Ruff](https://docs.astral.sh/ruff/formatter/) to format the code:
  `ruff format`
* Run the tests to ensure everything is okay: `pytest python/aswfdocker`
* Run [mypy](http://mypy-lang.org/) to ensure static types are okay:
  `mypy python/aswfdocker`
* Run the [Ruff](https://docs.astral.sh/ruff/linter/) linter to ensure
  linting is okay: `ruff check`

To run them all manually use `pre-commit run --all-files`.

### Adding new dependencies

* Add a runtime dependency: `uv add <package>`
* Add a dev dependency: `uv add --dev <package>`
* Dependencies are declared in `pyproject.toml`; run `uv lock` after editing.

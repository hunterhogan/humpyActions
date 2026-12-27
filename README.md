<!-- path-sync copy -n hunterhogan -->
# humpyActions

GitHub Actions for Python projects. The logic is in Python files that are linted, type checked, and tested, instead of in
YAML.

| Action | What it does |
| --- | --- |
| [`checkWheel`](checkWheel/action.yml) | Checks that a wheel has every tracked file of its packages and that each module imports |
| [`commitMinimums`](commitMinimums/action.yml) | Commits a changed `pyproject.toml` through the GitHub API and starts the workflow again |
| [`findSections`](findSections/action.yml) | Lists `dependencies`, each extra, and each dependency group for a matrix |
| [`makeRelease`](makeRelease/action.yml) | Makes the GitHub release of the version in `pyproject.toml` if it does not exist |
| [`makeTestbeds`](makeTestbeds/action.yml) | Lists the runners and the versions of Python on which to test a project |
| [`versionMinimums`](versionMinimums/action.yml) | Raises each minimum version in `pyproject.toml` that fails the project's tests |
| [`writeRequirements`](writeRequirements/action.yml) | Writes the files with which uv resolves the minimum versions of one section |

Each `action.yml` lists the inputs, the outputs, and the permissions that the action needs. The actions need a Linux runner.

## Use an action

Check out your repository first. Then name the action's folder and the full hash of a commit:

```yaml
- uses: actions/checkout@v7
- uses: hunterhogan/humpyActions/makeRelease@<full commit hash>
```

A commit hash always gives you the same code. A branch or a tag can change after you read the code. Dependabot can update
the hash for you.

## Set up a project that requires its own extras

A section of a project can require an extra of the same project. For example, a dependency group of the project `demo` can
contain `demo[plot]`. Before you use `versionMinimums` or `writeRequirements` in such a project, add this setting to its
`pyproject.toml`, with the name of the project in place of `demo`:

```toml
[tool.uv.sources]
demo = { workspace = true }
```

Without this setting, uv chooses the newest versions of the requirements of `plot`, not their minimum versions. The tests
then don't show that a minimum is too low.

## How the actions run

The runner downloads this repository at the commit that you name, and the action runs one file of
[`humpyActions/`](humpyActions). Nothing is installed, except that pipx installs exact versions of the packages
that `makeTestbeds`, `versionMinimums`, and `writeRequirements` list in their first lines. `versionMinimums` also installs
your project and its requirements in temporary environments to test them. If `pyproject.toml` changed, `commitMinimums`
uses pipx to run tombi.

## Develop

```sh
pip install -e . --group checking
pytest
ruff check
pyrefly check
ty check humpyActions
```

To add an action, write `humpyActions/<name>.py` and its test, and add `<name>/action.yml`, which runs the file. Import only
the standard library if you can, because the file runs without this package on the import path. If the module needs other
packages, list their exact versions in its first lines, and run the file with `pipx run`, as `versionMinimums` does. Then
use the action in [`actionTests.yml`](.github/workflows/actionTests.yml), which runs the actions from the checkout.


<!-- === DO_NOT_EDIT: path-sync hunterhogan === -->
## My recovery

[![2011 August: Homeless since](https://img.shields.io/badge/2011_August-Homeless_since-blue?style=flat)](https://HunterThinks.com/support)
![License: CC BY-NC 4.0](https://img.shields.io/badge/license-CC%20BY--NC%204.0-blue.svg)

By law, authors retain their copyrights unless they grant exceptions. The Creative Commons Attribution-NonCommercial 4.0 International Deed outlines how you may use this work.

The restriction on commercial use (without a license) limits advantage-taking, unjust enrichment, and exploitation. You would be morally wrong if you were to enrich yourself by using this work while I am denied healthcare, housing, security of property, and the safety of my person.

To obtain and retain the right to use this work, you incur the cost of attributing the work to me. Your nominal cost might accrue as a benefit that mitigates my suffering or saves my life.
<!-- === OK_EDIT: path-sync hunterhogan === -->
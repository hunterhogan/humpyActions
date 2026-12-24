# /// script
# requires-python = ">=3.12"
# dependencies = ["packaging==26.4"]
# ///
"""Write the files and the environment variables with which uv resolves minimum versions.

(AI generated docstring)

The `writeRequirements` action runs this module in the root of a repository, for one section from `findSections`.

Contents
--------
Functions
	getPython
		Get the lowest version of Python that a section supports.
	makeEnvironment
		Make the lines that set the environment variables of the next steps.
	writeRequirements
		Write `build.in` and `overrides.txt` for `uv pip compile`.
"""
from __future__ import annotations

from itertools import product as CartesianProduct, starmap
from packaging.specifiers import SpecifierSet
from pathlib import Path
from typing import Any
import os
import tomllib

# No version of Python has 100 patches, and '' is first so that `>=3.12` gives `3.12`, not `3.12.0`.
boxOfPatch: tuple[str, ...] = ('', *map('.{}'.format, range(1, 100)))

def getPython(pyproject: dict[str, Any], section: str) -> str:
	"""Get the lowest version of Python that a section supports.

	(AI generated docstring)

	A dependency group can need a newer Python than its project. Such a group has its own `requires-python` in
	`[tool.uv.dependency-groups]`.

	Parameters
	----------
	pyproject : dict[str, Any]
		The content of `pyproject.toml`.
	section : str
		A section from `findSections`, such as `--group testing`.

	Returns
	-------
	python : str
		The version in the first specifier of `requires-python` that sets a lower bound, such as `3.12` for `>=3.12,<4`.
	"""
	lookupGroup: dict[str, dict[str, str]] = pyproject.get('tool', {}).get('uv', {}).get('dependency-groups', {})
	requiresPython: str = lookupGroup.get(section.removeprefix('--group '), {}).get('requires-python', pyproject['project']['requires-python'])
	return next(SpecifierSet(requiresPython).filter(starmap('3.{}{}'.format, CartesianProduct(range(100), boxOfPatch))))

def makeEnvironment(pyproject: dict[str, Any], section: str) -> str:
	"""Make the lines that set the environment variables of the next steps.

	(AI generated docstring)

	Parameters
	----------
	pyproject : dict[str, Any]
		The content of `pyproject.toml`.
	section : str
		A section from `findSections`, such as `--group testing`.

	Returns
	-------
	environment : str
		The lines for the file `GITHUB_ENV`. `PROJECT` is the name of the project. `PYTHON_LOWEST` is the version from
		`getPython`. `TESTING` is `--group testing`, or it is empty when the project does not have that group.
	"""
	return (f"PROJECT={pyproject['project']['name']}\n"
		f"PYTHON_LOWEST={getPython(pyproject, section)}\n"
		f"TESTING={'--group testing' * ('testing' in pyproject.get('dependency-groups', {}))}\n")

def writeRequirements(pyproject: dict[str, Any], pathRepository: Path, pathTemporary: Path) -> None:
	"""Write `build.in` and `overrides.txt` for `uv pip compile`.

	(AI generated docstring)

	`build.in` lists the build requirements of the project. A dependency group can contain an extra of its own project, which
	uv would otherwise get from PyPI, so `overrides.txt` tells uv to use `pathRepository` for the project.

	Parameters
	----------
	pyproject : dict[str, Any]
		The content of `pyproject.toml`.
	pathRepository : Path
		The absolute path to the root of the repository.
	pathTemporary : Path
		The folder that receives the files.
	"""
	(pathTemporary / 'build.in').write_text('\n'.join(pyproject['build-system']['requires']), encoding='utf-8')
	(pathTemporary / 'constraints.txt').write_text(f"{pyproject['project']['name']} @ {pathRepository.as_uri()}", encoding='utf-8')

if __name__ == '__main__':
	pyproject: dict[str, Any] = tomllib.loads(Path('pyproject.toml').read_text(encoding='utf-8'))
	writeRequirements(pyproject, Path.cwd(), Path(os.environ['RUNNER_TEMP']))
	with Path(os.environ['GITHUB_ENV']).open('a', encoding='utf-8') as appendStream:
		appendStream.write(makeEnvironment(pyproject, os.environ['SECTION']))

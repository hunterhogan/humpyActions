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

from itertools import chain, filterfalse
from pathlib import Path
from typing import Any
import os
import re as regex
import tomllib

# ruff: ignore[undocumented-public-function]
def findExtras(pyproject: dict[str, Any], section: str) -> list[str]:
	lookupExtra: dict[str, list[str]] = pyproject['project'].get('optional-dependencies', {})
	lookupExtra = dict(zip(map(normalizeName, lookupExtra), lookupExtra.values(), strict=True))
	lookupGroup: dict[str, list[str | dict[str, str]]] = pyproject.get('dependency-groups', {})
	lookupGroup = dict(zip(map(normalizeName, lookupGroup), lookupGroup.values(), strict=True))
	listRequirements: list[str | dict[str, str]] = [*pyproject['project'].get('dependencies', [])]
	kind, _separator, name = section.partition(' ')
	if kind == '--extra':
		listRequirements.extend(lookupExtra[normalizeName(name)])
	if kind == '--group':
		listRequirements.extend(lookupGroup[normalizeName(name)])
	listExtras: list[str] = []
	while listRequirements:
		requirement: str | dict[str, str] = listRequirements.pop()
		if isinstance(requirement, dict):
			listRequirements.extend(lookupGroup[normalizeName(requirement['include-group'])])
			continue
		project, extras = regex.findall(r'^\s*([\w.-]+)\s*(?:\[([^\]]*)\])?', requirement)[0]
		if normalizeName(project) == normalizeName(pyproject['project']['name']):
			boxOfExtra: tuple[str, ...] = tuple(filterfalse(listExtras.__contains__, map(normalizeName, regex.findall(r'[\w.-]+', extras))))
			listExtras.extend(boxOfExtra)
			listRequirements.extend(chain.from_iterable(map(lookupExtra.__getitem__, boxOfExtra)))
	return listExtras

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
	return regex.findall(r'[>~=]=\s*(\d+(?:\.\d+)*)', requiresPython)[0]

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

# ruff: ignore[undocumented-public-function]
def normalizeName(name: str) -> str:
	#=SIN= `lower`: the names of projects, extras, and groups ignore case, and a requirement can spell a name in another case.
	return regex.sub(r'[-_.]+', '-', name).lower()

# ruff: ignore[undocumented-parameter]
def writeRequirements(pyproject: dict[str, Any], pathRepository: Path, pathTemporary: Path, section: str = '') -> None:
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
	listExtras: list[str] = findExtras(pyproject, section)
	extras: str = f"[{','.join(listExtras)}]" * bool(listExtras)
	(pathTemporary / 'overrides.txt').write_text(f"{pyproject['project']['name']}{extras} @ {pathRepository.as_uri()}", encoding='utf-8')

if __name__ == '__main__':
	pyproject: dict[str, Any] = tomllib.loads(Path('pyproject.toml').read_text(encoding='utf-8'))
	writeRequirements(pyproject, Path.cwd(), Path(os.environ['RUNNER_TEMP']), os.environ['SECTION'])
	with Path(os.environ['GITHUB_ENV']).open('a', encoding='utf-8') as appendStream:
		appendStream.write(makeEnvironment(pyproject, os.environ['SECTION']))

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

from functools import partial
from itertools import chain, repeat, starmap
from pathlib import Path
from typing import Any
import os
import re as regex
import tomllib

# ruff: ignore[undocumented-public-function]
def getMarkers(boxOfMarker: tuple[str, ...], requirement: str) -> tuple[str, ...]:
	return tuple(dict.fromkeys(filter(None, (*boxOfMarker, requirement.partition(';')[2].strip()))))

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

# ruff: ignore[undocumented-public-function]
def getRequirementsIncluded(pyproject: dict[str, Any], section: str) -> tuple[tuple[tuple[str, ...], str | dict[str, str]], ...]:
	extras: dict[str, list[str | dict[str, str]]] = pyproject['project'].get('optional-dependencies', {})
	groups: dict[str, list[str | dict[str, str]]] = pyproject.get('dependency-groups', {})
	lookupRequirements: dict[tuple[str, str], list[str | dict[str, str]]] = dict(chain(
		zip(zip(repeat('--extra'), map(normalizeName, extras)), extras.values(), strict=True)
		, zip(zip(repeat('--group'), map(normalizeName, groups)), groups.values(), strict=True)))

	def getRequirements(option: str, name: str, boxOfMarker: tuple[str, ...]) -> zip[tuple[tuple[str, ...], str | dict[str, str]]]:
		return zip(repeat(boxOfMarker), lookupRequirements[option, name])

	getSections: partial[tuple[tuple[str, str, tuple[str, ...]], ...]] = partial(getSectionsIncluded, pyproject['project']['name'])
	boxOfSection: dict[tuple[str, str, tuple[str, ...]], None] = {}
	boxOfSectionNext: dict[tuple[str, str, tuple[str, ...]], None] = dict.fromkeys(zip(section.split()[:1]
		, map(normalizeName, section.split()[1:]), [()] * bool(section), strict=True))
	while boxOfSection != boxOfSectionNext:
		boxOfSection = boxOfSectionNext
		boxOfSectionNext = boxOfSection | dict.fromkeys(chain.from_iterable(starmap(getSections
			, chain.from_iterable(starmap(getRequirements, boxOfSection)))))
	return tuple(chain.from_iterable(starmap(getRequirements, boxOfSection)))

# ruff: ignore[undocumented-public-function]
def getSectionsIncluded(nameProject: str, boxOfMarker: tuple[str, ...], item: str | dict[str, str]) -> tuple[tuple[str, str, tuple[str, ...]], ...]:
	if not isinstance(item, str):
		return (('--group', normalizeName(item['include-group']), boxOfMarker),)
	if not namesProject吗(nameProject, item):
		return ()
	extras: str = regex.findall(r'^\s*[\w.-]+\s*(?:\[([^\]]*)\])?', item)[0]
	return tuple(zip(repeat('--extra'), map(normalizeName, regex.findall(r'[\w.-]+', extras)), repeat(getMarkers(boxOfMarker, item))))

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
def makeOverrideExtras(nameProject: str, uri: str, boxOfMarker: tuple[str, ...], item: str | dict[str, str]) -> str:
	if not (isinstance(item, str) and namesProject吗(nameProject, item)):
		return ''
	extras: str = regex.findall(r'^\s*[\w.-]+\s*(\[[^\]]*\])?', item)[0]
	return ' ; '.join(filter(None, (f"{nameProject}{extras} @ {uri}", ' and '.join(map('({})'.format, getMarkers(boxOfMarker, item))))))

# ruff: ignore[undocumented-public-function]
def makeOverrides(pyproject: dict[str, Any], pathRepository: Path, section: str) -> str:
	nameProject: str = pyproject['project']['name']
	uri: str = pathRepository.as_uri()
	return '\n'.join((f"{nameProject} @ {uri}", *filter(None, starmap(partial(makeOverrideExtras, nameProject, uri)
		, getRequirementsIncluded(pyproject, section)))))

# ruff: ignore[undocumented-public-function]
def namesProject吗(nameProject: str, item: str) -> bool:
	return normalizeName(regex.findall(r'^\s*([\w.-]+)', item)[0]) == normalizeName(nameProject)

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
	(pathTemporary / 'overrides.txt').write_text(makeOverrides(pyproject, pathRepository, section), encoding='utf-8')

if __name__ == '__main__':
	pyproject: dict[str, Any] = tomllib.loads(Path('pyproject.toml').read_text(encoding='utf-8'))
	writeRequirements(pyproject, Path.cwd(), Path(os.environ['RUNNER_TEMP']), os.environ['SECTION'])
	with Path(os.environ['GITHUB_ENV']).open('a', encoding='utf-8') as appendStream:
		appendStream.write(makeEnvironment(pyproject, os.environ['SECTION']))

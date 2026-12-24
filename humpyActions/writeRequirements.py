"""Write the files and the environment variables with which uv resolves minimum versions.

(AI generated docstring)

The `writeRequirements` action runs this module in the root of a repository, for one section from
`findSections`.

Contents
--------
Functions
	getMarkers
		Add the marker of a requirement to the markers that lead to it.
	getPython
		Get the lowest version of Python that a section supports.
	getRequirementsIncluded
		Get the requirements of a section, and of each section that it includes, with their markers.
	getSectionsIncluded
		Get the sections that one item of a section includes, with their markers.
	makeEnvironment
		Make the lines that set the environment variables of the next steps.
	makeOverrideExtras
		Make the override for a requirement that names the project itself.
	makeOverrides
		Make the overrides with which uv uses the project in the repository.
	namesProject吗
		Learn whether a requirement names the project itself.
	normalizeName
		Give each spelling of a name the same form.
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

def getMarkers(boxOfMarker: tuple[str, ...], requirement: str) -> tuple[str, ...]:
	"""Add the marker of a requirement to the markers that lead to it.

	(AI generated docstring)

	A marker limits a requirement to some environments, such as `python_version < '3.10'`. If a
	section includes an extra through a requirement with a marker, that marker also limits every
	requirement of the extra. The result has each different marker one time, so the search in
	`getRequirementsIncluded` ends even if extras include each other.

	Parameters
	----------
	boxOfMarker : tuple[str, ...]
		The markers of the requirements through which a section includes this requirement.
	requirement : str
		The requirement.

	Returns
	-------
	boxOfMarker : tuple[str, ...]
		The markers in `boxOfMarker`, and then the marker of the requirement if it has a new one.
	"""
	return tuple(dict.fromkeys(filter(None, (*boxOfMarker, requirement.partition(';')[2].strip()))))

def getPython(pyproject: dict[str, Any], section: str) -> str:
	"""Get the lowest version of Python that a section supports.

	(AI generated docstring)

	A dependency group can need a newer Python than its project. Such a group has its own `requires-python` in
	`[tool.uv.dependency-groups]`. A version sets a lower bound if its operator is `>=`, `~=`, or `==`. If
	`requires-python` has more than one lower bound, only the highest one satisfies all of them. If it has no
	lower bound, such as `<3.15`, the function stops with `ValueError`.

	Parameters
	----------
	pyproject : dict[str, Any]
		The content of `pyproject.toml`.
	section : str
		A section from `findSections`, such as `--group testing`.

	Returns
	-------
	python : str
		The highest of the lower bounds, such as `3.12` for `>=3.12,<4` and `3.12.4` for `~=3.12,>=3.12.4`.
	"""
	def getRelease(version: str) -> tuple[int, ...]:
		return tuple(map(int, version.split('.')))

	lookupGroup: dict[str, dict[str, str]] = pyproject.get('tool', {}).get('uv', {}).get('dependency-groups', {})
	requiresPython: str = lookupGroup.get(section.removeprefix('--group '), {}).get('requires-python', pyproject['project']['requires-python'])
	return max(regex.findall(r'[>~=]=\s*(\d+(?:\.\d+)*)', requiresPython), key=getRelease)

def getRequirementsIncluded(pyproject: dict[str, Any], section: str) -> tuple[tuple[tuple[str, ...], str | dict[str, str]], ...]:
	"""Get the requirements of a section, and of each section that it includes, with their markers.

	(AI generated docstring)

	A dependency group can include another group. An extra or a group can also contain a requirement
	such as `demo[plot]`, which names the project itself and so includes its extra `plot`. An included
	section can include more sections. If a section includes an extra or a group that `pyproject.toml`
	does not have, the function stops with `KeyError`.

	The function does not evaluate a marker, because the standard library can't. It keeps the markers
	for uv. If a section includes another section in two ways with different markers, the result has
	the requirements of that section one time for each way.

	Parameters
	----------
	pyproject : dict[str, Any]
		The content of `pyproject.toml`.
	section : str
		A section from `findSections`, such as `--group testing`.

	Returns
	-------
	boxOfRequirement : tuple[tuple[tuple[str, ...], str | dict[str, str]], ...]
		Pairs of the markers that lead to an item and the item. An item is a requirement or a table
		such as `{'include-group': 'testing'}`. The result is empty if `section` is empty, because
		empty text means `dependencies`.
	"""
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

def getSectionsIncluded(nameProject: str, boxOfMarker: tuple[str, ...], item: str | dict[str, str]) -> tuple[tuple[str, str, tuple[str, ...]], ...]:
	"""Get the sections that one item of a section includes, with their markers.

	(AI generated docstring)

	An item is a requirement or a table such as `{'include-group': 'testing'}`. A table includes a
	dependency group. A requirement includes extras only if it names the project itself.

	Parameters
	----------
	nameProject : str
		The name of the project.
	boxOfMarker : tuple[str, ...]
		The markers that lead to the item.
	item : str | dict[str, str]
		The requirement or the table.

	Returns
	-------
	boxOfSection : tuple[tuple[str, str, tuple[str, ...]], ...]
		The option of uv, the normalized name, and the markers of each section, such as
		`('--extra', 'plot', ("python_version < '3.10'",))`. The result is empty if the item includes
		no section.
	"""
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

def makeOverrideExtras(nameProject: str, uri: str, boxOfMarker: tuple[str, ...], item: str | dict[str, str]) -> str:
	"""Make the override for a requirement that names the project itself.

	(AI generated docstring)

	An override replaces the whole requirement, so the override has the extras of the requirement, its
	marker, and the markers that lead to it. uv uses the override only if every marker applies. Each
	marker is in parentheses, so that a marker with `or` keeps its meaning.

	Parameters
	----------
	nameProject : str
		The name of the project.
	uri : str
		The address of the repository, such as `file:///path`.
	boxOfMarker : tuple[str, ...]
		The markers that lead to the item.
	item : str | dict[str, str]
		An item from `getRequirementsIncluded`.

	Returns
	-------
	override : str
		The override, such as `demo[usb] @ file:///path ; (python_version < '3.10')`. It is empty if
		the item does not name the project.
	"""
	if not (isinstance(item, str) and namesProject吗(nameProject, item)):
		return ''
	extras: str = regex.findall(r'^\s*[\w.-]+\s*(\[[^\]]*\])?', item)[0]
	return ' ; '.join(filter(None, (f"{nameProject}{extras} @ {uri}", ' and '.join(map('({})'.format, getMarkers(boxOfMarker, item))))))

def makeOverrides(pyproject: dict[str, Any], pathRepository: Path, section: str) -> str:
	"""Make the overrides with which uv uses the project in the repository.

	(AI generated docstring)

	The first line is for the project without extras. Each other line is from `makeOverrideExtras`,
	for one requirement of the section, or of a section that it includes, that names the project.

	Parameters
	----------
	pyproject : dict[str, Any]
		The content of `pyproject.toml`.
	pathRepository : Path
		The absolute path to the root of the repository.
	section : str
		A section from `findSections`, such as `--group testing`.

	Returns
	-------
	overrides : str
		The content of `overrides.txt`.
	"""
	nameProject: str = pyproject['project']['name']
	uri: str = pathRepository.as_uri()
	return '\n'.join((f"{nameProject} @ {uri}", *filter(None, starmap(partial(makeOverrideExtras, nameProject, uri)
		, getRequirementsIncluded(pyproject, section)))))

def namesProject吗(nameProject: str, item: str) -> bool:
	"""Learn whether a requirement names the project itself.

	(AI generated docstring)

	A requirement can spell the name in another way, such as `sensor-kit` for `Sensor.Kit`, so the
	comparison uses the names from `normalizeName`.

	Parameters
	----------
	nameProject : str
		The name of the project.
	item : str
		The requirement, such as `sensor-kit[plot]`.

	Returns
	-------
	namesProject吗 : bool
		`True` if the requirement names the project.
	"""
	return normalizeName(regex.findall(r'^\s*([\w.-]+)', item)[0]) == normalizeName(nameProject)

def normalizeName(name: str) -> str:
	#=SIN= `lower`: the names of projects, extras, and groups ignore case, and a requirement can spell a name in another case.
	"""Give each spelling of a name the same form.

	(AI generated docstring)

	The names of projects, extras, and dependency groups ignore case, and they treat `-`, `_`, and `.`
	as the same character.

	Parameters
	----------
	name : str
		The name of a project, an extra, or a group.

	Returns
	-------
	nameNormalized : str
		The name in lowercase, with one `-` in place of each run of `-`, `_`, and `.`, such as
		`sensor-kit` for `Sensor.Kit`.
	"""
	return regex.sub(r'[-_.]+', '-', name).lower()

def writeRequirements(pyproject: dict[str, Any], pathRepository: Path, pathTemporary: Path, section: str = '') -> None:
	"""Write `build.in` and `overrides.txt` for `uv pip compile`.

	(AI generated docstring)

	`build.in` lists the build requirements of the project. `overrides.txt` is for a section that
	contains a requirement such as `demo[plot]`, which names the project itself. Without an override,
	uv gets that project from PyPI. The overrides tell uv to use `pathRepository`, and they keep the
	extras and the marker of each such requirement, so that uv also resolves the requirements of the
	extra `plot`.

	Parameters
	----------
	pyproject : dict[str, Any]
		The content of `pyproject.toml`.
	pathRepository : Path
		The absolute path to the root of the repository.
	pathTemporary : Path
		The folder that receives the files.
	section : str = ''
		A section from `findSections`, such as `--group testing`. Empty text means `dependencies`, for
		which `overrides.txt` has only the line for the project.
	"""
	(pathTemporary / 'build.in').write_text('\n'.join(pyproject['build-system']['requires']), encoding='utf-8')
	(pathTemporary / 'overrides.txt').write_text(makeOverrides(pyproject, pathRepository, section), encoding='utf-8')

if __name__ == '__main__':
	pyproject: dict[str, Any] = tomllib.loads(Path('pyproject.toml').read_text(encoding='utf-8'))
	writeRequirements(pyproject, Path.cwd(), Path(os.environ['RUNNER_TEMP']), os.environ['SECTION'])
	with Path(os.environ['GITHUB_ENV']).open('a', encoding='utf-8') as appendStream:
		appendStream.write(makeEnvironment(pyproject, os.environ['SECTION']))

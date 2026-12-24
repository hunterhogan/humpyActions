# /// script
# requires-python = ">=3.12"
# dependencies = ["packaging==26.4", "tomlkit==0.15.3", "urllib3==2.8.1", "uv==0.14.0"]
# ///
"""Raise each minimum version in `pyproject.toml` that fails the project's tests.

(AI generated docstring)

The `versionMinimums` action runs this module in the root of a repository. A section is
`dependencies`, one extra, or one dependency group. The module tests each section with the lowest
versions that the section allows, on the lowest version of Python that the section supports. If the
tests fail, a minimum is too low, such as `1.2` in `gauge>=1.2`.

To repair a section, the module first tests the newest versions. If they fail too, a higher minimum
can't help, so the module reports an error and goes to the next section. Otherwise, the module finds
one requirement whose minimum breaks the tests, finds the oldest version of that package that passes,
and writes that version in `pyproject.toml`. The module repeats this search until the section passes.
It raises the build requirements last, and only if they fail with the final minimums of the section.

The process exits with 1 if any section still fails. The module does not commit the new minimums.

Contents
--------
Functions
	commandSucceeds吗
		Run a command and learn whether it succeeds.
	findMinimumTooLow
		Find one requirement whose minimum breaks the tests.
	findVersionOldest
		Find the oldest version of a package with which the tests pass.
	getPythonLowest
		Get the lowest version of Python that the project or a dependency group supports.
	getRequirementsBuild
		Get the build requirements of the project.
	getRequirementsIncluded
		Get the requirements of an extra or a dependency group, and of each section that it includes.
	getRequirementsInstall
		Get the requirements of `dependencies`, each extra, and each dependency group.
	getSectionsIncluded
		Get the sections that one item of a section includes.
	getVersionsOnPyPI
		Get every version of a package that PyPI lists.
	isText吗
		Tell a requirement from a table that includes a dependency group.
	makeConstraintNewest
		Make the constraint that simulates the highest minimum of one requirement.
	makeOverrides
		Make the overrides with which uv uses the project in the working directory.
	markerApplies吗
		Learn whether the marker of a requirement allows a version of Python.
	minimumsPassTests吗
		Learn whether the project's tests pass with the versions that uv resolves.
	namesProject吗
		Learn whether a requirement names the project itself.
	parseVersions
		Read the version of each package from the output of uv.
	raiseMinimum
		Raise the minimum of one requirement in `pyproject.toml`.
	raiseMinimumsDeclared
		Raise the minimums of one list of requirements until the tests pass.
	raiseMinimumsInstall
		Raise the minimums of one section, and then of the build requirements, until the tests pass.
	raiseMinimumsProject
		Raise the minimums of every section of the project in the working directory.
	resolveVersions
		Resolve the versions of one list of requirements with uv.
	versionsPassTests吗
		Learn whether the project's tests pass with exact versions.

Classes
	RequirementsDeclared
		Describe one list of requirements and how uv resolves the versions.
"""
from __future__ import annotations

from bisect import bisect_left
from functools import cache, partial
from itertools import chain, repeat, starmap
from operator import attrgetter, getitem
from packaging.requirements import Requirement
from packaging.specifiers import SpecifierSet
from packaging.utils import canonicalize_name
from packaging.version import Version
from pathlib import Path
from typing import NamedTuple, TYPE_CHECKING, TypeGuard
from uv import find_uv_bin
import logging
import os
import re as regex
#=SIN= `subprocess`: uv, pip, and pytest must run in the environment under test, and uv has no Python API.
# ruff: ignore[suspicious-subprocess-import]
import subprocess
import sys
import sysconfig
import tempfile
import tomlkit
import urllib3

if TYPE_CHECKING:
	from collections.abc import Callable, Mapping, MutableSequence
	from tomlkit import TOMLDocument

logger: logging.Logger = logging.getLogger(__name__)

class RequirementsDeclared(NamedTuple):
	"""Describe one list of requirements and how uv resolves the versions.

	(AI generated docstring)

	The list is `dependencies`, one extra, one dependency group, or the build requirements. The search
	for a minimum changes `resolution` and `boxOfConstraint` to test other versions without a change
	to `pyproject.toml`.

	Attributes
	----------
	boxOfRequirement : MutableSequence[str]
		The list in the content of `pyproject.toml`, so a change to an item changes that content. A
		dependency group can also have items such as `{ include-group = "testing" }`.
	boxOfArgumentUv : tuple[str, ...]
		The arguments that tell `uv pip compile` where the requirements are, such as
		`('pyproject.toml', '--extra', 'plot')`. The argument `-` tells uv to use `boxOfRequirement`.
	pythonLowest : str
		The version of Python for which uv resolves the versions and on which the tests run, such as
		`3.12`.
	resolution : str = 'lowest-direct'
		The resolution strategy of uv. `lowest-direct` chooses the lowest version of each requirement
		in the list, and the newest versions of the packages that those requirements need. `highest`
		chooses the newest version of every package.
	boxOfConstraint : tuple[str, ...] = ()
		The constraints that uv also obeys, such as `gauge>=3.0`. A constraint simulates a higher
		minimum. Empty text has no effect.
	"""

	boxOfRequirement: MutableSequence[str]
	boxOfArgumentUv: tuple[str, ...]
	pythonLowest: str
	resolution: str = 'lowest-direct'
	boxOfConstraint: tuple[str, ...] = ()

def commandSucceeds吗(pathScripts: str, *command: str) -> bool:
	"""Run a command and learn whether it succeeds.

	(AI generated docstring)

	The command succeeds if its exit status is 0. If it fails, the end of its output goes to the log
	at the level `DEBUG`.

	Parameters
	----------
	pathScripts : str
		The folder that goes first on `PATH`, so that the command finds the programs of the
		environment under test.
	*command : str
		The program and its arguments.

	Returns
	-------
	succeeds吗 : bool
		`True` if the exit status is 0.
	"""
	result: subprocess.CompletedProcess[str] = subprocess.run(command, capture_output=True, check=False, encoding='utf-8'
		, errors='replace', env=os.environ | {'PATH': os.pathsep.join((pathScripts, os.environ['PATH']))})
	if result.returncode != 0:
		message: str = f"I received `{result.returncode = }` from `{command = }`: {(result.stdout + result.stderr)[-2000:]}"
		logger.debug(message)
	return result.returncode == 0

def findMinimumTooLow(passTests吗: Callable[[RequirementsDeclared], bool], requirements: RequirementsDeclared
		, boxOfConstraintNewest: tuple[str, ...]) -> int:
	"""Find one requirement whose minimum breaks the tests.

	(AI generated docstring)

	The tests must fail with every minimum and pass with every constraint in `boxOfConstraintNewest`.
	The search gives the first requirements their minimums and the other requirements their newest
	versions, and it moves the boundary between them. It ends at a requirement for which the tests
	pass with the newest version and fail with the minimum. If more than one minimum is too low, the
	search finds one of them.

	Parameters
	----------
	passTests吗 : Callable[[RequirementsDeclared], bool]
		The test, such as `minimumsPassTests吗` with its other parameters filled in.
	requirements : RequirementsDeclared
		The requirements to search. The constraints of each test replace
		`requirements.boxOfConstraint`.
	boxOfConstraintNewest : tuple[str, ...]
		One constraint from `makeConstraintNewest` for each requirement, in the order of the
		requirements.

	Returns
	-------
	次 : int
		The index in `boxOfConstraintNewest` of the requirement whose minimum is too low.
	"""
	def failsAtMinimum吗(次: int) -> bool:
		return not passTests吗(requirements._replace(boxOfConstraint=boxOfConstraintNewest[次 + 1:]))

	return bisect_left(range(len(boxOfConstraintNewest)), x=True, hi=len(boxOfConstraintNewest) - 1, key=failsAtMinimum吗)

def findVersionOldest(pyproject: TOMLDocument, passTests吗: Callable[[RequirementsDeclared], bool]
		, requirements: RequirementsDeclared, requirement: Requirement, lookupVersionNewest: Mapping[str, str]) -> str:
	"""Find the oldest version of a package with which the tests pass.

	(AI generated docstring)

	The search covers the versions on PyPI that `requirement` allows, up to the newest version that uv
	resolved. The tests must fail with the oldest of these versions and pass with the newest. The
	search assumes that if a version passes, each newer version passes too.

	PyPI can list a version that uv can't use, such as a version that its author yanked. Then uv
	chooses the next version, and the result is the version that uv chose.

	Parameters
	----------
	pyproject : TOMLDocument
		The content of `pyproject.toml`.
	passTests吗 : Callable[[RequirementsDeclared], bool]
		The test, such as `minimumsPassTests吗` with its other parameters filled in.
	requirements : RequirementsDeclared
		The requirements to test. Each test adds one constraint for the package to
		`requirements.boxOfConstraint`.
	requirement : Requirement
		The requirement whose minimum is too low.
	lookupVersionNewest : Mapping[str, str]
		The newest version that uv resolved for each package, by normalized name.

	Returns
	-------
	version : str
		The oldest version that passes, such as `23.1`.
	"""
	name: str = canonicalize_name(requirement.name)

	def requireVersion(version: str) -> RequirementsDeclared:
		return requirements._replace(boxOfConstraint=(f"{name}>={version}", *requirements.boxOfConstraint))

	def versionPasses吗(version: str) -> bool:
		return passTests吗(requireVersion(version))

	#=SIN= `sorted`: bisection needs ascending versions, and the Simple API does not promise an order.
	boxOfVersion: list[str] = sorted((requirement.specifier & SpecifierSet(f"<={lookupVersionNewest[name]}"))
		.filter(getVersionsOnPyPI(name)), key=Version)
	version: str = boxOfVersion[bisect_left(boxOfVersion, x=True, lo=1, hi=len(boxOfVersion) - 1, key=versionPasses吗)]
	return parseVersions(resolveVersions(pyproject, requireVersion(version)))[name]

def getPythonLowest(pyproject: TOMLDocument, group: str = '') -> str:
	"""Get the lowest version of Python that the project or a dependency group supports.

	(AI generated docstring)

	A dependency group can need a newer Python than its project. Such a group has its own
	`requires-python` in `[tool.uv.dependency-groups]`. A version sets a lower bound if its operator
	is `>=`, `~=`, or `==`. If `requires-python` has more than one of these operators, only the
	highest version satisfies all of them. If it has no lower bound, such as `<3.15`, the function
	stops with `ValueError`.

	Parameters
	----------
	pyproject : TOMLDocument
		The content of `pyproject.toml`.
	group : str = ''
		The name of a dependency group. Empty text, or a group without its own `requires-python`,
		selects the `requires-python` of the project.

	Returns
	-------
	pythonLowest : str
		The highest of the lower bounds, such as `3.12` for `>=3.12,<4` and `3.13` for `==3.13.*`.
	"""
	lookupGroup = pyproject.get('tool', {}).get('uv', {}).get('dependency-groups', {})
	requiresPython: str = lookupGroup.get(group, pyproject['project'])['requires-python']
	lookupVersion: dict[str, str] = dict(map(attrgetter('operator', 'version'), SpecifierSet(requiresPython.replace('.*', ''))))
	return max(filter(None, map(lookupVersion.get, ('>=', '~=', '=='))), key=Version)

def getRequirementsBuild(pyproject: TOMLDocument, pythonLowest: str) -> RequirementsDeclared:
	"""Get the build requirements of the project.

	(AI generated docstring)

	The build requirements are the list `requires` in `[build-system]`. `uv pip compile` does not read
	them from `pyproject.toml`, so `boxOfArgumentUv` tells uv to use the list itself.

	Parameters
	----------
	pyproject : TOMLDocument
		The content of `pyproject.toml`.
	pythonLowest : str
		The version of Python on which the project is built.

	Returns
	-------
	requirementsBuild : RequirementsDeclared
		The build requirements. The list is empty if `pyproject.toml` does not declare any.
	"""
	return RequirementsDeclared(pyproject.get('build-system', {}).get('requires', []), ('-',), pythonLowest)

def getRequirementsIncluded(pyproject: TOMLDocument, requirements: RequirementsDeclared) -> tuple[MutableSequence[str], ...]:
	"""Get the requirements of an extra or a dependency group, and of each section that it includes.

	(AI generated docstring)

	A dependency group can include another group. An extra or a group can also contain a requirement
	such as `demo[plot]`, which names the project itself and so includes its extra `plot`. An included
	section can include more sections. The result has each section one time, even if sections include
	each other. If a section includes an extra or a group that `pyproject.toml` does not have, the
	function stops with `KeyError`.

	Each list in the result is the list in `pyproject`, not a copy, so you can raise a minimum in the
	section that declares it.

	Parameters
	----------
	pyproject : TOMLDocument
		The content of `pyproject.toml`.
	requirements : RequirementsDeclared
		The section, which `requirements.boxOfArgumentUv` names. If a marker does not allow
		`requirements.pythonLowest`, its requirement includes nothing.

	Returns
	-------
	boxOfGroup : tuple[MutableSequence[str], ...]
		The requirements of the section itself, and then of each section that it includes. The result
		is empty for `dependencies` and for the build requirements.
	"""
	extras = pyproject['project'].get('optional-dependencies', {})
	groups = pyproject.get('dependency-groups', {})
	lookupRequirements: dict[tuple[str, str], MutableSequence[str]] = dict(chain(
		zip(zip(repeat('--extra'), map(canonicalize_name, extras)), extras.values(), strict=True)
		, zip(zip(repeat('--group'), map(canonicalize_name, groups)), groups.values(), strict=True)))
	getSections: Callable[[str | Mapping[str, str]], tuple[tuple[str, str], ...]] = partial(getSectionsIncluded
		, pyproject['project']['name'], requirements.pythonLowest)
	boxOfSection: dict[tuple[str, str], None] = {}
	boxOfSectionNext: dict[tuple[str, str], None] = dict.fromkeys(zip(requirements.boxOfArgumentUv[1:2]
		, map(canonicalize_name, requirements.boxOfArgumentUv[2:]), strict=True))
	while boxOfSection != boxOfSectionNext:
		boxOfSection = boxOfSectionNext
		boxOfSectionNext = boxOfSection | dict.fromkeys(chain.from_iterable(map(getSections
			, chain.from_iterable(map(lookupRequirements.__getitem__, boxOfSection)))))
	return tuple(map(lookupRequirements.__getitem__, boxOfSection))

def getRequirementsInstall(pyproject: TOMLDocument) -> tuple[RequirementsDeclared, ...]:
	"""Get the requirements of `dependencies`, each extra, and each dependency group.

	(AI generated docstring)

	Each section has its own result, because a requirement of one section can hide a minimum of
	another section that is too low.

	Parameters
	----------
	pyproject : TOMLDocument
		The content of `pyproject.toml`.

	Returns
	-------
	boxOfRequirementsInstall : tuple[RequirementsDeclared, ...]
		The requirements of `dependencies`, then of each extra, and then of each dependency group.
		Each group has the version of Python from `getPythonLowest`.
	"""
	extras = pyproject['project'].get('optional-dependencies', {})
	groups = pyproject.get('dependency-groups', {})
	return (RequirementsDeclared(pyproject['project'].get('dependencies', []), ('pyproject.toml',), getPythonLowest(pyproject))
		, *map(RequirementsDeclared, extras.values(), zip(repeat('pyproject.toml'), repeat('--extra'), extras), repeat(getPythonLowest(pyproject)))
		, *map(RequirementsDeclared, groups.values(), zip(repeat('pyproject.toml'), repeat('--group'), groups)
			, map(partial(getPythonLowest, pyproject), groups)))

def getSectionsIncluded(nameProject: str, pythonLowest: str, item: str | Mapping[str, str]) -> tuple[tuple[str, str], ...]:
	"""Get the sections that one item of a section includes.

	(AI generated docstring)

	An item is a requirement or a table such as `{ include-group = "testing" }`. A table includes a
	dependency group. A requirement includes extras only if it names the project itself and its marker
	allows `pythonLowest`.

	Parameters
	----------
	nameProject : str
		The name of the project.
	pythonLowest : str
		The version of Python with which to evaluate the marker.
	item : str | Mapping[str, str]
		The requirement or the table.

	Returns
	-------
	boxOfSection : tuple[tuple[str, str], ...]
		The option of uv and the normalized name of each section, such as `('--extra', 'plot')` or
		`('--group', 'testing')`. The result is empty if the item includes no section.
	"""
	if not isinstance(item, str):
		return (('--group', canonicalize_name(item['include-group'])),)
	requirement: Requirement = Requirement(item)
	if not (namesProject吗(nameProject, item) and markerApplies吗(requirement, pythonLowest)):
		return ()
	#=SIN= `sorted`: `extras` is a set, and its order, which decides the minimum that changes, differs between processes.
	return tuple(zip(repeat('--extra'), sorted(map(canonicalize_name, requirement.extras))))

@cache
def getVersionsOnPyPI(name: str) -> list[str]:
	"""Get every version of a package that PyPI lists.

	(AI generated docstring)

	The versions come from the Simple API of PyPI, which does not promise an order. Each package needs
	only one request, because the function keeps the answer.

	Parameters
	----------
	name : str
		The normalized name of the package.

	Returns
	-------
	boxOfVersion : list[str]
		The versions, including versions that uv can't use, such as yanked versions.
	"""
	return urllib3.request('GET', f"https://pypi.org/simple/{name}/", headers={'Accept': 'application/vnd.pypi.simple.v1+json'}).json()['versions']

def isText吗(item: object) -> TypeGuard[str]:
	"""Tell a requirement from a table that includes a dependency group.

	(AI generated docstring)

	A dependency group can have both kinds of items. A requirement is text, such as `gauge>=1.2`. A
	table is not, such as `{ include-group = "testing" }`.

	Parameters
	----------
	item : object
		An item of a section.

	Returns
	-------
	isText吗 : TypeGuard[str]
		`True` if the item is text.
	"""
	return isinstance(item, str)

def makeConstraintNewest(lookupVersionNewest: Mapping[str, str], pythonLowest: str, item: object) -> str:
	"""Make the constraint that simulates the highest minimum of one requirement.

	(AI generated docstring)

	Some items have no minimum to raise. For such an item, the constraint is empty text, which has no
	effect in uv. So the constraints of a section have the same indexes as its items.

	Parameters
	----------
	lookupVersionNewest : Mapping[str, str]
		The newest version that uv resolved for each package, by normalized name.
	pythonLowest : str
		The version of Python with which to evaluate the marker of the requirement.
	item : object
		The requirement, or a table such as `{ include-group = "testing" }`.

	Returns
	-------
	constraint : str
		The constraint, such as `gauge>=3.0`. It is empty if the item is a table, if the requirement
		does not use the operator `>=`, if uv did not resolve the package, or if the marker does not
		allow `pythonLowest`.
	"""
	if not isinstance(item, str):
		return ''
	requirement: Requirement = Requirement(item)
	name: str = canonicalize_name(requirement.name)
	minimumApplies吗: bool = ('>=' in map(attrgetter('operator'), requirement.specifier)
		and name in lookupVersionNewest
		and markerApplies吗(requirement, pythonLowest))
	if not minimumApplies吗:
		return ''
	return f"{name}>={lookupVersionNewest[name]}"

def makeOverrides(pyproject: TOMLDocument, requirements: RequirementsDeclared) -> str:
	"""Make the overrides with which uv uses the project in the working directory.

	(AI generated docstring)

	A section can contain a requirement such as `demo[plot]`, which names the project itself. Without
	an override, uv gets that project from PyPI. An override replaces the whole requirement, so the
	extras and the marker must be in the override too. Otherwise, uv ignores the requirements of the
	extra `plot`.

	Parameters
	----------
	pyproject : TOMLDocument
		The content of `pyproject.toml` in the working directory.
	requirements : RequirementsDeclared
		The section whose requirements uv resolves.

	Returns
	-------
	overrides : str
		One line for the project, and one line for each requirement from `getRequirementsIncluded`
		that names the project, with its extras and its marker.
	"""
	nameProject: str = pyproject['project']['name']
	uri: str = Path.cwd().as_uri()
	return '\n'.join((f"{nameProject} @ {uri}", *map(partial(regex.sub, r'^\s*[\w.-]+\s*(\[[^\]]*\])?[^;]*', rf"{nameProject}\1 @ {uri} ")
		, filter(partial(namesProject吗, nameProject), filter(isText吗, chain.from_iterable(getRequirementsIncluded(pyproject, requirements)))))))

def markerApplies吗(requirement: Requirement, pythonLowest: str) -> bool:
	"""Learn whether the marker of a requirement allows a version of Python.

	(AI generated docstring)

	A marker limits a requirement to some environments, such as `python_version < "3.14"`. The version
	of Python comes from `pythonLowest`. Every other value in the marker, such as `sys_platform`,
	comes from the computer that runs this module.

	Parameters
	----------
	requirement : Requirement
		The requirement.
	pythonLowest : str
		The version of Python, such as `3.12` or `3.12.4`.

	Returns
	-------
	applies吗 : bool
		`True` if the marker allows the version, or if the requirement has no marker.
	"""
	return requirement.marker is None or requirement.marker.evaluate({'python_full_version': pythonLowest
		, 'python_version': '.'.join(pythonLowest.split('.')[:2])})

def minimumsPassTests吗(pyproject: TOMLDocument, requirementsInstall: RequirementsDeclared, requirementsBuild: RequirementsDeclared) -> bool:
	"""Learn whether the project's tests pass with the versions that uv resolves.

	(AI generated docstring)

	uv resolves the two lists of requirements separately, because the build requirements are only for
	the build of the project. Then `versionsPassTests吗` tests the versions.

	Parameters
	----------
	pyproject : TOMLDocument
		The content of `pyproject.toml`. If it has a dependency group named `testing`, the test also
		installs that group.
	requirementsInstall : RequirementsDeclared
		The requirements of one section. Its `pythonLowest` is the version of Python for the test.
	requirementsBuild : RequirementsDeclared
		The build requirements.

	Returns
	-------
	passTests吗 : bool
		`True` if uv resolves both lists and the tests pass.
	"""
	return versionsPassTests吗(requirementsInstall.pythonLowest, resolveVersions(pyproject, requirementsInstall)
		, resolveVersions(pyproject, requirementsBuild), groupTesting吗='testing' in pyproject.get('dependency-groups', {}))

def namesProject吗(nameProject: str, item: str) -> bool:
	"""Learn whether a requirement names the project itself.

	(AI generated docstring)

	A requirement can spell the name in another way, such as `sensor-kit` for `Sensor.Kit`, so the
	comparison uses normalized names.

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
	return canonicalize_name(Requirement(item).name) == canonicalize_name(nameProject)

def parseVersions(versions: str | None) -> dict[str, str]:
	"""Read the version of each package from the output of uv.

	(AI generated docstring)

	A line such as `gauge==1.10` gives a version. A package from a URL has no version in the output,
	so the result does not have that package.

	Parameters
	----------
	versions : str | None
		The output from `resolveVersions`. `None` means that uv could not resolve the versions.

	Returns
	-------
	lookupVersion : dict[str, str]
		The version of each package, by normalized name. The result is empty if `versions` is `None`.
	"""
	return dict(regex.findall(r'^([\w.-]+)==(\S+)', versions or '', regex.MULTILINE))

def raiseMinimum(pyproject: TOMLDocument, boxOfRequirement: MutableSequence[str], 次: int, version: str) -> None:
	"""Raise the minimum of one requirement in `pyproject.toml`.

	(AI generated docstring)

	The new minimum replaces the version after the first `>=` in the requirement. The function changes
	the requirement in `pyproject`, and then writes `pyproject` to `pyproject.toml` in the working
	directory. The rest of the file, such as its comments and its line endings, stays the same.

	Parameters
	----------
	pyproject : TOMLDocument
		The content of `pyproject.toml`.
	boxOfRequirement : MutableSequence[str]
		The list in `pyproject` that has the requirement. A copy of the list would not change the
		file.
	次 : int
		The index of the requirement in `boxOfRequirement`.
	version : str
		The new minimum version.
	"""
	requirement: str = boxOfRequirement[次]
	boxOfRequirement[次] = regex.sub(r'>=\s*[^\s,;)]+', f">={version}", requirement, count=1)
	Path('pyproject.toml').write_text(tomlkit.dumps(pyproject), encoding='utf-8', newline='')
	message: str = f"I raised `{requirement}` to `{boxOfRequirement[次]}`."
	logger.info(message)

def raiseMinimumsDeclared(pyproject: TOMLDocument, passTests吗: Callable[[RequirementsDeclared], bool]
		, requirements: RequirementsDeclared) -> bool:
	"""Raise the minimums of one list of requirements until the tests pass.

	(AI generated docstring)

	If the tests fail with the declared minimums, they must pass with the newest versions, or a higher
	minimum can't help. Then each search finds one minimum that is too low and raises it in
	`pyproject.toml`, and the searches repeat until the tests pass.

	The list of a dependency group or an extra can include other sections. The search covers the
	requirements of those sections too, and it raises a minimum in the section that declares it.

	Parameters
	----------
	pyproject : TOMLDocument
		The content of `pyproject.toml`.
	passTests吗 : Callable[[RequirementsDeclared], bool]
		The test, such as `minimumsPassTests吗` with its other parameters filled in.
	requirements : RequirementsDeclared
		The list of requirements.

	Returns
	-------
	succeeds吗 : bool
		`True` if the tests pass with the final minimums. `False` if the tests fail with the newest
		versions too. In that case, the function logs an error and does not change a minimum.
	"""
	if passTests吗(requirements):
		return True

	lookupVersionNewest: dict[str, str] = parseVersions(resolveVersions(pyproject, requirements._replace(resolution='highest')))
	boxOfGroup: tuple[MutableSequence[str], ...] = getRequirementsIncluded(pyproject, requirements) or (requirements.boxOfRequirement,)
	boxOfPlace: tuple[tuple[MutableSequence[str], int], ...] = tuple(chain.from_iterable(map(zip, map(repeat, boxOfGroup), map(range, map(len, boxOfGroup)))))
	boxOfConstraintNewest: tuple[str, ...] = tuple(map(partial(makeConstraintNewest, lookupVersionNewest, requirements.pythonLowest)
		, starmap(getitem, boxOfPlace)))
	if not passTests吗(requirements._replace(boxOfConstraint=boxOfConstraintNewest)):
		message: str = f"I did not raise the minimums of `{requirements.boxOfArgumentUv = }`, because the newest versions fail too."
		logger.error(message)
		return False

	while not passTests吗(requirements):
		次: int = findMinimumTooLow(passTests吗, requirements, boxOfConstraintNewest)
		raiseMinimum(pyproject, *boxOfPlace[次], findVersionOldest(pyproject, passTests吗
			, requirements._replace(boxOfConstraint=boxOfConstraintNewest[次 + 1:])
			, Requirement(getitem(*boxOfPlace[次])), lookupVersionNewest))
	return True

def raiseMinimumsInstall(pyproject: TOMLDocument, requirementsInstall: RequirementsDeclared) -> bool:
	"""Raise the minimums of one section, and then of the build requirements, until the tests pass.

	(AI generated docstring)

	The search for the minimums of the section uses the newest build requirements, so that a build
	requirement whose minimum is too low can't make the search fail. After that search, the function
	tests the build requirements with the final minimums of the section, and raises a minimum of the
	build requirements only if that test fails.

	Parameters
	----------
	pyproject : TOMLDocument
		The content of `pyproject.toml`.
	requirementsInstall : RequirementsDeclared
		The requirements of the section, from `getRequirementsInstall`.

	Returns
	-------
	succeeds吗 : bool
		`True` if the tests pass with the final minimums.
	"""
	requirementsBuild: RequirementsDeclared = getRequirementsBuild(pyproject, requirementsInstall.pythonLowest)
	return (minimumsPassTests吗(pyproject, requirementsInstall, requirementsBuild)
		or (raiseMinimumsDeclared(pyproject, partial(minimumsPassTests吗, pyproject
				, requirementsBuild=requirementsBuild._replace(resolution='highest')), requirementsInstall)
			and raiseMinimumsDeclared(pyproject, partial(minimumsPassTests吗, pyproject, requirementsInstall), requirementsBuild)))

def raiseMinimumsProject() -> bool:
	"""Raise the minimums of every section of the project in the working directory.

	(AI generated docstring)

	The function reads `pyproject.toml` once and changes the file each time that it raises a minimum.
	If one section can't pass, the function continues with the next section.

	Returns
	-------
	succeeds吗 : bool
		`True` if the tests of every section pass with the final minimums.
	"""
	pyproject: TOMLDocument = tomlkit.parse(Path('pyproject.toml').read_bytes())
	return all(tuple(map(partial(raiseMinimumsInstall, pyproject), getRequirementsInstall(pyproject))))

def resolveVersions(pyproject: TOMLDocument, requirements: RequirementsDeclared) -> str | None:
	"""Resolve the versions of one list of requirements with uv.

	(AI generated docstring)

	uv reads `pyproject.toml` in the working directory, except for the build requirements. The result
	leaves out the project itself, because `versionsPassTests吗` installs the project from the working
	directory. If uv can't resolve the versions, its message goes to the log at the level `DEBUG`.

	Parameters
	----------
	pyproject : TOMLDocument
		The content of `pyproject.toml`.
	requirements : RequirementsDeclared
		The list of requirements, with the resolution strategy and the constraints.

	Returns
	-------
	versions : str | None
		One line for each package, such as `gauge==1.10`. `None` if uv fails, such as when no versions
		satisfy the requirements and the constraints.
	"""
	nameProject: str = pyproject['project']['name']
	with tempfile.TemporaryDirectory() as pathTemporary:
		pathFilenameConstraints: Path = Path(pathTemporary, 'constraints.txt')
		pathFilenameConstraints.write_text('\n'.join(requirements.boxOfConstraint), encoding='utf-8')
		pathFilenameOverrides: Path = Path(pathTemporary, 'overrides.txt')
		pathFilenameOverrides.write_text(makeOverrides(pyproject, requirements), encoding='utf-8')
		result: subprocess.CompletedProcess[str] = subprocess.run((find_uv_bin(), 'pip', 'compile', *requirements.boxOfArgumentUv
			, '--python-version', requirements.pythonLowest, '--resolution', requirements.resolution
			, '--constraints', os.fspath(pathFilenameConstraints), '--overrides', os.fspath(pathFilenameOverrides)
			, '--no-emit-package', nameProject, '--no-annotate', '--no-header', '--quiet')
			, capture_output=True, check=False, encoding='utf-8', input='\n'.join(map(str, requirements.boxOfRequirement)))
	if result.returncode != 0:
		message: str = f"I could not resolve `{requirements = }`: {result.stderr.strip()}"
		logger.debug(message)
		return None
	return result.stdout

@cache
def versionsPassTests吗(pythonLowest: str, versions: str | None, versionsBuild: str | None, *, groupTesting吗: bool) -> bool:
	"""Learn whether the project's tests pass with exact versions.

	(AI generated docstring)

	The test makes a temporary environment and follows the steps of the job `minimum-versions` in
	`dependencyTests.yml`. It builds and installs the project in the working directory, installs the
	versions, runs `pip check`, and runs pytest. If the project has no file named `test_*.py`, the
	test proves only that the versions install together.

	The function keeps each answer, so it tests the same versions only one time.

	Parameters
	----------
	pythonLowest : str
		The version of Python for the environment.
	versions : str | None
		The versions to install, from `resolveVersions`.
	versionsBuild : str | None
		The versions of the build requirements, from `resolveVersions`.
	groupTesting吗 : bool
		Whether to install the dependency group `testing`, which usually has pytest.

	Returns
	-------
	passTests吗 : bool
		`True` if every step succeeds. `False` if a step fails, or if `versions` or `versionsBuild` is
		`None`.
	"""
	if versions is None or versionsBuild is None:
		return False
	with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as pathTemporary:
		pathFilenameVersions: Path = Path(pathTemporary, 'versions.txt')
		pathFilenameVersions.write_text(versions, encoding='utf-8')
		pathFilenameVersionsBuild: Path = Path(pathTemporary, 'versionsBuild.txt')
		pathFilenameVersionsBuild.write_text(versionsBuild, encoding='utf-8')
		pathEnvironment: str = os.fspath(Path(pathTemporary, 'environment'))
		pathScripts: str = sysconfig.get_path('scripts', 'venv', vars={'base': pathEnvironment})
		python: str = os.fspath(Path(pathScripts, 'python'))
		succeeds吗: Callable[..., bool] = partial(commandSucceeds吗, pathScripts)
		pipInstalls吗: Callable[..., bool] = partial(succeeds吗, python, '-m', 'pip', 'install')
		return (succeeds吗(find_uv_bin(), 'venv', '--seed', '--python', pythonLowest, pathEnvironment)
			and pipInstalls吗('pip>=25.3')
			and pipInstalls吗('--no-deps', '--build-constraint', os.fspath(pathFilenameVersionsBuild), '--editable', '.')
			and pipInstalls吗('--no-deps', '--requirement', os.fspath(pathFilenameVersions))
			and (not groupTesting吗 or pipInstalls吗('--constraint', os.fspath(pathFilenameVersions), '--group', 'testing'))
			and succeeds吗(python, '-m', 'pip', 'check')
			and (not any(Path.cwd().rglob('test_*.py')) or succeeds吗(python, '-m', 'pytest')))

if __name__ == '__main__':
	logging.basicConfig(format='%(levelname)s %(message)s', level=logging.INFO)
	sys.exit(not raiseMinimumsProject())

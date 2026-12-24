# /// script
# requires-python = ">=3.12"
# dependencies = ["packaging==26.4", "tomlkit==0.15.3", "urllib3==2.8.1", "uv==0.14.0"]
# ///
# ruff: file-ignore[undocumented-public-class, undocumented-public-function]
"""Raise each minimum version in `pyproject.toml` that fails the project's tests."""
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
	boxOfRequirement: MutableSequence[str]
	boxOfArgumentUv: tuple[str, ...]
	pythonLowest: str
	resolution: str = 'lowest-direct'
	boxOfConstraint: tuple[str, ...] = ()

def commandSucceeds吗(pathScripts: str, *command: str) -> bool:
	result: subprocess.CompletedProcess[str] = subprocess.run(command, capture_output=True, check=False, encoding='utf-8'
		, errors='replace', env=os.environ | {'PATH': os.pathsep.join((pathScripts, os.environ['PATH']))})
	if result.returncode != 0:
		message: str = f"I received `{result.returncode = }` from `{command = }`: {(result.stdout + result.stderr)[-2000:]}"
		logger.debug(message)
	return result.returncode == 0

def findMinimumTooLow(passTests吗: Callable[[RequirementsDeclared], bool], requirements: RequirementsDeclared
		, boxOfConstraintNewest: tuple[str, ...]) -> int:
	def failsAtMinimum吗(次: int) -> bool:
		return not passTests吗(requirements._replace(boxOfConstraint=boxOfConstraintNewest[次 + 1:]))

	return bisect_left(range(len(boxOfConstraintNewest)), x=True, hi=len(boxOfConstraintNewest) - 1, key=failsAtMinimum吗)

def findVersionOldest(pyproject: TOMLDocument, passTests吗: Callable[[RequirementsDeclared], bool]
		, requirements: RequirementsDeclared, requirement: Requirement, lookupVersionNewest: Mapping[str, str]) -> str:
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
	lookupGroup = pyproject.get('tool', {}).get('uv', {}).get('dependency-groups', {})
	requiresPython: str = lookupGroup.get(group, pyproject['project'])['requires-python']
	lookupVersion: dict[str, str] = dict(map(attrgetter('operator', 'version'), SpecifierSet(requiresPython.replace('.*', ''))))
	return max(filter(None, map(lookupVersion.get, ('>=', '~=', '=='))), key=Version)

def getRequirementsBuild(pyproject: TOMLDocument, pythonLowest: str) -> RequirementsDeclared:
	return RequirementsDeclared(pyproject.get('build-system', {}).get('requires', []), ('-',), pythonLowest)

def getRequirementsIncluded(pyproject: TOMLDocument, requirements: RequirementsDeclared) -> tuple[MutableSequence[str], ...]:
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
	extras = pyproject['project'].get('optional-dependencies', {})
	groups = pyproject.get('dependency-groups', {})
	return (RequirementsDeclared(pyproject['project'].get('dependencies', []), ('pyproject.toml',), getPythonLowest(pyproject))
		, *map(RequirementsDeclared, extras.values(), zip(repeat('pyproject.toml'), repeat('--extra'), extras), repeat(getPythonLowest(pyproject)))
		, *map(RequirementsDeclared, groups.values(), zip(repeat('pyproject.toml'), repeat('--group'), groups)
			, map(partial(getPythonLowest, pyproject), groups)))

def getSectionsIncluded(nameProject: str, pythonLowest: str, item: str | Mapping[str, str]) -> tuple[tuple[str, str], ...]:
	if not isinstance(item, str):
		return (('--group', canonicalize_name(item['include-group'])),)
	requirement: Requirement = Requirement(item)
	if not (namesProject吗(nameProject, item) and markerApplies吗(requirement, pythonLowest)):
		return ()
	#=SIN= `sorted`: `extras` is a set, and its order, which decides the minimum that changes, differs between processes.
	return tuple(zip(repeat('--extra'), sorted(map(canonicalize_name, requirement.extras))))

@cache
def getVersionsOnPyPI(name: str) -> list[str]:
	return urllib3.request('GET', f"https://pypi.org/simple/{name}/", headers={'Accept': 'application/vnd.pypi.simple.v1+json'}).json()['versions']

def isText吗(item: object) -> TypeGuard[str]:
	return isinstance(item, str)

def makeConstraintNewest(lookupVersionNewest: Mapping[str, str], pythonLowest: str, item: object) -> str:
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
	nameProject: str = pyproject['project']['name']
	uri: str = Path.cwd().as_uri()
	return '\n'.join((f"{nameProject} @ {uri}", *map(partial(regex.sub, r'^\s*[\w.-]+\s*(\[[^\]]*\])?[^;]*', rf"{nameProject}\1 @ {uri} ")
		, filter(partial(namesProject吗, nameProject), filter(isText吗, chain.from_iterable(getRequirementsIncluded(pyproject, requirements)))))))

def markerApplies吗(requirement: Requirement, pythonLowest: str) -> bool:
	return requirement.marker is None or requirement.marker.evaluate({'python_full_version': pythonLowest
		, 'python_version': '.'.join(pythonLowest.split('.')[:2])})

def minimumsPassTests吗(pyproject: TOMLDocument, requirementsInstall: RequirementsDeclared, requirementsBuild: RequirementsDeclared) -> bool:
	return versionsPassTests吗(requirementsInstall.pythonLowest, resolveVersions(pyproject, requirementsInstall)
		, resolveVersions(pyproject, requirementsBuild), groupTesting吗='testing' in pyproject.get('dependency-groups', {}))

def namesProject吗(nameProject: str, item: str) -> bool:
	return canonicalize_name(Requirement(item).name) == canonicalize_name(nameProject)

def parseVersions(versions: str | None) -> dict[str, str]:
	return dict(regex.findall(r'^([\w.-]+)==(\S+)', versions or '', regex.MULTILINE))

def raiseMinimum(pyproject: TOMLDocument, boxOfRequirement: MutableSequence[str], 次: int, version: str) -> None:
	requirement: str = boxOfRequirement[次]
	boxOfRequirement[次] = regex.sub(r'>=\s*[^\s,;)]+', f">={version}", requirement, count=1)
	Path('pyproject.toml').write_text(tomlkit.dumps(pyproject), encoding='utf-8', newline='')
	message: str = f"I raised `{requirement}` to `{boxOfRequirement[次]}`."
	logger.info(message)

def raiseMinimumsDeclared(pyproject: TOMLDocument, passTests吗: Callable[[RequirementsDeclared], bool]
		, requirements: RequirementsDeclared) -> bool:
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
	requirementsBuild: RequirementsDeclared = getRequirementsBuild(pyproject, requirementsInstall.pythonLowest)
	return (minimumsPassTests吗(pyproject, requirementsInstall, requirementsBuild)
		or (raiseMinimumsDeclared(pyproject, partial(minimumsPassTests吗, pyproject
				, requirementsBuild=requirementsBuild._replace(resolution='highest')), requirementsInstall)
			and raiseMinimumsDeclared(pyproject, partial(minimumsPassTests吗, pyproject, requirementsInstall), requirementsBuild)))

def raiseMinimumsProject() -> bool:
	pyproject: TOMLDocument = tomlkit.parse(Path('pyproject.toml').read_bytes())
	return all(tuple(map(partial(raiseMinimumsInstall, pyproject), getRequirementsInstall(pyproject))))

def resolveVersions(pyproject: TOMLDocument, requirements: RequirementsDeclared) -> str | None:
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

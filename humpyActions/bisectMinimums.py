# /// script
# requires-python = ">=3.12"
# dependencies = ["packaging==26.4", "tomlkit==0.15.3", "uv==0.14.0"]
# ///
# ruff: file-ignore[undocumented-public-function, undocumented-public-module]
from __future__ import annotations

from bisect import bisect_left
from collections import deque
from functools import cache, partial
from itertools import chain, compress, filterfalse, repeat
from operator import attrgetter, getitem, itemgetter
from packaging.requirements import Requirement
from packaging.utils import canonicalize_name
from packaging.version import Version
from pathlib import Path
from tempfile import TemporaryDirectory
from tomlkit.toml_file import TOMLFile
from typing import Any, TYPE_CHECKING
from urllib.request import urlopen
from uv import find_uv_bin
import json
import os
import re as regex
#=SIN= `subprocess`: only the command lines of uv, pip, and pytest resolve, install, and test in another Python.
# ruff: ignore[suspicious-subprocess-import]
import subprocess
import sys
import sysconfig

if TYPE_CHECKING:
	from collections.abc import Callable, Collection, Iterable, Mapping, MutableSequence
	from humpyActions.theTypes import Place, ReleaseFile  # ty: ignore[import-not-found]
	from packaging.utils import NormalizedName
	from tomlkit import TOMLDocument
	from typing import TypeGuard

#================== Requirements of `pyproject.toml` ==============================================

def findExtras(boxOfRequirements: Iterable[Iterable[object]], project: str) -> list[NormalizedName]:
	boxOfRequirement: Iterable[Requirement] = map(Requirement, filter(isText吗, chain.from_iterable(boxOfRequirements)))
	boxOfExtras: Iterable[set[str]] = map(attrgetter('extras'), filter(partial(isProject吗, project), boxOfRequirement))
	#=SIN= `sorted`: `extras` is a set, and its order, which decides the minimum that changes, differs between processes.
	return sorted(set(map(canonicalize_name, chain.from_iterable(boxOfExtras))))

def findPlaces(boxOfRequirements: Collection[MutableSequence[str]], project: str, python: str) -> dict[NormalizedName, Place]:
	boxOfPlace: tuple[Place, ...] = tuple(filter(partial(needsRelease吗, canonicalize_name(project), python)
		, chain.from_iterable(map(zip, map(repeat, boxOfRequirements), map(range, map(len, boxOfRequirements))))))
	return dict(zip(map(canonicalize_name, map(attrgetter('name'), map(getRequirement, boxOfPlace))), boxOfPlace, strict=True))

def findRequirements(pyproject: dict[str, Any], section: str) -> list[MutableSequence[str]]:
	listRequirements: list[MutableSequence[str]] = [pyproject['project'].get('dependencies', [])]
	kind, _separator, name = section.partition(' ')
	if kind == '--extra':
		listRequirements.append(pyproject['project']['optional-dependencies'][name])
	if kind == '--group':
		listGroups: list[str] = [name]
		while listGroups:
			listRequirements.insert(1, pyproject['dependency-groups'][listGroups.pop()])
			listGroups.extend(map(itemgetter('include-group'), filterfalse(isText吗, listRequirements[1])))
	lookupExtra: dict[str, MutableSequence[str]] = pyproject['project'].get('optional-dependencies', {})
	lookupExtra = dict(zip(map(canonicalize_name, lookupExtra), map(lookupExtra.__getitem__, lookupExtra), strict=True))
	listExtras: list[NormalizedName] = []
	while boxOfExtra := tuple(filterfalse(listExtras.__contains__, findExtras(listRequirements, pyproject['project']['name']))):
		listExtras.extend(boxOfExtra)
		listRequirements[1:1] = map(lookupExtra.__getitem__, boxOfExtra)
	return listRequirements

def findSections(pyproject: dict[str, Any]) -> list[str]:
	return ['', *map('--extra {}'.format, pyproject['project'].get('optional-dependencies', {}))
		, *map('--group {}'.format, pyproject.get('dependency-groups', {}))]

def getPython(pyproject: dict[str, Any], section: str) -> str:
	lookupGroup: dict[str, dict[str, str]] = pyproject.get('tool', {}).get('uv', {}).get('dependency-groups', {})
	requiresPython: str = lookupGroup.get(section.removeprefix('--group '), {}).get('requires-python', pyproject['project']['requires-python'])
	return regex.findall(r'[>~=]=\s*(\d+(?:\.\d+)*)', requiresPython)[0]

def getRequirement(place: Place) -> Requirement:
	return Requirement(getitem(*place))

def needsRelease吗(project: NormalizedName, python: str, place: Place) -> bool:
	if not isText吗(getitem(*place)):
		return False
	requirement: Requirement = getRequirement(place)
	return (requirement.url is None and canonicalize_name(requirement.name) != project
		and (requirement.marker is None or requirement.marker.evaluate({'python_full_version': python
			, 'python_version': '.'.join(python.split('.')[:2])})))

def isProject吗(project: str, requirement: Requirement) -> bool:
	return canonicalize_name(requirement.name) == canonicalize_name(project)

def isText吗(item: object) -> TypeGuard[str]:
	return isinstance(item, str)

def setMinimum(place: Place, release: Version) -> None:
	before: str = getitem(*place)
	specifiers, separator, marker = before.partition(';')
	if '>=' in specifiers:
		specifiers = regex.sub(r'>=\s*[^\s,)]+', f">={release.public}", specifiers, count=1)
	else:
		comma: str = ',' * bool(getRequirement(place).specifier)
		specifiers = regex.sub(r'^\s*[\w.-]+(\s*\[[^\]]*\])?\s*\(?', rf"\g<0>>={release.public}{comma}", specifiers)
	listRequirements, 次 = place
	listRequirements[次] = f"{specifiers}{separator}{marker}"
	message: str = f"I changed `{before}` to `{listRequirements[次]}`.\n"
	sys.stdout.write(message)

def setMinimums(lookupPlace: Mapping[NormalizedName, Place], lookupMinimum: Mapping[NormalizedName, Version]) -> None:
	deque(map(setMinimum, map(lookupPlace.__getitem__, lookupMinimum), lookupMinimum.values()), maxlen=0)

#================== Releases on PyPI ==============================================================

def findReleases(requirement: Requirement) -> list[Version]:
	lookupReleaseFiles: dict[str, list[ReleaseFile]] = getReleases(canonicalize_name(requirement.name))
	#=SIN= `sorted`: a bisection needs the order of the versions, and PyPI gives the order of their text.
	return sorted(map(Version, requirement.specifier.filter(compress(lookupReleaseFiles, map(isInstallable吗, lookupReleaseFiles.values())))))

@cache
def getReleases(name: NormalizedName) -> dict[str, list[ReleaseFile]]:
	with urlopen(f"https://pypi.org/pypi/{name}/json") as response:
		return json.load(response)['releases']

def isInstallable吗(boxOfReleaseFile: Iterable[ReleaseFile]) -> bool:
	return not all(map(itemgetter('yanked'), boxOfReleaseFile))

#================== Resolutions by uv =============================================================

def getPins(resolution: str) -> dict[NormalizedName, Version]:
	boxOfRequirement: tuple[Requirement, ...] = tuple(filter(attrgetter('specifier'), map(Requirement, resolution.splitlines())))
	return dict(zip(map(canonicalize_name, map(attrgetter('name'), boxOfRequirement))
		, map(Version, map(attrgetter('version'), chain.from_iterable(map(attrgetter('specifier'), boxOfRequirement)))), strict=True))

def resolve(pathTemporary: Path, project: str, python: str, boxOfSource: tuple[str, ...], strategy: str, boxOfPin: Iterable[str]) -> str | None:
	process: subprocess.CompletedProcess[str] = subprocess.run((find_uv_bin(), 'pip', 'compile', *boxOfSource, '--resolution', strategy
		, '--python-version', python, '--constraints', '-', '--overrides', os.fspath(pathTemporary / 'overrides.txt')
		, '--no-emit-package', project, '--no-annotate', '--no-header', '--quiet')
		, capture_output=True, check=False, encoding='utf-8', input='\n'.join(boxOfPin))
	if process.returncode:
		reportFailure(process)
		return None
	return process.stdout

def writeRequirements(pyproject: dict[str, Any], pathRepository: Path, pathTemporary: Path, section: str) -> None:
	(pathTemporary / 'build.in').write_text('\n'.join(pyproject['build-system']['requires']), encoding='utf-8')
	listExtras: list[NormalizedName] = findExtras(findRequirements(pyproject, section), pyproject['project']['name'])
	extras: str = f"[{','.join(listExtras)}]" * bool(listExtras)
	(pathTemporary / 'overrides.txt').write_text(f"{pyproject['project']['name']}{extras} @ {pathRepository.as_uri()}", encoding='utf-8')

#================== Tests of a resolution =========================================================

def passes吗(python: str, testing: str, resolution: str | None, resolutionBuild: str | None) -> bool:
	return resolution is not None and resolutionBuild is not None and runTests(python, testing, resolution, resolutionBuild)

def reportFailure(process: subprocess.CompletedProcess[str]) -> None:
	message: str = (f"::group::I received `{process.returncode = }` from `{' '.join(process.args)}`.\n"
		f"{(process.stdout + process.stderr)[-4000:]}\n::endgroup::\n")
	sys.stdout.write(message)

@cache
def runTests(python: str, testing: str, resolution: str, resolutionBuild: str) -> bool:
	with TemporaryDirectory(ignore_cleanup_errors=True) as pathTemporary:
		pathFilenameSection: Path = Path(pathTemporary, 'section.txt')
		pathFilenameSection.write_text(resolution, encoding='utf-8')
		pathFilenameBuild: Path = Path(pathTemporary, 'build.txt')
		pathFilenameBuild.write_text(resolutionBuild, encoding='utf-8')
		pathScripts: str = sysconfig.get_path('scripts', 'venv', vars={'base': pathTemporary})
		runModule: tuple[str, str] = (os.fspath(Path(pathScripts, 'python')), '-m')
		install: tuple[str, ...] = (*runModule, 'pip', 'install')
		boxOfInstallTesting: tuple[tuple[str, ...], ...] = ((*install, '--constraint', os.fspath(pathFilenameSection), *testing.split()),)
		boxOfPytest: tuple[tuple[str, ...], ...] = ((*runModule, 'pytest'),)
		return all(map(partial(succeeds吗, pathScripts), (
			(find_uv_bin(), 'venv', '--quiet', '--allow-existing', '--seed', '--python', python, pathTemporary)
			, (*install, '--no-deps', '--build-constraint', os.fspath(pathFilenameBuild), '--editable', '.')
			, (*install, '--no-deps', '--requirement', os.fspath(pathFilenameSection))
			, *boxOfInstallTesting * bool(testing)
			, (*runModule, 'pip', 'check')
			, *boxOfPytest * any(Path().rglob('test_*.py')))))

def succeeds吗(pathScripts: str, command: tuple[str, ...]) -> bool:
	process: subprocess.CompletedProcess[str] = subprocess.run(command, capture_output=True, check=False, encoding='utf-8', errors='replace'
		, env=os.environ | {'PATH': os.pathsep.join((pathScripts, os.environ['PATH']))})
	if process.returncode:
		reportFailure(process)
	return not process.returncode

#================== Minimums ======================================================================

def bisectMinimums(lookupPlace: Mapping[NormalizedName, Place], resolve: Callable[[str, Iterable[str]], str | None]
		, test: Callable[[str | None], bool]) -> dict[NormalizedName, Version]:
	lookupOldest: dict[NormalizedName, Version] = (getPins(resolve('lowest-direct', ()) or '')
		or dict(zip(lookupPlace, map(itemgetter(0), map(findReleases, map(getRequirement, lookupPlace.values()))), strict=True)))
	boxOfName: tuple[NormalizedName, ...] = tuple(filter(lookupOldest.__contains__, lookupPlace))
	listPins: list[str] = [*map(makePin, boxOfName, map(lookupOldest.__getitem__, boxOfName))]
	lookupMinimum: dict[NormalizedName, Version] = {}
	testPins: Callable[[Iterable[str]], bool] = partial(passesPins吗, resolve, test)
	free: int = len(listPins)
	while free and not testPins(listPins):
		free = bisect_left(tuple(map(listPins.__getitem__, map(slice, range(free), repeat(None)))), x=True, lo=1, key=testPins) - 1
		name: NormalizedName = boxOfName[free]
		listPinsHeld: list[str] = listPins[free + 1:]
		releaseNewest: Version = getPins(resolve('highest', listPinsHeld) or '')[name]
		boxOfRelease: tuple[Version, ...] = tuple(filter(lookupOldest[name].__lt__, filter(releaseNewest.__gt__
			, findReleases(getRequirement(lookupPlace[name])))))
		lookupMinimum[name] = (*boxOfRelease, releaseNewest)[bisect_left(tuple(map(listPinsHeld.__add__
			, map(list, zip(map(partial(makePin, name), boxOfRelease), strict=True)))), x=True, key=testPins)]
		listPins[free] = makePin(name, lookupMinimum[name])
	return lookupMinimum

def correctMinimums(pathTemporary: Path, project: str, testing: str, section: str) -> bool:
	filePyproject: TOMLFile = TOMLFile('pyproject.toml')
	pyproject: TOMLDocument = filePyproject.read()
	writeRequirements(pyproject, Path.cwd(), pathTemporary, section)
	python: str = getPython(pyproject, section)
	resolveSection: Callable[[str, Iterable[str]], str | None] = partial(resolve, pathTemporary, project, python, ('pyproject.toml', *section.split()))
	resolveBuild: Callable[[str, Iterable[str]], str | None] = partial(resolve, pathTemporary, project, python, (os.fspath(pathTemporary / 'build.in'),))
	test: Callable[..., bool] = partial(passes吗, python, testing)

	if test(resolveSection('lowest-direct', ()), resolveBuild('lowest-direct', ())):
		return True
	resolutionBuild: str | None = resolveBuild('highest', ())
	if not test(resolveSection('highest', ()), resolutionBuild):
		message: str = f"I did not change the minimums of `{section = }`, because its newest releases fail too.\n"
		sys.stdout.write(message)
		return False

	lookupPlace: dict[NormalizedName, Place] = findPlaces(findRequirements(pyproject, section), project, python)
	setMinimums(lookupPlace, bisectMinimums(lookupPlace, resolveSection, partial(test, resolutionBuild=resolutionBuild)))
	filePyproject.write(pyproject)

	lookupPlace = findPlaces((pyproject['build-system']['requires'],), project, python)
	setMinimums(lookupPlace, bisectMinimums(lookupPlace, resolveBuild, partial(test, resolveSection('lowest-direct', ()))))
	filePyproject.write(pyproject)
	writeRequirements(pyproject, Path.cwd(), pathTemporary, section)

	success吗: bool = test(resolveSection('lowest-direct', ()), resolveBuild('lowest-direct', ()))
	message = f"The minimums of `{section = }` now have `{success吗 = }`.\n"
	sys.stdout.write(message)
	return success吗

def makePin(name: str, release: Version) -> str:
	return f"{name}=={release}"

def passesPins吗(resolve: Callable[[str, Iterable[str]], str | None], test: Callable[[str | None], bool], boxOfPin: Iterable[str]) -> bool:
	return test(resolve('highest', boxOfPin))

if __name__ == '__main__':
	with TemporaryDirectory() as pathTemporary:
		pyproject: dict[str, Any] = TOMLFile('pyproject.toml').read()
		sys.exit(not all([*map(partial(correctMinimums, Path(pathTemporary), pyproject['project']['name']
			, '--group testing' * ('testing' in pyproject.get('dependency-groups', {}))), findSections(pyproject))]))

"""Test the search for the oldest versions that pass.

(AI generated docstring)

Real uv resolves the versions. The job `raise-minimum` of `actionTests.yml` covers what these tests replace: the list of
versions on PyPI, and the environment in which the tests of a project run.
"""
from __future__ import annotations

from humpyActions.tests import assertEqualTo
from humpyActions.tests.dataSamples.pyprojects import pyprojectSensorKit, pyprojectSensors
from humpyActions.versionMinimums import (
	commandSucceeds吗, findMinimumTooLow, getPythonLowest, getRequirementsBuild, getRequirementsIncluded, getRequirementsInstall,
	makeConstraintNewest, parseVersions, raiseMinimum, raiseMinimumsProject, RequirementsDeclared, resolveVersions, versionsPassTests吗)
from hunterMakesPy import raiseIfNone
from typing import TYPE_CHECKING
import pytest
import sys
import tomlkit

if TYPE_CHECKING:
	from pathlib import Path

@pytest.mark.parametrize('command, expected', (
	pytest.param('raise SystemExit(0)', True, id='exit0'),
	pytest.param('raise SystemExit(13)', False, id='exit13'),
	pytest.param(r'import sys; sys.stdout.buffer.write(b"\xff")', True, id='outputNotUTF8'),
	pytest.param('import os; raise SystemExit(os.environ["PATH"].split(os.pathsep)[0] != "scriptsSensors")', True, id='pathScriptsFirst'),
))
def test_commandSucceeds吗(command: str, expected: bool) -> None:
	assert commandSucceeds吗('scriptsSensors', sys.executable, '-c', command) is expected, f'{commandSucceeds吗.__name__}({command!r}) should return {expected}.'

@pytest.mark.parametrize('boxOfConstraintNewest, expected', (
	pytest.param(('gauge>=3.0',), 0, id='one-gauge'),
	pytest.param((constraintsFour := ('dial>=2.0', 'gauge>=3.0', 'probe>=2.5', 'tester>=3.0')), 0, id='four-dial'),
	pytest.param(constraintsFour, 1, id='four-gauge'),
	pytest.param(constraintsFour, 2, id='four-probe'),
	pytest.param(constraintsFour, 3, id='four-tester'),
	pytest.param(('', 'gauge>=3.0', '', 'tester>=3.0', ''), 1, id='withoutMinimum-gauge'),
	pytest.param(('', 'gauge>=3.0', '', 'tester>=3.0', ''), 3, id='withoutMinimum-tester'),
))
def test_findMinimumTooLow(boxOfConstraintNewest: tuple[str, ...], expected: int) -> None:
	def passTests吗(requirements: RequirementsDeclared) -> bool:
		return boxOfConstraintNewest[expected] in requirements.boxOfConstraint

	requirements: RequirementsDeclared = RequirementsDeclared([], ('pyproject.toml',), '3.12')
	assertEqualTo(findMinimumTooLow(passTests吗, requirements, boxOfConstraintNewest), expected, findMinimumTooLow.__name__, boxOfConstraintNewest)

@pytest.mark.parametrize('requiresPython, expected', (
	pytest.param('>=3.12', '3.12', id='lowerBound'),
	pytest.param('>= 3.12.4', '3.12.4', id='space'),
	pytest.param('>=3.12,<3.15', '3.12', id='upperBoundLast'),
	pytest.param('<3.15,>=3.12', '3.12', id='upperBoundFirst'),
	pytest.param('!=3.13.0,>=3.12', '3.12', id='exclusionFirst'),
	pytest.param('~=3.12', '3.12', id='compatibleRelease'),
	pytest.param('==3.13.*', '3.13', id='equalPrefix'),
	pytest.param('>=3.9,~=3.12', '3.12', id='lowerBoundsTwo'),
))
def test_getPythonLowest(requiresPython: str, expected: str) -> None:
	pyproject: tomlkit.TOMLDocument = tomlkit.parse(f'project = {{ requires-python = "{requiresPython}" }}')
	assertEqualTo(getPythonLowest(pyproject), expected, getPythonLowest.__name__, pyproject)

@pytest.mark.parametrize('pyproject, expected', (
	pytest.param(pyprojectSensors, RequirementsDeclared(['forge>=1.0'], ('-',), '3.12'), id='declared'),
	pytest.param('project = { name = "sensors" }', RequirementsDeclared([], ('-',), '3.12'), id='absent'),
))
def test_getRequirementsBuild(pyproject: str, expected: RequirementsDeclared) -> None:
	assertEqualTo(getRequirementsBuild(tomlkit.parse(pyproject), '3.12'), expected, getRequirementsBuild.__name__, pyproject, '3.12')

@pytest.mark.parametrize('pyproject, boxOfArgumentUv, pythonLowest, expected', (
	pytest.param(pyprojectSensorKit, ('pyproject.toml',), '3.12', (), id='dependencies'),
	pytest.param("""project = { name = "sensors" }
[dependency-groups]
all = [{ include-group = "check-ing" }]
check-ing = [{ include-group = "testing" }]
testing = ["tester>=1.0"]
""", ('pyproject.toml', '--group', 'all'), '3.12', ([{'include-group': 'check-ing'}], [{'include-group': 'testing'}], ['tester>=1.0']), id='groupsNested'),
	pytest.param("""project = { name = "sensors" }
[dependency-groups]
all = [{ include-group = "Check_Ing" }]
check-ing = ["dial>=1.0"]
""", ('pyproject.toml', '--group', 'all'), '3.12', ([{'include-group': 'Check_Ing'}], ['dial>=1.0']), id='groupNotNormalized'),
	pytest.param("""project = { name = "sensors" }
[dependency-groups]
all = [{ include-group = "north" }, { include-group = "south" }]
north = [{ include-group = "testing" }]
south = ["dial>=1.0", { include-group = "testing" }]
testing = ["tester>=1.0"]
""", ('pyproject.toml', '--group', 'all'), '3.12', ([{'include-group': 'north'}, {'include-group': 'south'}], [{'include-group': 'testing'}]
		, ['dial>=1.0', {'include-group': 'testing'}], ['tester>=1.0']), id='groupsTwoPaths'),
	pytest.param("""project = { name = "sensors" }
[dependency-groups]
north = ["dial>=1.0", { include-group = "south" }]
south = [{ include-group = "north" }]
""", ('pyproject.toml', '--group', 'north'), '3.12', (['dial>=1.0', {'include-group': 'south'}], [{'include-group': 'north'}]), id='groupsCircular'),
	pytest.param("""project = { name = "sensors", optional-dependencies = { testing = ["dial>=1.0"] } }
[dependency-groups]
all = [{ include-group = "testing" }]
testing = ["tester>=1.0"]
""", ('pyproject.toml', '--group', 'all'), '3.12', ([{'include-group': 'testing'}], ['tester>=1.0']), id='extraNamedAsGroup'),
	pytest.param(pyprojectSensorKit, ('pyproject.toml', '--extra', 'all'), '3.12'
		, (['sensor-kit[usb,south,Plot.It]'], ['plotter>=1.0'], ['writer>=1.0', 'sensor-kit[north]'], ['probe>=1.0'], ['gauge>=1.2', 'sensor-kit[south]'])
		, id='extrasNested'),
	pytest.param(pyprojectSensorKit, ('pyproject.toml', '--extra', 'south'), '3.12'
		, (['writer>=1.0', 'sensor-kit[north]'], ['gauge>=1.2', 'sensor-kit[south]']), id='extrasCircular'),
	pytest.param(pyprojectSensorKit, ('pyproject.toml', '--group', 'checking'), '3.12'
		, (['tester[south]>=1.0', {'include-group': 'Docs'}], ['SENSOR_KIT [ plot-IT ] (>=0.1)'], ['plotter>=1.0']), id='extraInGroupIncluded'),
	pytest.param(pyprojectSensorKit, ('pyproject.toml', '--group', 'markers'), '3.12'
		, ((boxOfRequirementMarkers := ["sensor-kit[usb]; python_version < '3.10'", "sensor-kit[Plot_It]; python_version >= '3.10'"]), ['plotter>=1.0'])
		, id='markers-python3_12'),
	pytest.param(pyprojectSensorKit, ('pyproject.toml', '--group', 'markers'), '3.9', (boxOfRequirementMarkers, ['probe>=1.0']), id='markers-python3_9'),
))
def test_getRequirementsIncluded(pyproject: str, boxOfArgumentUv: tuple[str, ...], pythonLowest: str, expected: tuple[list[str | dict[str, str]], ...]) -> None:
	requirements: RequirementsDeclared = RequirementsDeclared([], boxOfArgumentUv, pythonLowest)
	assertEqualTo(getRequirementsIncluded(tomlkit.parse(pyproject), requirements), expected, getRequirementsIncluded.__name__, pyproject, requirements)

@pytest.mark.parametrize('pyproject, expected', (
	pytest.param(pyprojectSensors, (
		RequirementsDeclared(['dial>=1.0', 'gauge>=1.2', 'probe<3,>=1.0'], ('pyproject.toml',), '3.12'),
		RequirementsDeclared(['plotter>=1.0'], ('pyproject.toml', '--extra', 'plot'), '3.12'),
		RequirementsDeclared(['tester>=1.0'], ('pyproject.toml', '--group', 'testing'), '3.12'),
		RequirementsDeclared(['writer>=1.0'], ('pyproject.toml', '--group', 'docs'), '3.14'),
	), id='extraAndGroups'),
	pytest.param('project = { requires-python = ">=3.12" }', (RequirementsDeclared([], ('pyproject.toml',), '3.12'),), id='projectOnly'),
))
def test_getRequirementsInstall(pyproject: str, expected: tuple[RequirementsDeclared, ...]) -> None:
	assertEqualTo(getRequirementsInstall(tomlkit.parse(pyproject)), expected, getRequirementsInstall.__name__, pyproject)

@pytest.mark.parametrize('pythonLowest, item, expected', (
	pytest.param('3.12', 'gauge>=1.2', 'gauge>=3.0', id='minimum'),
	pytest.param('3.12', 'gauge<4,>=1.2', 'gauge>=3.0', id='minimumAndMaximum'),
	pytest.param('3.12', 'Thermal_Probe[usb]>=1.0', 'thermal-probe>=2.5', id='nameNotNormalized'),
	pytest.param('3.12', 'gauge', '', id='versionAbsent'),
	pytest.param('3.12', 'gauge==1.2', '', id='versionExact'),
	pytest.param('3.12', 'dial>=1.0', '', id='notResolved'),
	pytest.param('3.12', {'include-group': 'testing'}, '', id='includeGroup'),
	pytest.param('3.12', 'gauge>=1.2; python_version >= "3.12"', 'gauge>=3.0', id='markerApplies'),
	pytest.param('3.12', 'gauge>=1.2; python_version < "3.12"', '', id='markerExcludes'),
	pytest.param('3.12.4', 'gauge>=1.2; python_version == "3.12"', 'gauge>=3.0', id='markerApplies-patch'),
	pytest.param('3.12.4', 'gauge>=1.2; python_full_version < "3.12.4"', '', id='markerExcludes-patch'),
))
def test_makeConstraintNewest(pythonLowest: str, item: object, expected: str) -> None:
	lookupVersionNewest: dict[str, str] = {'gauge': '3.0', 'thermal-probe': '2.5'}
	assertEqualTo(makeConstraintNewest(lookupVersionNewest, pythonLowest, item), expected, makeConstraintNewest.__name__, lookupVersionNewest, pythonLowest, item)

@pytest.mark.parametrize('versions, expected', (
	pytest.param('gauge==1.10\nthermal-probe==2.5.post1\n', {'gauge': '1.10', 'thermal-probe': '2.5.post1'}, id='twoPackages'),
	pytest.param('dial @ git+https://example.com/dial@13ab\ngauge==1.10\n', {'gauge': '1.10'}, id='packageFromURL'),
	pytest.param('', {}, id='empty'),
	pytest.param(None, {}, id='notResolved'),
))
def test_parseVersions(versions: str | None, expected: dict[str, str]) -> None:
	assertEqualTo(parseVersions(versions), expected, parseVersions.__name__, versions)

@pytest.mark.parametrize('pathFilenamePyproject, 次, expected', (
	pytest.param(pyprojectSensors, 1, pyprojectSensors.replace('gauge>=1.2', 'gauge>=2.1'), id='comment'),
	pytest.param(pyprojectSensors, 2, pyprojectSensors.replace('probe<3,>=1.0', 'probe<3,>=2.1'), id='maximumFirst'),
	pytest.param((pyprojectCRLF := pyprojectSensors.replace('\n', '\r\n')), 1, pyprojectCRLF.replace('gauge>=1.2', 'gauge>=2.1'), id='newlineCRLF'),
	pytest.param('project = { dependencies = ["gauge >= 1.2, != 1.3"] }', 0, 'project = { dependencies = ["gauge >=2.1, != 1.3"] }', id='spaces'),
	pytest.param('project = { dependencies = ["gauge[usb] (>=1.2)"] }', 0, 'project = { dependencies = ["gauge[usb] (>=2.1)"] }', id='parentheses'),
	pytest.param('project = { dependencies = ["gauge>=1.2; python_version>=\'3.12\'"] }', 0
		, 'project = { dependencies = ["gauge>=2.1; python_version>=\'3.12\'"] }', id='marker'),
), indirect=['pathFilenamePyproject'])
def test_raiseMinimum(pathFilenamePyproject: Path, 次: int, expected: str) -> None:
	pyproject: tomlkit.TOMLDocument = tomlkit.parse(pathFilenamePyproject.read_bytes())
	raiseMinimum(pyproject, pyproject['project']['dependencies'], 次, '2.1')
	assertEqualTo(pathFilenamePyproject.read_bytes().decode(), expected, raiseMinimum.__name__, pyproject, 次, '2.1')

@pytest.mark.parametrize('pathFilenamePyproject, versionsNeeded, expected, pyprojectRaised', (
	pytest.param(pyprojectSensors, {}, True, pyprojectSensors, id='minimumsPass'),
	pytest.param(pyprojectSensors, {'dial': '>=1.5'}, True, pyprojectSensors.replace('dial>=1.0', 'dial>=1.5'), id='first'),
	pytest.param(pyprojectSensors, {'gauge': '>=1.10'}, True, pyprojectSensors.replace('gauge>=1.2', 'gauge>=1.10'), id='listedOutOfOrder'),
	pytest.param(pyprojectSensors, {'gauge': '>=2.0'}, True, pyprojectSensors.replace('gauge>=1.2', 'gauge>=2.1'), id='listedWithoutWheel'),
	pytest.param(pyprojectSensors, {'gauge': '>=3.0'}, True, pyprojectSensors.replace('gauge>=1.2', 'gauge>=3.0'), id='onlyNewest'),
	pytest.param(pyprojectSensors, {'probe': '>=2.0'}, True, pyprojectSensors.replace('probe<3,>=1.0', 'probe<3,>=2.0'), id='maximum'),
	pytest.param(pyprojectSensors, {'dial': '>=2.0', 'gauge': '>=1.9', 'probe': '>=2.5'}, True
		, pyprojectSensors.replace('dial>=1.0', 'dial>=2.0').replace('gauge>=1.2', 'gauge>=1.9').replace('probe<3,>=1.0', 'probe<3,>=2.5'), id='three'),
	pytest.param(pyprojectSensors, {'plotter': '>=2.0'}, True, pyprojectSensors.replace('plotter>=1.0', 'plotter>=2.0'), id='extra'),
	pytest.param(pyprojectSensors, {'tester': '>=2.0'}, True, pyprojectSensors.replace('tester>=1.0', 'tester>=2.0'), id='group'),
	pytest.param(pyprojectSensors, {'forge': '>=1.5'}, True, pyprojectSensors.replace('forge>=1.0', 'forge>=1.5'), id='build'),
	pytest.param(pyprojectSensors, {'forge': '>=1.5', 'gauge': '>=1.9'}, True
		, pyprojectSensors.replace('forge>=1.0', 'forge>=1.5').replace('gauge>=1.2', 'gauge>=1.9'), id='buildAndDependency'),
	pytest.param(pyprojectSensors, {'gauge': '>=13'}, False, pyprojectSensors, id='newestFails'),
	pytest.param(pyprojectSensors, {'gauge': '>=1.9', 'plotter': '>=13', 'tester': '>=2.0'}, False
		, pyprojectSensors.replace('gauge>=1.2', 'gauge>=1.9').replace('tester>=1.0', 'tester>=2.0'), id='newestExtraFails'),
	pytest.param((pyprojectVersionAbsent := pyprojectSensors.replace('gauge>=1.2', 'gauge>=13')), {}, False, pyprojectVersionAbsent, id='notResolved'),
	pytest.param((pyprojectMarkerExcludes := pyprojectSensors.replace('"dial>=1.0"', '"dial>=1.0; python_version < \'3.12\'"')), {'gauge': '>=1.9'}, True
		, pyprojectMarkerExcludes.replace('gauge>=1.2', 'gauge>=1.9'), id='markerExcludes'),
	pytest.param((pyprojectGroupIncluded := pyprojectSensors.replace('testing = ', 'checking = ["dial>=1.0", { include-group = "testing" }]\ntesting = '))
		, {'tester': '>=2.0'}, True, pyprojectGroupIncluded.replace('tester>=1.0', 'tester>=2.0'), id='groupIncludedEarlier'),
	pytest.param((pyprojectGroupsPython := pyprojectSensors.replace('"writer>=1.0"', '"writer>=1.0", { include-group = "testing" }'))
		, {'tester': '>=2.0; python_version >= "3.14"'}, True, pyprojectGroupsPython.replace('tester>=1.0', 'tester>=2.0'), id='groupNewerPython'),
	pytest.param((pyprojectGroupsCircular := pyprojectSensors.replace('testing = ', 'north = [{ include-group = "south" }]\nsouth = [{ include-group = "north" }]\ntesting = '))
		, {}, False, pyprojectGroupsCircular, id='groupsCircular'),
	pytest.param(pyprojectSensorKit, {'plotter': '>=2.0'}, True, pyprojectSensorKit.replace('plotter>=1.0', 'plotter>=2.0'), id='extraIncludedEarlier'),
	pytest.param(pyprojectSensorKit, {'gauge': '>=1.9', 'writer': '>=2.0'}, True
		, pyprojectSensorKit.replace('gauge>=1.2', 'gauge>=1.9').replace('writer>=1.0', 'writer>=2.0'), id='extrasCircular'),
), indirect=['pathFilenamePyproject', 'versionsNeeded'])
@pytest.mark.usefixtures('versionsNeeded')
def test_raiseMinimumsProject(pathFilenamePyproject: Path, expected: bool, pyprojectRaised: str) -> None:
	succeeds吗: bool = raiseMinimumsProject()
	assertEqualTo(pathFilenamePyproject.read_bytes().decode(), pyprojectRaised, raiseMinimumsProject.__name__)
	assert succeeds吗 is expected, f'{raiseMinimumsProject.__name__}() should return {expected}.'

@pytest.mark.parametrize('pathFilenamePyproject, requirements, expected', (
	pytest.param(pyprojectSensors, (requirementsSensors := RequirementsDeclared([], ('pyproject.toml',), '3.12')), 'dial==1.0\ngauge==1.2\nprobe==1.0\n', id='lowest'),
	pytest.param(pyprojectSensors, requirementsSensors._replace(resolution='highest'), 'dial==2.0\ngauge==3.0\nprobe==2.5\n', id='highest'),
	pytest.param(pyprojectSensors, requirementsSensors._replace(boxOfConstraint=('', 'gauge>=1.3')), 'dial==1.0\ngauge==1.9\nprobe==1.0\n', id='constraint'),
	pytest.param(pyprojectSensors, requirementsSensors._replace(boxOfConstraint=('gauge>=13',)), None, id='constraintUnsatisfiable'),
	pytest.param(pyprojectSensors, requirementsSensors._replace(boxOfArgumentUv=('pyproject.toml', '--extra', 'plot')), 'dial==1.0\ngauge==1.2\nplotter==1.0\nprobe==1.0\n', id='extra'),
	pytest.param(pyprojectSensors, requirementsSensors._replace(boxOfArgumentUv=('pyproject.toml', '--group', 'testing')), 'dial==1.0\ngauge==1.2\nprobe==1.0\ntester==1.0\n', id='group'),
	pytest.param(pyprojectSensors.replace('writer>=1.0', 'sensors[plot]'), requirementsSensors._replace(boxOfArgumentUv=('pyproject.toml', '--group', 'docs'))
		, 'dial==1.0\ngauge==1.2\nplotter==1.0\nprobe==1.0\n', id='groupWithExtraOfProject'),
	pytest.param(pyprojectSensorKit, requirementsSensors._replace(boxOfArgumentUv=('pyproject.toml', '--extra', 'all'))
		, 'dial==1.0\ngauge==1.2\nplotter==1.0\nprobe==1.0\nwriter==1.0\n', id='extrasNested'),
	pytest.param(pyprojectSensorKit, requirementsSensors._replace(boxOfArgumentUv=('pyproject.toml', '--extra', 'south'))
		, 'dial==1.0\ngauge==1.2\nwriter==1.0\n', id='extrasCircular'),
	pytest.param(pyprojectSensorKit, requirementsSensors._replace(boxOfArgumentUv=('pyproject.toml', '--group', 'docs'))
		, 'dial==1.0\nplotter==1.0\n', id='extraNotNormalized'),
	pytest.param(pyprojectSensorKit, requirementsSensors._replace(boxOfArgumentUv=('pyproject.toml', '--group', 'checking'))
		, 'dial==1.0\nplotter==1.0\ntester==1.0\n', id='extraInGroupIncluded'),
	pytest.param(pyprojectSensorKit, requirementsSensors._replace(boxOfArgumentUv=('pyproject.toml', '--group', 'complete'))
		, 'dial==1.0\ngauge==1.2\nplotter==1.0\nprobe==1.0\nwriter==1.0\n', id='extrasNestedInGroup'),
	pytest.param(pyprojectSensorKit, requirementsSensors._replace(boxOfArgumentUv=('pyproject.toml', '--group', 'markers'))
		, 'dial==1.0\nplotter==1.0\n', id='markers'),
	pytest.param(pyprojectSensorKit, requirementsSensors._replace(boxOfArgumentUv=('pyproject.toml', '--group', 'legacy'))
		, 'dial==1.0\ngauge==1.2\nwriter==1.0\n', id='extrasInExtraExcluded'),
	pytest.param(pyprojectSensors, RequirementsDeclared(['forge>=1.5', 'dial'], ('-',), '3.12'), 'dial==1.0\nforge==1.5\n', id='build'),
	pytest.param(pyprojectSensors, RequirementsDeclared([], ('-',), '3.12'), '', id='buildAbsent'),
), indirect=['pathFilenamePyproject'])
def test_resolveVersions(pathFilenamePyproject: Path, requirements: RequirementsDeclared, expected: str | None) -> None:
	pyproject: tomlkit.TOMLDocument = tomlkit.parse(pathFilenamePyproject.read_bytes())
	assertEqualTo(resolveVersions(pyproject, requirements), expected, resolveVersions.__name__, pyproject, requirements)

@pytest.mark.parametrize('pathFilenamePyproject', [pyprojectSensors.replace('writer>=1.0', 'sensors')], indirect=True, ids=['groupWithProject'])
def test_resolveVersionsWithoutProject(pathFilenamePyproject: Path) -> None:
	requirements: RequirementsDeclared = RequirementsDeclared([], ('pyproject.toml', '--group', 'docs'), '3.12')
	versions: str = raiseIfNone(resolveVersions(tomlkit.parse(pathFilenamePyproject.read_bytes()), requirements))
	assert 'sensors @' not in versions, f'{resolveVersions.__name__} should leave out the project, but it returned {versions!r}.'

@pytest.mark.parametrize('versions, versionsBuild', (
	pytest.param(None, 'forge==1.0\n', id='installNotResolved'),
	pytest.param('gauge==1.2\n', None, id='buildNotResolved'),
))
def test_versionsPassTests吗(versions: str | None, versionsBuild: str | None) -> None:
	assert versionsPassTests吗('3.12', versions, versionsBuild, groupTesting吗=False) is False, f'{versionsPassTests吗.__name__}({versions!r}, {versionsBuild!r}) should return False.'

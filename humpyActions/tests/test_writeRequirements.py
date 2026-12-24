"""Test the files and the environment variables with which uv resolves minimum versions.

(AI generated docstring)
"""
from __future__ import annotations

from humpyActions.tests import assertEqualTo
from humpyActions.tests.dataSamples.pyprojects import pyprojectSensorKit
from humpyActions.writeRequirements import getPython, makeEnvironment, writeRequirements
from pathlib import Path
from typing import Any
from uv import find_uv_bin
import pytest
#=SIN= `subprocess`: only the command line of uv resolves versions.
# ruff: ignore[suspicious-subprocess-import]
import subprocess
import tomllib

@pytest.mark.parametrize('requiresPython, expected', (
	pytest.param('>=3.12', '3.12', id='lowerBound'),
	pytest.param('>= 3.12.4', '3.12.4', id='space'),
	pytest.param('>=3.12,<3.15', '3.12', id='upperBoundLast'),
	pytest.param('<3.15,>=3.12', '3.12', id='upperBoundFirst'),
	pytest.param('!=3.13.0,>=3.12', '3.12', id='exclusionFirst'),
	pytest.param('~=3.12', '3.12', id='compatibleRelease'),
	pytest.param('==3.13.*', '3.13', id='equalPrefix'),
	pytest.param('~=3.12,>=3.12.4', '3.12.4', id='lowerBoundsHighestLast'),
	pytest.param('>=3.12.4,~=3.12', '3.12.4', id='lowerBoundsHighestFirst'),
	pytest.param('>=3.9,~=3.12', '3.12', id='lowerBoundsNotText'),
))
def test_getPython(requiresPython: str, expected: str) -> None:
	pyproject: dict[str, Any] = {'project': {'requires-python': requiresPython}}
	assertEqualTo(getPython(pyproject, ''), expected, getPython.__name__, pyproject, '')

@pytest.mark.parametrize('section, expected', (
	pytest.param('', '3.12', id='dependencies'),
	pytest.param('--extra docs', '3.12', id='extraNamedAsGroup'),
	pytest.param('--group testing', '3.12', id='group'),
	pytest.param('--group docs', '3.14', id='groupNewerPython'),
))
def test_getPythonSection(section: str, expected: str) -> None:
	pyproject: dict[str, Any] = {'project': {'requires-python': '>=3.12'}
		, 'tool': {'uv': {'dependency-groups': {'docs': {'requires-python': '>=3.14'}}}}}
	assertEqualTo(getPython(pyproject, section), expected, getPython.__name__, pyproject, section)

@pytest.mark.parametrize('lookupGroup, expected', (
	pytest.param({'testing': []}, 'PROJECT=sensors\nPYTHON_LOWEST=3.12\nTESTING=--group testing\n', id='testing'),
	pytest.param({'docs': []}, 'PROJECT=sensors\nPYTHON_LOWEST=3.12\nTESTING=\n', id='testingAbsent'),
))
def test_makeEnvironment(lookupGroup: dict[str, list[str]], expected: str) -> None:
	pyproject: dict[str, Any] = {'project': {'name': 'sensors', 'requires-python': '>=3.12'}, 'dependency-groups': lookupGroup}
	assertEqualTo(makeEnvironment(pyproject, ''), expected, makeEnvironment.__name__, pyproject, '')

@pytest.mark.parametrize('filename, expected', (
	pytest.param('build.in', 'setuptools>=77.0.3\nwheel', id='build'),
	pytest.param('constraints.txt', 'sensors @ file://{drive}/repositories/sensors%20old', id='constraints'),
))
def test_writeRequirements(tmp_path: Path, filename: str, expected: str) -> None:
	"""An absolute path, and so its URI, starts with a drive on Windows.

	(AI generated docstring)
	"""
	pyproject: dict[str, Any] = {'project': {'name': 'sensors'}, 'build-system': {'requires': ['setuptools>=77.0.3', 'wheel']}}
	writeRequirements(pyproject, Path(tmp_path.anchor, 'repositories', 'sensors old'), tmp_path)
	assertEqualTo((tmp_path / filename).read_text(encoding='utf-8'), expected.format(drive='/' * bool(tmp_path.drive) + tmp_path.drive)
		, writeRequirements.__name__, pyproject)

@pytest.mark.parametrize('pathFilenamePyproject', [pyprojectSensorKit], indirect=True, ids=['sensorKit'])
@pytest.mark.parametrize('section, expected', (
	pytest.param('', 'dial==1.0\n', id='dependencies'),
	pytest.param('--extra all', 'dial==1.0\ngauge==1.2\nplotter==1.0\nprobe==1.0\nwriter==1.0\n', id='extrasNested'),
	pytest.param('--extra south', 'dial==1.0\ngauge==1.2\nwriter==1.0\n', id='extrasCircular'),
	pytest.param('--group docs', 'dial==1.0\nplotter==1.0\n', id='extraNotNormalized'),
	pytest.param('--group checking', 'dial==1.0\nplotter==1.0\ntester==1.0\n', id='extraInGroupIncluded'),
	pytest.param('--group complete', 'dial==1.0\ngauge==1.2\nplotter==1.0\nprobe==1.0\nwriter==1.0\n', id='extrasNestedInGroup'),
	pytest.param('--group markers', 'dial==1.0\nplotter==1.0\n', id='markers'),
	pytest.param('--group legacy', 'dial==1.0\ngauge==1.2\nwriter==1.0\n', id='extrasInExtraExcluded'),
	pytest.param('--group markersOr', 'dial==1.0\ngauge==1.2\nwriter==1.0\n', id='markerOr'),
	pytest.param('--group markersInnerExclude', 'dial==1.0\ngauge==1.2\nwriter==1.0\n', id='markersNestedInnerExcludes'),
	pytest.param('--group markersOuterExclude', 'dial==1.0\n', id='markersNestedOuterExcludes'),
	pytest.param('--extra east', 'dial==1.0\ngauge==1.2\nwriter==1.0\n', id='extrasCircularMarkers'),
))
def test_writeRequirementsVersions(pathFilenamePyproject: Path, section: str, expected: str) -> None:
	pyproject: dict[str, Any] = tomllib.loads(pathFilenamePyproject.read_text(encoding='utf-8'))
	writeRequirements(pyproject, pathFilenamePyproject.parent, pathFilenamePyproject.parent)
	versions: str = subprocess.run((find_uv_bin(), 'pip', 'compile', 'pyproject.toml', *section.split(), '--resolution', 'lowest-direct'
		, '--python-version', '3.12', '--constraints', 'constraints.txt', '--no-emit-package', 'Sensor.Kit', '--no-annotate', '--no-header', '--quiet')
		, check=True, encoding='utf-8', stdout=subprocess.PIPE).stdout
	assertEqualTo(versions, expected, writeRequirements.__name__, pyproject, section)

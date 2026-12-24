"""Test the files and the environment variables with which uv resolves minimum versions.

(AI generated docstring)
"""
from __future__ import annotations

from humpyActions.tests import assertEqualTo
from humpyActions.writeRequirements import getPython, makeEnvironment, writeRequirements
from pathlib import Path
from typing import Any
import pytest

@pytest.mark.parametrize('requiresPython, expected', (
	pytest.param('>=3.12', '3.12', id='lowerBound'),
	pytest.param('>= 3.12.4', '3.12.4', id='space'),
	pytest.param('>=3.12,<3.15', '3.12', id='upperBoundLast'),
	pytest.param('<3.15,>=3.12', '3.12', id='upperBoundFirst'),
	pytest.param('!=3.13.0,>=3.12', '3.12', id='exclusionFirst'),
	pytest.param('~=3.12', '3.12', id='compatibleRelease'),
	pytest.param('==3.13.*', '3.13', id='equalPrefix'),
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

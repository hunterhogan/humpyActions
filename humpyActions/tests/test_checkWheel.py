"""Test the checks of a wheel.

(AI generated docstring)
"""
from __future__ import annotations

from humpyActions.checkWheel import checkWheel, findMissing, getModule, getPackages, importModule, isModule吗
from humpyActions.tests import assertEqualTo
from typing import Any, TYPE_CHECKING
import pytest

if TYPE_CHECKING:
	from pathlib import Path

@pytest.mark.parametrize('boxOfFilename, expected', (
	pytest.param(('sensors/__init__.py', 'sensors/plot.py', 'gauge.py', 'sensors-1.2.0.dist-info/METADATA'), ['sensors', 'gauge.py'], id='packageAndModule'),
))
def test_getPackages(boxOfFilename: tuple[str, ...], expected: list[str]) -> None:
	assertEqualTo(getPackages(boxOfFilename), expected, getPackages.__name__, boxOfFilename)

@pytest.mark.parametrize('tracked, filesExcluded, expected', (
	pytest.param('sensors/__init__.py', [], [], id='inWheel'),
	pytest.param('sensors/py.typed', [], ['sensors/py.typed'], id='absent'),
	pytest.param('sensors/py.typed', ['sensors/*.typed'], [], id='absentExcluded'),
	pytest.param('sensors/py.typed', ['other/*'], ['sensors/py.typed'], id='absentOtherExcluded'),
	pytest.param('sensors/.gitignore', [], [], id='hiddenFile'),
	pytest.param('sensors/.cache/data.txt', [], [], id='hiddenFolder'),
	pytest.param('README.md', [], [], id='outsidePackage'),
	pytest.param('sensorsOld/__init__.py', [], [], id='packageSharesPrefix'),
))
def test_findMissing(tracked: str, filesExcluded: list[str], expected: list[str]) -> None:
	boxOfFilename: tuple[str, ...] = ('sensors/__init__.py', 'sensors-1.2.0.dist-info/METADATA')
	assertEqualTo(findMissing(boxOfFilename, (tracked,), filesExcluded), expected, findMissing.__name__, boxOfFilename, (tracked,), filesExcluded)

@pytest.mark.parametrize('filename, expected', (
	pytest.param('sensors/__init__.py', True, id='package'),
	pytest.param('sensors/plot.py', True, id='module'),
	pytest.param('sensors/__main__.py', False, id='program'),
	pytest.param('sensors/tests/test_plot.py', False, id='tests'),
	pytest.param('sensors/py.typed', False, id='marker'),
	pytest.param('sensors/plot.pyi', False, id='stub'),
))
def test_isModule吗(filename: str, expected: bool) -> None:
	assert isModule吗(filename) is expected, f'{isModule吗.__name__}({filename!r}) should return {expected}.'

@pytest.mark.parametrize('filename, expected', (
	pytest.param('gauge.py', 'gauge', id='moduleTop'),
	pytest.param('sensors/__init__.py', 'sensors', id='package'),
	pytest.param('sensors/heat/plot.py', 'sensors.heat.plot', id='moduleNested'),
))
def test_getModule(filename: str, expected: str) -> None:
	assertEqualTo(getModule(filename), expected, getModule.__name__, filename)

@pytest.mark.parametrize('module, expected', (
	pytest.param('sensors', '', id='imports'),
	pytest.param('sensors.plot', "ModuleNotFoundError: No module named 'moduleAbsent'", id='importAbsent'),
	pytest.param('sensors.stops', 'exit code 13', id='exitWithoutError'),
))
def test_importModule(pathInstalled: Path, module: str, expected: str) -> None:
	assertEqualTo(importModule(module), expected, importModule.__name__, module)

@pytest.mark.parametrize('boxOfFilename, boxOfTracked, wheelTest, expected', (
	pytest.param(('sensors/__init__.py',), ('sensors/__init__.py',), {}, True, id='complete'),
	pytest.param(('sensors/__init__.py',), ('sensors/py.typed',), {}, False, id='fileAbsent'),
	pytest.param(('sensors/__init__.py',), ('sensors/py.typed',), {'filesExcluded': ['*.typed']}, True, id='fileAbsentExcluded'),
	pytest.param(('sensors/plot.py',), (), {}, False, id='moduleFails'),
	pytest.param(('sensors/plot.py',), (), {'modulesOptional': {'sensors.plot': 'moduleAbsent'}}, True, id='moduleFailsExpected'),
	pytest.param(('sensors/plot.py',), (), {'modulesOptional': {'sensors.plot': 'moduleOther'}}, False, id='moduleFailsOtherwise'),
	pytest.param(('sensors/__init__.py',), (), {'modulesOptional': {'sensors': 'moduleAbsent'}}, False, id='moduleOptionalImports'),
))
def test_checkWheel(pathInstalled: Path, boxOfFilename: tuple[str, ...], boxOfTracked: tuple[str, ...], wheelTest: dict[str, Any], expected: bool) -> None:
	assert checkWheel(boxOfFilename, boxOfTracked, wheelTest) is expected, f'{checkWheel.__name__}({boxOfFilename}, {boxOfTracked}, {wheelTest}) should return {expected}.'

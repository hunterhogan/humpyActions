"""Test the runners and the versions of Python that the action lists.

(AI generated docstring)
"""
from __future__ import annotations

from humpyActions.makeTestbeds import getExtremes, getVersions, isBuiltFor吗, makeTestbeds
from humpyActions.tests import assertEqualTo
from humpyActions.tests.dataSamples.manifests import boxOfManifestNewestFirst, manifestEverySystem, manifestFreethreaded
from typing import TYPE_CHECKING
import pytest

if TYPE_CHECKING:
	from humpyActions.theTypes import Manifest, Testbed

@pytest.mark.parametrize('platform, arch, manifest, expected', (
	pytest.param('linux', 'x64', manifestEverySystem, True, id='everySystem-linux'),
	pytest.param('darwin', 'x64', manifestEverySystem, False, id='everySystem-darwinX64'),
	pytest.param('linux', 'x64', manifestFreethreaded, False, id='freethreaded-linux'),
))
def test_isBuiltFor吗(platform: str, arch: str, manifest: Manifest, expected: bool) -> None:
	assert isBuiltFor吗(platform, arch, manifest) is expected, f'{isBuiltFor吗.__name__}({platform!r}, {arch!r}, {manifest}) should return {expected}.'

@pytest.mark.parametrize('requiresPython, platform, arch, expected', (
	pytest.param('>=3.12', 'linux', 'x64', ['3.14.2', '3.13.10', '3.12.12'], id='lowerBound-linux'),
	pytest.param('>=3.12', 'win32', 'x64', ['3.14.2', '3.13.10', '3.12.10'], id='lowerBound-win32'),
	pytest.param('>=3.11,<3.14', 'darwin', 'arm64', ['3.13.10', '3.12.10', '3.11.9'], id='range-darwin'),
))
def test_getVersions(requiresPython: str, platform: str, arch: str, expected: list[str]) -> None:
	assertEqualTo(getVersions(requiresPython, boxOfManifestNewestFirst, platform, arch), expected, getVersions.__name__, requiresPython, platform, arch)

@pytest.mark.parametrize('listVersions, expected', (
	pytest.param(['3.14.2'], ['3.14.2'], id='one'),
	pytest.param(['3.14.2', '3.13.10', '3.12.10'], ['3.14.2', '3.12.10'], id='three'),
))
def test_getExtremes(listVersions: list[str], expected: list[str]) -> None:
	assertEqualTo(getExtremes(listVersions), expected, getExtremes.__name__, listVersions)

@pytest.mark.parametrize('requiresPython, public吗, expected', (
	pytest.param('>=3.12', False, [{'os': 'ubuntu-latest', 'pythonVersion': '3.14.2'}, {'os': 'ubuntu-latest', 'pythonVersion': '3.13.10'}
		, {'os': 'ubuntu-latest', 'pythonVersion': '3.12.12'}], id='threeVersions-private'),
	pytest.param('>=3.12', True, [{'os': 'ubuntu-latest', 'pythonVersion': '3.14.2'}, {'os': 'ubuntu-latest', 'pythonVersion': '3.13.10'}
		, {'os': 'ubuntu-latest', 'pythonVersion': '3.12.12'}, {'os': 'windows-latest', 'pythonVersion': '3.14.2'}
		, {'os': 'windows-latest', 'pythonVersion': '3.12.10'}, {'os': 'macos-latest', 'pythonVersion': '3.14.2'}
		, {'os': 'macos-latest', 'pythonVersion': '3.12.10'}], id='threeVersions-public'),
	pytest.param('>=3.14', True, [{'os': 'ubuntu-latest', 'pythonVersion': '3.14.2'}, {'os': 'windows-latest', 'pythonVersion': '3.14.2'}
		, {'os': 'macos-latest', 'pythonVersion': '3.14.2'}], id='oneVersion-public'),
))
def test_makeTestbeds(requiresPython: str, public吗: bool, expected: list[Testbed]) -> None:
	assertEqualTo(makeTestbeds(requiresPython, boxOfManifestNewestFirst, public吗=public吗), expected, makeTestbeds.__name__, requiresPython, public吗=public吗)

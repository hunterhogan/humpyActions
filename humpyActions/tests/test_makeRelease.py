"""Test the release that the action makes.

(AI generated docstring)
"""
from __future__ import annotations

from humpyActions.makeRelease import makeRelease
from humpyActions.tests import assertEqualTo, GitHubFake
from urllib.error import HTTPError
import pytest

requestFind: tuple[str, str, str, None] = ('GET', '/repos/sensors/releases/tags/1.2.0', 'Bearer tokenFake', None)
requestMake: tuple[str, str, str, dict[str, str]] = ('POST', '/repos/sensors/releases', 'Bearer tokenFake', {'tag_name': '1.2.0', 'name': '1.2.0'})

@pytest.mark.parametrize('github, expected', (
	pytest.param({requestFind[:2]: (200, {})}, (0, [requestFind]), id='exists'),
	pytest.param({requestFind[:2]: (404, {}), requestMake[:2]: (201, {})}, (0, [requestFind, requestMake]), id='absent'),
	pytest.param({requestFind[:2]: (401, {})}, (1, [requestFind]), id='unauthorized'),
	pytest.param({requestFind[:2]: (500, {})}, (1, [requestFind]), id='serverError'),
), indirect=['github'])
def test_makeRelease(github: GitHubFake, expected: tuple[int, list[object]]) -> None:
	urlRepository: str = f"{github.url}/repos/sensors"
	assertEqualTo((makeRelease(urlRepository, '1.2.0', 'tokenFake'), github.listRequests), expected, makeRelease.__name__, urlRepository, '1.2.0')

@pytest.mark.parametrize('github', (
	pytest.param({requestFind[:2]: (404, {}), requestMake[:2]: (403, {})}, id='forbidden'),
), indirect=True)
def test_makeReleaseError(github: GitHubFake) -> None:
	with pytest.raises(HTTPError, match='403') as failure:
		makeRelease(f"{github.url}/repos/sensors", '1.2.0', 'tokenFake')
	failure.value.close()

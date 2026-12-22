"""Test the commit of the new minimums.

(AI generated docstring)
"""
from __future__ import annotations

from base64 import b64encode
from humpyActions.commitMinimums import commitMinimums, makeMessage
from humpyActions.tests import assertEqualTo, GitHubFake
from urllib.error import HTTPError
import pytest

before: str = '[project]\nname = "sensors"\ndependencies = [\n  "numpy>=1.20",\n  "scipy>=1.9",\n]\n'
after: str = '[project]\nname = "sensors"\ndependencies = [\n  "numpy>=2.0",\n  "scipy>=1.9",\n]\n'
messageCommit: str = 'Raise the minimum versions that fail the dependency tests\n\n-  "numpy>=1.20",\n+  "numpy>=2.0",'

requestFile: tuple[str, str, str, None] = ('GET', '/repos/sensors/contents/pyproject.toml?ref=13ab', 'Bearer tokenFake', None)
requestCommit: tuple[str, str, str, dict[str, str]] = ('PUT', '/repos/sensors/contents/pyproject.toml', 'Bearer tokenFake'
	, {'branch': 'fix/minimums', 'content': b64encode(after.encode()).decode(), 'message': messageCommit, 'sha': '89cd'})
requestStart: tuple[str, str, str, dict[str, str]] = ('POST', '/repos/sensors/actions/workflows/dependencyTests.yml/dispatches'
	, 'Bearer tokenFake', {'ref': 'fix/minimums'})
responseFile: tuple[int, dict[str, str]] = (200, {'content': b64encode(before.encode()).decode(), 'sha': '89cd'})

@pytest.mark.parametrize('github, content, expected', (
	pytest.param({requestFile[:2]: responseFile}, before, [requestFile], id='unchanged'),
	pytest.param({requestFile[:2]: responseFile, requestCommit[:2]: (200, {}), requestStart[:2]: (204, None)}, after
		, [requestFile, requestCommit, requestStart], id='changed'),
), indirect=['github'])
def test_commitMinimums(github: GitHubFake, content: str, expected: list[object]) -> None:
	urlRepository: str = f"{github.url}/repos/sensors"
	commitMinimums(urlRepository, '13ab', 'fix/minimums', 'dependencyTests.yml', content.encode(), 'tokenFake')
	assertEqualTo(github.listRequests, expected, commitMinimums.__name__, urlRepository, '13ab', 'fix/minimums')

@pytest.mark.parametrize('github, expected', (
	pytest.param({requestFile[:2]: responseFile, requestCommit[:2]: (409, {})}, [requestFile, requestCommit], id='fileChangedOnBranch'),
), indirect=['github'])
def test_commitMinimumsError(github: GitHubFake, expected: list[object]) -> None:
	with pytest.raises(HTTPError, match='409') as failure:
		commitMinimums(f"{github.url}/repos/sensors", '13ab', 'fix/minimums', 'dependencyTests.yml', after.encode(), 'tokenFake')
	failure.value.close()
	assertEqualTo(github.listRequests, expected, commitMinimums.__name__)

@pytest.mark.parametrize('textBefore, textAfter, expected', (
	pytest.param(before, after, messageCommit, id='oneMinimum'),
	pytest.param('a\n"x>=1"\nb\nc\n"y>=1"\n', 'a\n"x>=2"\nb\nc\n"y>=3"\n'
		, 'Raise the minimum versions that fail the dependency tests\n\n-"x>=1"\n+"x>=2"\n-"y>=1"\n+"y>=3"', id='twoPlaces'),
))
def test_makeMessage(textBefore: str, textAfter: str, expected: str) -> None:
	assertEqualTo(makeMessage(textBefore, textAfter), expected, makeMessage.__name__, textBefore, textAfter)

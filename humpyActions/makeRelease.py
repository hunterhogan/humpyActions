"""Make the GitHub release of the version in `pyproject.toml` if it does not exist.

(AI generated docstring)

The `makeRelease` action runs this module in the root of a repository.

Contents
--------
Functions
	makeRelease
		Make a release of a repository if it does not exist.
	makeRequest
		Make a request to the GitHub API.
"""
from __future__ import annotations

from pathlib import Path
from urllib.parse import quote
from urllib.request import HTTPHandler, HTTPSHandler, OpenerDirector, Request, urlopen
import json
import os
import sys
import tomllib

def makeRequest(method: str, url: str, token: str, data: bytes | None = None) -> Request:
	"""Make a request to the GitHub API.

	(AI generated docstring)

	Parameters
	----------
	method : str
		The HTTP method, such as `POST`.
	url : str
		The address of the API endpoint.
	token : str
		The token that authorizes the request.
	data : bytes | None = None
		The JSON that the request sends.

	Returns
	-------
	request : Request
		The request, which `urlopen` sends.
	"""
	# ruff: ignore[suspicious-url-open-usage]
	return Request(url, data, {'Accept': 'application/vnd.github+json'
		, 'Authorization': f"Bearer {token}", 'X-GitHub-Api-Version': '2026-03-10'}, method=method)

def makeRelease(urlRepository: str, tag: str, token: str) -> int:
	"""Make a release of a repository if it does not exist.

	(AI generated docstring)

	GitHub also makes the tag, at the newest commit of the default branch, if the tag does not exist.

	Parameters
	----------
	urlRepository : str
		The address of the repository in the GitHub API, such as `https://api.github.com/repos/hunterhogan/humpyActions`.
	tag : str
		The tag and the title of the release.
	token : str
		A token that can write the contents of the repository.

	Returns
	-------
	exitStatus : int
		`0` if the release exists or the function made it. `1` if GitHub did not say whether the release exists.
	"""
	opener: OpenerDirector = OpenerDirector()
	opener.add_handler(HTTPHandler())
	opener.add_handler(HTTPSHandler())
	with opener.open(makeRequest('GET', f"{urlRepository}/releases/tags/{quote(tag, safe='')}", token)) as response:
		status: int = response.status
	message: str = f"I found the release `{tag}`.\n"
	if status == 404:
		# ruff: ignore[suspicious-url-open-usage]
		urlopen(makeRequest('POST', f"{urlRepository}/releases", token, json.dumps({'tag_name': tag, 'name': tag}).encode())).close()
		message = f"I made the release `{tag}`.\n"
	elif status != 200:
		message = f"I could not learn whether the release `{tag}` exists: GitHub returned `{status = }`.\n"
	sys.stdout.write(message)
	return int(status not in {200, 404})

if __name__ == '__main__':
	sys.exit(makeRelease(f"{os.environ['GITHUB_API_URL']}/repos/{os.environ['GITHUB_REPOSITORY']}"
		, tomllib.loads(Path('pyproject.toml').read_text(encoding='utf-8'))['project']['version'], os.environ['GITHUB_TOKEN']))

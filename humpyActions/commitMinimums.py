"""Commit a changed `pyproject.toml` through the GitHub API and start the workflow again.

(AI generated docstring)

The `commitMinimums` action runs this module in the root of a repository, after `raiseMinimums.py` raised the minimum
versions in `pyproject.toml`.

Contents
--------
Functions
	commitMinimums
		Commit `pyproject.toml` if it changed, and start the workflow again.
	makeMessage
		Make the message of the commit.
	makeRequest
		Make a request to the GitHub API.
"""
from __future__ import annotations

from base64 import b64decode, b64encode
from difflib import unified_diff
from itertools import filterfalse, islice
from operator import methodcaller
from pathlib import Path, PurePosixPath
from urllib.parse import quote
from urllib.request import Request, urlopen
import json
import os
import sys

def makeMessage(before: str, after: str) -> str:
	"""Make the message of the commit.

	(AI generated docstring)

	Parameters
	----------
	before : str
		The text of `pyproject.toml` in the commit that the workflow checked out.
	after : str
		The text of `pyproject.toml` with the new minimums.

	Returns
	-------
	message : str
		A subject, an empty line, and each line that changed, after `-` or `+`.
	"""
	return '\n'.join(('Raise the minimum versions that fail the dependency tests', ''
		, *filterfalse(methodcaller('startswith', '@@'), islice(unified_diff(before.splitlines(), after.splitlines(), n=0, lineterm=''), 2, None))))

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

def commitMinimums(urlRepository: str, commit: str, branch: str, workflow: str, content: bytes, token: str) -> None:
	"""Commit `pyproject.toml` if it changed, and start the workflow again.

	(AI generated docstring)

	The request names the version of the file that `commit` holds, so GitHub refuses it if `pyproject.toml` changed on
	`branch` in the meantime. A commit by `GITHUB_TOKEN` starts no workflow, so the function starts `workflow` to test the new
	minimums.

	Parameters
	----------
	urlRepository : str
		The address of the repository in the GitHub API, such as `https://api.github.com/repos/hunterhogan/humpyActions`.
	commit : str
		The hash of the commit that the workflow checked out.
	branch : str
		The branch that receives the new commit.
	workflow : str
		The filename of the workflow to start, such as `dependencyTests.yml`.
	content : bytes
		The new content of `pyproject.toml`.
	token : str
		A token that can write the contents and the actions of the repository.
	"""
	urlFile: str = f"{urlRepository}/contents/pyproject.toml"
	# ruff: ignore[suspicious-url-open-usage]
	with urlopen(makeRequest('GET', f"{urlFile}?ref={quote(commit, safe='')}", token)) as response:
		file: dict[str, str] = json.load(response)
	before: bytes = b64decode(file['content'])
	message: str = 'I found no change in `pyproject.toml`.\n'
	if content != before:
		messageCommit: str = makeMessage(before.decode(), content.decode())
		# ruff: ignore[suspicious-url-open-usage]
		urlopen(makeRequest('PUT', urlFile, token, json.dumps({'branch': branch, 'content': b64encode(content).decode(), 'message': messageCommit
			, 'sha': file['sha']}).encode())).close()
		# ruff: ignore[suspicious-url-open-usage]
		urlopen(makeRequest('POST', f"{urlRepository}/actions/workflows/{workflow}/dispatches", token, json.dumps({'ref': branch}).encode())).close()
		message = f"I committed to `{branch}` and started `{workflow}`:\n{messageCommit}\n"
	sys.stdout.write(message)

if __name__ == '__main__':
	commitMinimums(f"{os.environ['GITHUB_API_URL']}/repos/{os.environ['GITHUB_REPOSITORY']}", os.environ['GITHUB_SHA']
		, os.environ['GITHUB_REF_NAME'], PurePosixPath(os.environ['GITHUB_WORKFLOW_REF'].partition('@')[0]).name
		, Path('pyproject.toml').read_bytes(), os.environ['GITHUB_TOKEN'])

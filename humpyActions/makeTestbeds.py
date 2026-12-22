# /// script
# requires-python = ">=3.12"
# dependencies = ["packaging==26.4"]
# ///
"""List the runners and the versions of Python on which to test a project.

(AI generated docstring)

The `makeTestbeds` action runs this module in the root of a repository. pipx installs `packaging`, which the first lines
list, in an environment of its own.

Contents
--------
Functions
	getExtremes
		Get the first and the last of the versions of Python.
	getVersions
		Get the newest patch of each Python that a project supports and that one system can install.
	isBuiltFor吗
		Tell whether a version of Python has a build for a system.
	makeTestbed
		Pair one runner with one version of Python.
	makeTestbeds
		Pair each runner with the versions of Python that it tests.

Settings
	urlManifest
		The address of the list of the versions of Python that `actions/setup-python` can install.
"""
from __future__ import annotations

from functools import partial
from itertools import groupby
from operator import attrgetter, itemgetter
from packaging.specifiers import SpecifierSet
from packaging.version import Version
from pathlib import Path
from typing import TYPE_CHECKING
from urllib.request import urlopen
import json
import os
import tomllib

if TYPE_CHECKING:
	from collections.abc import Sequence
	from humpyActions.theTypes import Manifest, Testbed  # ty: ignore[import-not-found]

urlManifest: str = 'https://raw.githubusercontent.com/actions/python-versions/main/versions-manifest.json'

def isBuiltFor吗(platform: str, arch: str, manifest: Manifest) -> bool:
	"""Tell whether a version of Python has a build for a system.

	(AI generated docstring)

	Parameters
	----------
	platform : str
		The system, such as `linux`.
	arch : str
		The architecture, such as `x64`.
	manifest : Manifest
		The version of Python and its builds.

	Returns
	-------
	builtFor吗 : bool
		`True` if one build is for `platform` and `arch`.
	"""
	return (platform, arch) in map(itemgetter('platform', 'arch'), manifest['files'])

def getVersions(requiresPython: str, boxOfManifest: Sequence[Manifest], platform: str, arch: str) -> list[str]:
	"""Get the newest patch of each Python that a project supports and that one system can install.

	(AI generated docstring)

	The newest patch of an old Python has no Windows or macOS build, so each system has its own newest patch.

	Parameters
	----------
	requiresPython : str
		The `requires-python` of the project, such as `>=3.12`.
	boxOfManifest : Sequence[Manifest]
		The versions of Python in the order of `urlManifest`, which keeps the patches of one minor version together.
	platform : str
		The system, such as `linux`.
	arch : str
		The architecture, such as `x64`.

	Returns
	-------
	listVersions : list[str]
		One version for each minor version, in the order of `boxOfManifest`, without pre-releases.
	"""
	return [*map(str, map(max, map(itemgetter(1), groupby(SpecifierSet(requiresPython).filter(map(Version, map(itemgetter('version')
		, filter(partial(isBuiltFor吗, platform, arch), boxOfManifest))), prereleases=False), attrgetter('major', 'minor')))))]

def getExtremes(listVersions: list[str]) -> list[str]:
	"""Get the first and the last of the versions of Python.

	(AI generated docstring)

	Parameters
	----------
	listVersions : list[str]
		The versions from `getVersions`.

	Returns
	-------
	listExtremes : list[str]
		The first and the last version, or the only version.
	"""
	return [*dict.fromkeys((listVersions[0], listVersions[-1]))]

def makeTestbed(os: str, pythonVersion: str) -> Testbed:
	"""Pair one runner with one version of Python.

	(AI generated docstring)

	Parameters
	----------
	os : str
		The label of the runner, such as `ubuntu-latest`.
	pythonVersion : str
		The version of Python, such as `3.14.2`.

	Returns
	-------
	testbed : Testbed
		One item of the matrix of a workflow.
	"""
	return {'os': os, 'pythonVersion': pythonVersion}

def makeTestbeds(requiresPython: str, boxOfManifest: Sequence[Manifest], *, public吗: bool) -> list[Testbed]:
	"""Pair each runner with the versions of Python that it tests.

	(AI generated docstring)

	Standard Windows and macOS runners are free only in public repositories, so a private repository gets only Linux.

	Parameters
	----------
	requiresPython : str
		The `requires-python` of the project, such as `>=3.12`.
	boxOfManifest : Sequence[Manifest]
		The versions of Python in the order of `urlManifest`, which is newest first.
	public吗 : bool
		Whether the repository is public.

	Returns
	-------
	listTestbeds : list[Testbed]
		Each supported Python on Linux, newest first. In a public repository, also the newest and the oldest on Windows and on
		macOS.
	"""
	listTestbeds: list[Testbed] = [*map(partial(makeTestbed, 'ubuntu-latest'), getVersions(requiresPython, boxOfManifest, 'linux', 'x64'))]
	if public吗:
		listTestbeds.extend(map(partial(makeTestbed, 'windows-latest'), getExtremes(getVersions(requiresPython, boxOfManifest, 'win32', 'x64'))))
		listTestbeds.extend(map(partial(makeTestbed, 'macos-latest'), getExtremes(getVersions(requiresPython, boxOfManifest, 'darwin', 'arm64'))))
	return listTestbeds

if __name__ == '__main__':
	with urlopen(urlManifest) as response:
		listTestbeds: list[Testbed] = makeTestbeds(
			tomllib.loads(Path('pyproject.toml').read_text(encoding='utf-8'))['project']['requires-python']
			, json.load(response), public吗=os.environ['REPOSITORY_VISIBILITY'] == 'public')
	with Path(os.environ['GITHUB_OUTPUT']).open('a', encoding='utf-8') as appendStream:
		appendStream.write(f"newest={listTestbeds[0]['pythonVersion']}\ntestbeds={json.dumps(listTestbeds)}\n")

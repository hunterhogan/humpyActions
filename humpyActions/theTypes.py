"""Describe the JSON that the actions read and write.

(AI generated docstring)

A runner executes each action as a file, without this package on the import path, so import these types only in a
`TYPE_CHECKING` block.

Contents
--------
Classes
	Manifest
		Describe one version of Python that GitHub built for its runners.
	ManifestFile
		Describe one build of a version of Python.
	Testbed
		Pair a runner with a version of Python.
"""
from __future__ import annotations

from collections.abc import MutableSequence
from typing import TypeAlias, TypedDict

Place: TypeAlias = tuple[MutableSequence[str], int]

class ManifestFile(TypedDict):
	"""Describe one build of a version of Python.

	(AI generated docstring)

	Attributes
	----------
	arch : str
		The architecture of the build, such as `x64`.
	platform : str
		The system of the build, such as `linux`.
	"""

	arch: str
	platform: str

class Manifest(TypedDict):
	"""Describe one version of Python that GitHub built for its runners.

	(AI generated docstring)

	Attributes
	----------
	version : str
		The version of Python, such as `3.14.2`.
	files : list[ManifestFile]
		The builds of the version.
	"""

	version: str
	files: list[ManifestFile]

# ruff: ignore[undocumented-public-class]
class ReleaseFile(TypedDict):
	yanked: bool

class Testbed(TypedDict):
	"""Pair a runner with a version of Python.

	(AI generated docstring)

	Attributes
	----------
	os : str
		The label of the runner, such as `ubuntu-latest`.
	pythonVersion : str
		The version of Python, such as `3.14.2`.
	"""

	os: str
	pythonVersion: str

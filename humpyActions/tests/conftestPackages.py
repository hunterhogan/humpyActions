"""Wheels that take the place of PyPI, and a rule that takes the place of a project's own tests.

(AI generated docstring)
"""
from __future__ import annotations

from itertools import starmap
from operator import methodcaller
from packaging.requirements import Requirement
from typing import TYPE_CHECKING
from zipfile import ZipFile

if TYPE_CHECKING:
	from collections.abc import Mapping
	from pathlib import Path

def passWithNeeded吗(lookupNeeded: Mapping[str, str], pythonLowest: str, versions: str | None, versionsBuild: str | None
		, *, groupTesting吗: bool) -> bool:
	"""Answer as `versionsPassTests吗` does for a project that works only with the versions in `lookupNeeded`.

	(AI generated docstring)

	The keys of `lookupNeeded` are names of packages, and the values are specifiers. A marker after a specifier, such as
	`>=2.0; python_version >= "3.14"`, limits it to some versions of Python. A package that is not installed can't break the
	project.
	"""
	if versions is None or versionsBuild is None:
		return False
	lookupVersion: dict[str, str] = dict(map(methodcaller('split', '=='), (versions + versionsBuild).split()))

	def satisfies吗(requirement: Requirement) -> bool:
		return (requirement.name not in lookupVersion
			or requirement.specifier.contains(lookupVersion[requirement.name])
			or (requirement.marker is not None and not requirement.marker.evaluate({'python_version': pythonLowest})))

	return all(map(satisfies吗, map(Requirement, starmap(str.__add__, lookupNeeded.items()))))

def writeWheel(pathWheels: Path, name: str, version: str) -> None:
	"""Write a wheel that has metadata and no modules.

	(AI generated docstring)
	"""
	with ZipFile(pathWheels / f"{name}-{version}-py3-none-any.whl", 'w') as wheel:
		wheel.writestr(f"{name}-{version}.dist-info/METADATA", f"Metadata-Version: 2.1\nName: {name}\nVersion: {version}\n")
		wheel.writestr(f"{name}-{version}.dist-info/WHEEL", 'Wheel-Version: 1.0\nRoot-Is-Purelib: true\nTag: py3-none-any\n')

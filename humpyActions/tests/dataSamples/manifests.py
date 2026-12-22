"""Versions of Python in the form and the order of `versions-manifest.json`.

(AI generated docstring)
"""
from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
	from humpyActions.theTypes import Manifest, ManifestFile

buildLinux: ManifestFile = {'arch': 'x64', 'platform': 'linux'}
buildLinuxFreethreaded: ManifestFile = {'arch': 'x64-freethreaded', 'platform': 'linux'}
buildMacOS: ManifestFile = {'arch': 'arm64', 'platform': 'darwin'}
buildWindows: ManifestFile = {'arch': 'x64', 'platform': 'win32'}

manifestPrerelease: Manifest = {'version': '3.15.0-alpha.3', 'files': [buildLinux, buildMacOS, buildWindows]}
manifestFreethreaded: Manifest = {'version': '3.14.3', 'files': [buildLinuxFreethreaded]}
manifestEverySystem: Manifest = {'version': '3.14.2', 'files': [buildLinuxFreethreaded, buildLinux, buildMacOS, buildWindows]}

boxOfManifestNewestFirst: tuple[Manifest, ...] = (
	manifestPrerelease,
	manifestFreethreaded,
	manifestEverySystem,
	{'version': '3.13.10', 'files': [buildLinux, buildMacOS, buildWindows]},
	{'version': '3.13.9', 'files': [buildLinux, buildMacOS, buildWindows]},
	{'version': '3.12.12', 'files': [buildLinux]},
	{'version': '3.12.10', 'files': [buildLinux, buildMacOS, buildWindows]},
	{'version': '3.11.9', 'files': [buildLinux, buildMacOS, buildWindows]},
)

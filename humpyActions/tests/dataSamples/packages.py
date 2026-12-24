"""Packages that exist only as empty wheels, and the versions of them that PyPI lists.

(AI generated docstring)
"""
from __future__ import annotations

boxOfWheels: tuple[tuple[str, str], ...] = (
	('dial', '1.0'), ('dial', '1.5'), ('dial', '2.0'),
	('forge', '1.0'), ('forge', '1.5'), ('forge', '2.0'),
	('gauge', '1.2'), ('gauge', '1.9'), ('gauge', '1.10'), ('gauge', '2.1'), ('gauge', '3.0'),
	('plotter', '1.0'), ('plotter', '2.0'), ('plotter', '3.0'),
	('probe', '1.0'), ('probe', '2.0'), ('probe', '2.5'), ('probe', '3.0'),
	('tester', '1.0'), ('tester', '2.0'), ('tester', '3.0'),
	('writer', '1.0'), ('writer', '2.0'),
)

lookupVersionsListed: dict[str, list[str]] = {
	'dial': ['1.0', '1.5', '2.0'],
	'forge': ['1.0', '1.5', '2.0'],
	'gauge': ['1.10', '1.2', '1.9', '2.0', '2.1', '3.0'],
	'plotter': ['1.0', '2.0', '3.0'],
	'probe': ['1.0', '2.0', '2.5', '3.0'],
	'tester': ['1.0', '2.0', '3.0'],
	'writer': ['1.0', '2.0'],
}
"""`gauge` 2.0 has no wheel, as when its author yanked it.

(AI generated docstring)
"""

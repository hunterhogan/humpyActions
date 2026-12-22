"""List the sections of requirements in `pyproject.toml` as arguments for uv.

(AI generated docstring)

The `findSections` action runs this module in the root of a repository. A workflow gives each section its own job, because
a requirement of one section can hide a minimum of another section that is too low.

Contents
--------
Functions
	findSections
		List `dependencies`, each extra, and each dependency group.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any
import json
import os
import tomllib

def findSections(pyproject: dict[str, Any]) -> list[str]:
	"""List `dependencies`, each extra, and each dependency group.

	(AI generated docstring)

	Parameters
	----------
	pyproject : dict[str, Any]
		The content of `pyproject.toml`.

	Returns
	-------
	listSections : list[str]
		The arguments with which `uv pip compile` selects each section. The empty text selects `dependencies` alone, and
		`--extra plot` or `--group testing` selects one more section.
	"""
	return ['', *map('--extra {}'.format, pyproject['project'].get('optional-dependencies', {}))
		, *map('--group {}'.format, pyproject.get('dependency-groups', {}))]

if __name__ == '__main__':
	with Path(os.environ['GITHUB_OUTPUT']).open('a', encoding='utf-8') as appendStream:
		appendStream.write(f"sections={json.dumps(findSections(tomllib.loads(Path('pyproject.toml').read_text(encoding='utf-8'))))}\n")

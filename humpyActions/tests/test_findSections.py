"""Test the sections of requirements.

(AI generated docstring)
"""
from __future__ import annotations

from humpyActions.findSections import findSections
from humpyActions.tests import assertEqualTo
from typing import Any
import pytest

@pytest.mark.parametrize('pyproject, expected', (
	pytest.param({'project': {}}, [''], id='projectOnly'),
	pytest.param({'project': {'optional-dependencies': {'plot': [], 'audio': []}}, 'dependency-groups': {'testing': [], 'docs': []}}
		, ['', '--extra plot', '--extra audio', '--group testing', '--group docs'], id='extrasAndGroups'),
))
def test_findSections(pyproject: dict[str, Any], expected: list[str]) -> None:
	assertEqualTo(findSections(pyproject), expected, findSections.__name__, pyproject)

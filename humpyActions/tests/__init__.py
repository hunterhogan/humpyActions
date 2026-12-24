"""Tests of the actions.

(AI generated docstring)

Run `pytest` from the root of the checkout with the `testing` group installed. A server on this computer takes the place
of the GitHub API, and empty wheels take the place of PyPI. The workflow `actionTests.yml` tests each `action.yml` on a runner.
"""
from __future__ import annotations

from humpyActions.tests.conftestGitHub import GitHubFake as GitHubFake
from humpyActions.tests.conftestPackages import passWithNeeded吗 as passWithNeeded吗, writeWheel as writeWheel
from hunterMakesPy.tests import assertEqualTo as assertEqualTo

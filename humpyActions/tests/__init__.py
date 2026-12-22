"""Tests of the actions.

(AI generated docstring)

Run `pytest` from the root of the checkout with the `testing` group installed. A server on this computer takes the place
of the GitHub API. The workflow `actionTests.yml` tests each `action.yml` on a runner.
"""
from __future__ import annotations

from humpyActions.tests.conftestGitHub import GitHubFake as GitHubFake
from hunterMakesPy.tests import assertEqualTo as assertEqualTo

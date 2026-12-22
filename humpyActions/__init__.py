"""Run the logic of Hunter's GitHub Actions workflows as checked and tested Python.

(AI generated docstring)

Each composite action of this repository is a folder that has an `action.yml`, and each action runs the module of this
package that has the same name as the folder. A runner executes the module as a file, without installing this package, so
a module imports only the standard library. `makeTestbeds` also needs `packaging`, which it lists in its first lines.

Contents
--------
Modules
	checkWheel
		Check that a wheel has every tracked file and that every module in it imports.
	commitMinimums
		Commit a changed `pyproject.toml` through the GitHub API and start the workflow again.
	findSections
		List the sections of requirements in `pyproject.toml` as arguments for uv.
	makeRelease
		Make the GitHub release of the version in `pyproject.toml` if it does not exist.
	makeTestbeds
		List the runners and the versions of Python on which to test a project.
	writeRequirements
		Write the files and the environment variables with which uv resolves minimum versions.
"""
from __future__ import annotations

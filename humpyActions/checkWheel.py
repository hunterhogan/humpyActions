"""Check that a wheel has every tracked file and that every module in it imports.

(AI generated docstring)

The `checkWheel` action runs this module in the root of a repository, with the Python in which pip installed the wheel. The
table `[tool.wheelTest]` in `pyproject.toml` holds the exceptions of the project. `filesExcluded` lists patterns of tracked
files that the wheel leaves out. `modulesOptional` maps each module that needs an extra to the import name that the module
lacks without the extra.

Contents
--------
Functions
	checkWheel
		Report the missing files and the modules that do not import as expected.
	findMissing
		List the tracked files of the packages that the wheel lacks.
	getModule
		Get the import name of a module.
	getPackages
		List the packages and the modules at the top of the wheel.
	importModule
		Import a module in a new process and return the error.
	isExcluded吗
		Tell whether the wheel leaves out a file on purpose.
	isModule吗
		Tell whether a file of the wheel is a module to import.
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from fnmatch import fnmatch
from functools import partial
from itertools import filterfalse
from operator import itemgetter, methodcaller
from pathlib import Path, PurePosixPath
from typing import Any, TYPE_CHECKING
from zipfile import ZipFile
import json
import os
#=SIN= `subprocess`: only a new process imports each module without the modules that other imports loaded.
# ruff: ignore[suspicious-subprocess-import]
import subprocess
import sys
import tomllib

if TYPE_CHECKING:
	from collections.abc import Collection, Iterable

def getPackages(boxOfFilename: Collection[str]) -> list[str]:
	"""List the packages and the modules at the top of the wheel.

	(AI generated docstring)

	Parameters
	----------
	boxOfFilename : Collection[str]
		The files of the wheel.

	Returns
	-------
	listPackages : list[str]
		The first part of each filename, without the folder `*.dist-info`.
	"""
	return [*filterfalse(methodcaller('endswith', '.dist-info'), dict.fromkeys(map(itemgetter(0), map(methodcaller('partition', '/'), boxOfFilename))))]

def isExcluded吗(filesExcluded: Collection[str], filename: str) -> bool:
	"""Tell whether the wheel leaves out a file on purpose.

	(AI generated docstring)

	Parameters
	----------
	filesExcluded : Collection[str]
		The patterns of `[tool.wheelTest]`, such as `mapFolding/tests/data/*`.
	filename : str
		A tracked file.

	Returns
	-------
	excluded吗 : bool
		`True` if `filename` matches a pattern, or if the name of the file or of one of its folders starts with a dot.
	"""
	return '/.' in filename or any(map(partial(fnmatch, filename), filesExcluded))

def findMissing(boxOfFilename: Collection[str], boxOfTracked: Iterable[str], filesExcluded: Collection[str]) -> list[str]:
	"""List the tracked files of the packages that the wheel lacks.

	(AI generated docstring)

	Parameters
	----------
	boxOfFilename : Collection[str]
		The files of the wheel.
	boxOfTracked : Iterable[str]
		The files that Git tracks in the repository.
	filesExcluded : Collection[str]
		The patterns of `[tool.wheelTest]`, such as `mapFolding/tests/data/*`.

	Returns
	-------
	listMissing : list[str]
		The tracked files that belong in the wheel, but are not in it.
	"""
	prefixes: tuple[str, ...] = tuple(map('{}/'.format, getPackages(boxOfFilename)))
	return [*filterfalse(partial(isExcluded吗, filesExcluded), filter(methodcaller('startswith', prefixes)
		, filterfalse(frozenset(boxOfFilename).__contains__, boxOfTracked)))]

def isModule吗(filename: str) -> bool:
	"""Tell whether a file of the wheel is a module to import.

	(AI generated docstring)

	Parameters
	----------
	filename : str
		A file of the wheel.

	Returns
	-------
	module吗 : bool
		`True` for a Python file, except a file in a folder `tests` and a file `__main__.py`, which runs a program.
	"""
	pathFilename: PurePosixPath = PurePosixPath(filename)
	return pathFilename.suffix == '.py' and 'tests' not in pathFilename.parts and pathFilename.stem != '__main__'

def getModule(filename: str) -> str:
	"""Get the import name of a module.

	(AI generated docstring)

	Parameters
	----------
	filename : str
		A Python file of the wheel, such as `mapFolding/__init__.py`.

	Returns
	-------
	module : str
		The import name, such as `mapFolding`.
	"""
	return filename.removesuffix('.py').replace('/', '.').removesuffix('.__init__')

def importModule(module: str) -> str:
	"""Import a module in a new process and return the error.

	(AI generated docstring)

	A new process also finds a circular import, which an earlier import of another module can hide. The option `-P` keeps the
	process from importing the checkout instead of the installed wheel.

	Parameters
	----------
	module : str
		The import name of the module.

	Returns
	-------
	error : str
		The last line of the error, or empty text if the module imports.
	"""
	process: subprocess.CompletedProcess[str] = subprocess.run((sys.executable, '-P', '-X', 'utf8', '-c', f"import {module}")
		, check=False, encoding='utf-8', stderr=subprocess.PIPE)
	if process.returncode:
		return process.stderr.strip().rpartition('\n')[2].partition('. Did you mean:')[0] or f"exit code {process.returncode}"
	return ''

def checkWheel(boxOfFilename: Collection[str], boxOfTracked: Iterable[str], wheelTest: dict[str, Any]) -> bool:
	"""Report the missing files and the modules that do not import as expected.

	(AI generated docstring)

	The function writes a report to standard output.

	Parameters
	----------
	boxOfFilename : Collection[str]
		The files of the wheel, which pip installed in this Python.
	boxOfTracked : Iterable[str]
		The files that Git tracks in the repository.
	wheelTest : dict[str, Any]
		The table `[tool.wheelTest]` of `pyproject.toml`.

	Returns
	-------
	success吗 : bool
		`True` if the wheel lacks no file, each module in `modulesOptional` fails because it lacks its import name, and each
		other module imports.
	"""
	listMissing: list[str] = findMissing(boxOfFilename, boxOfTracked, wheelTest.get('filesExcluded', []))
	listModules: list[str] = [*map(getModule, filter(isModule吗, boxOfFilename))]
	with ThreadPoolExecutor(os.cpu_count()) as executor:
		lookupError: dict[str, str] = dict(filter(itemgetter(1), zip(listModules, executor.map(importModule, listModules), strict=True)))
	modulesOptional: dict[str, str] = wheelTest.get('modulesOptional', {})
	lookupErrorExpected: dict[str, str] = dict(zip(modulesOptional
		, map("ModuleNotFoundError: No module named '{}'".format, modulesOptional.values()), strict=True))
	message: str = (f"{len(listModules)} modules in {' '.join(getPackages(boxOfFilename))}\n"
		f"Tracked files that the wheel lacks: {json.dumps(listMissing, indent=2)}\n"
		f"Modules that do not import: {json.dumps(lookupError, indent=2)}\n"
		f"Expected: {json.dumps(lookupErrorExpected, indent=2)}\n")
	sys.stdout.write(message)
	return not listMissing and lookupError == lookupErrorExpected

if __name__ == '__main__':
	with ZipFile(sys.argv[1]) as wheel:
		listFilename: list[str] = wheel.namelist()
	sys.exit(not checkWheel(listFilename, filter(None, sys.stdin.buffer.read().decode('utf-8').split('\0'))
		, tomllib.loads(Path('pyproject.toml').read_text(encoding='utf-8')).get('tool', {}).get('wheelTest', {})))

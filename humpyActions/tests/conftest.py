"""Fixtures that own the server, the installed modules, the wheels, and the projects of the tests.

(AI generated docstring)
"""
from __future__ import annotations

from functools import partial
from humpyActions import versionMinimums
from humpyActions.tests import GitHubFake, passWithNeeded吗, writeWheel
from humpyActions.tests.dataSamples.packages import boxOfWheels, lookupVersionsListed
from itertools import starmap
from threading import Thread
from typing import TYPE_CHECKING
import os
import pytest

if TYPE_CHECKING:
	from collections.abc import Iterator
	from pathlib import Path

@pytest.fixture
def github(request: pytest.FixtureRequest) -> Iterator[GitHubFake]:
	"""Yield a server on this computer that answers from `request.param`.

	(AI generated docstring)
	"""
	with GitHubFake(request.param) as github:
		thread: Thread = Thread(target=github.serve_forever, kwargs={'poll_interval': 0.01})
		thread.start()
		yield github
		github.shutdown()
		thread.join()

@pytest.fixture
def pathInstalled(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Path:
	"""Yield a folder from which a new Python process imports `sensors`, a package with two modules that do not import.

	(AI generated docstring)
	"""
	(tmp_path / 'sensors').mkdir()
	(tmp_path / 'sensors' / '__init__.py').touch()
	(tmp_path / 'sensors' / 'plot.py').write_text('import moduleAbsent\n', encoding='utf-8')
	(tmp_path / 'sensors' / 'stops.py').write_text('import os\nos._exit(13)\n', encoding='utf-8')
	monkeypatch.setenv('PYTHONPATH', os.fspath(tmp_path))
	return tmp_path

@pytest.fixture
def pathFilenamePyproject(monkeypatch: pytest.MonkeyPatch, pathWheels: Path, request: pytest.FixtureRequest, tmp_path: Path) -> Path:
	"""Yield a `pyproject.toml` that holds `request.param`, in the working directory, where uv finds only `pathWheels`.

	(AI generated docstring)
	"""
	monkeypatch.setenv('UV_FIND_LINKS', os.fspath(pathWheels))
	monkeypatch.setenv('UV_NO_INDEX', '1')
	monkeypatch.setenv('UV_OFFLINE', '1')
	monkeypatch.chdir(tmp_path)
	(tmp_path / 'pyproject.toml').write_bytes(request.param.encode())
	return tmp_path / 'pyproject.toml'

@pytest.fixture(scope='session')
def pathWheels(tmp_path_factory: pytest.TempPathFactory) -> Path:
	"""Yield a folder that holds `boxOfWheels`.

	(AI generated docstring)
	"""
	pathWheels: Path = tmp_path_factory.mktemp('wheels')
	tuple(starmap(partial(writeWheel, pathWheels), boxOfWheels))
	return pathWheels

@pytest.fixture
def versionsNeeded(monkeypatch: pytest.MonkeyPatch, request: pytest.FixtureRequest) -> dict[str, str]:
	"""Yield `request.param`, the only versions with which the tests of the project pass, and list `lookupVersionsListed` as PyPI.

	(AI generated docstring)
	"""
	monkeypatch.setattr(versionMinimums, 'getVersionsOnPyPI', lookupVersionsListed.__getitem__)
	monkeypatch.setattr(versionMinimums, 'versionsPassTests吗', partial(passWithNeeded吗, request.param))
	return request.param

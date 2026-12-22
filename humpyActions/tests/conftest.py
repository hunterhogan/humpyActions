"""Fixtures that own the server, the installed modules, and the commands of the tests.

(AI generated docstring)
"""
from __future__ import annotations

from humpyActions.tests import GitHubFake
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

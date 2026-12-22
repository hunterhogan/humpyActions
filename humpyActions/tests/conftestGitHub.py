"""A server that takes the place of the GitHub API.

(AI generated docstring)
"""
from __future__ import annotations

from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import Any, override
import json

class GitHubFake(HTTPServer):
	"""Answer each request from `lookupResponse`, and record the request in `listRequests`.

	(AI generated docstring)

	The keys of `lookupResponse` are a method and a path. The values are a status and a body.
	"""

	def __init__(self, lookupResponse: dict[tuple[str, str], tuple[int, Any]]) -> None:
		super().__init__(('127.0.0.1', 0), GitHubFakeHandler)
		self.lookupResponse: dict[tuple[str, str], tuple[int, Any]] = lookupResponse
		self.listRequests: list[tuple[str, str, str | None, Any]] = []
		self.url: str = f"http://127.0.0.1:{self.server_port}"

class GitHubFakeHandler(BaseHTTPRequestHandler):
	"""Handle one request to `GitHubFake`.

	(AI generated docstring)
	"""

	server: GitHubFake  # pyrefly: ignore[bad-override-mutable-attribute]  # ty: ignore[incompatible-mutable-override]

	def do_GET(self) -> None:
		body: bytes = self.rfile.read(int(self.headers.get('Content-Length', '0')))
		self.server.listRequests.append((self.command, self.path, self.headers['Authorization'], json.loads(body or b'null')))
		status, content = self.server.lookupResponse[self.command, self.path]
		self.send_response(status)
		self.end_headers()
		self.wfile.write(json.dumps(content).encode())

	do_POST = do_GET
	do_PUT = do_GET

	@override
	def log_message(self, format: str, *args: Any) -> None:
		"""Write nothing.

		(AI generated docstring)
		"""

"""The content of `pyproject.toml` files whose requirements are in `boxOfWheels`.

(AI generated docstring)
"""
from __future__ import annotations

pyprojectSensors: str = """\
[build-system]
requires = ["forge>=1.0"]

[project]
name = "sensors"
version = "0.1.0"
requires-python = ">=3.12"
dependencies = [
  "dial>=1.0",
  "gauge>=1.2",  # Reads the temperature.
  "probe<3,>=1.0",
]

[project.optional-dependencies]
plot = ["plotter>=1.0"]

[dependency-groups]
testing = ["tester>=1.0"]
docs = ["writer>=1.0"]

[tool.uv]
dependency-groups = { docs = { requires-python = ">=3.14" } }
"""

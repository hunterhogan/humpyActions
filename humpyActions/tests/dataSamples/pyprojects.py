"""The content of `pyproject.toml` files whose requirements are in `boxOfWheels`.

(AI generated docstring)
"""
from __future__ import annotations

pyprojectSensorKit: str = """\
[build-system]
requires = ["forge>=1.0"]

[project]
name = "Sensor.Kit"
version = "0.1.0"
requires-python = ">=3.12"
dependencies = ["dial>=1.0"]

[project.optional-dependencies]
all = ["sensor-kit[usb,south,Plot.It]"]
north = ["gauge>=1.2", "sensor-kit[south]"]
south = ["writer>=1.0", "sensor-kit[north]"]
Plot_It = ["plotter>=1.0"]
usb = ["probe>=1.0"]
portable = ["sensor-kit[all]; python_version < '3.10'", "sensor-kit[north]; python_version >= '3.10'"]
east = ["gauge>=1.2", "sensor-kit[west]; python_version >= '3.10'"]
west = ["writer>=1.0", "sensor-kit[east]; python_version < '3.14'"]

[dependency-groups]
docs = ["SENSOR_KIT [ plot-IT ] (>=0.1)"]
checking = ["tester[south]>=1.0", { include-group = "Docs" }]
complete = ["sensor-kit[all]"]
markers = ["sensor-kit[usb]; python_version < '3.10'", "sensor-kit[Plot_It]; python_version >= '3.10'"]
legacy = ["sensor-kit[all]; python_version < '3.10'", "sensor-kit[north]"]
markersOr = ["sensor-kit[portable]; python_version >= '3.10' or python_version < '3.9'"]
markersInnerExclude = ["sensor-kit[portable]; python_version >= '3.10'"]
markersOuterExclude = ["sensor-kit[portable]; python_version < '3.10'"]

[tool.uv.sources]
sensor-kit = { workspace = true }
"""
"""The project requires its own extras, and spells each name in more than one way.

(AI generated docstring)
"""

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

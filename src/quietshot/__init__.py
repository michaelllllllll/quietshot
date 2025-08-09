"""Top-level package for quietshot.

This package exposes functionality to process images by muting colors,
darkening, reducing contrast, blending in a low frequency version to
remove obvious subjects, and applying a motion blur. The command-line
interface provided in :mod:`quietshot.cli` wraps these functions and
allows you to process images from your terminal.
"""

from .processing import process_image  # noqa: F401
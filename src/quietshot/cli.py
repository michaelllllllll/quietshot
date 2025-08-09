"""Command‑line interface for the quietshot tool.

This module defines the entry point for the ``quietshot`` command installed
via the package’s ``pyproject.toml`` script definition. It parses
arguments, validates values and delegates to
:func:`quietshot.processing.process_image`. Use the ``--help`` flag to
see all available options.
"""

import argparse
import sys
from pathlib import Path

from .processing import process_image


def _positive_float(value: str) -> float:
    """Argparse type for positive floats.

    Raises an error if the value cannot be parsed or is not positive.
    """
    try:
        f = float(value)
    except ValueError:
        raise argparse.ArgumentTypeError(f"{value!r} is not a valid float")
    return f


def _positive_int(value: str) -> int:
    """Argparse type for positive integers.

    Raises an error if the value cannot be parsed or is not positive.
    """
    try:
        i = int(value)
    except ValueError:
        raise argparse.ArgumentTypeError(f"{value!r} is not a valid integer")
    if i < 0:
        raise argparse.ArgumentTypeError(f"{value!r} must be non‑negative")
    return i


def main(argv: list[str] | None = None) -> None:
    """Parse command‑line arguments and run the image processing pipeline.

    Parameters
    ----------
    argv: list[str], optional
        List of command‑line arguments excluding the program name. If
        ``None``, :func:`sys.argv` is used. This parameter exists to
        facilitate unit testing.
    """
    parser = argparse.ArgumentParser(
        prog="quietshot",
        description=(
            "Process an image by muting colours, darkening, blending in a low‑"
            "frequency version and applying a motion blur. The result is a calm, "
            "quiet rendering with no obvious subject."
        ),
    )
    parser.add_argument(
        "input",
        type=str,
        help="Path to the input image file.",
    )
    parser.add_argument(
        "-o",
        "--output",
        type=str,
        required=True,
        help="Path where the processed image will be saved.",
    )
    parser.add_argument(
        "--saturation",
        type=_positive_float,
        default=0.55,
        help="Multiplicative factor for colour saturation (default: 0.55)",
    )
    parser.add_argument(
        "--brightness",
        type=_positive_float,
        default=0.88,
        help="Multiplicative factor for brightness (default: 0.88)",
    )
    parser.add_argument(
        "--contrast",
        type=_positive_float,
        default=0.85,
        help="Multiplicative factor for contrast (default: 0.85)",
    )
    parser.add_argument(
        "--motion-length",
        type=_positive_int,
        default=20,
        help="Approximate length of the motion blur streak in pixels (default: 20)",
    )
    parser.add_argument(
        "--motion-angle",
        type=float,
        default=20.0,
        help="Angle of the motion blur in degrees (default: 20.0)",
    )
    parser.add_argument(
        "--lowpass-blend",
        type=_positive_float,
        default=0.3,
        help=(
            "Blend factor for mixing a low‑pass filtered copy of the image "
            "(default: 0.3). A higher value yields a softer image."
        ),
    )
    args = parser.parse_args(argv)
    # Validate that input exists
    input_path = Path(args.input)
    if not input_path.is_file():
        parser.error(f"Input file {input_path} does not exist or is not a file.")
    # Derive output path
    output_path = Path(args.output)
    # Ensure parent directory exists
    output_path.parent.mkdir(parents=True, exist_ok=True)
    # Run processing
    process_image(
        str(input_path),
        str(output_path),
        saturation=args.saturation,
        brightness=args.brightness,
        contrast=args.contrast,
        motion_length=args.motion_length,
        motion_angle=args.motion_angle,
        lowpass_blend=args.lowpass_blend,
    )


if __name__ == "__main__":
    main()
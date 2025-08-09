"""Image processing routines for the quietshot project.

This module exposes a set of helper functions to adjust image properties
such as saturation, brightness and contrast, apply a low‑frequency blend
to suppress obvious subjects, and apply a motion blur effect at a
specified angle and strength. The primary entry point is
``process_image`` which composes these effects into a sensible
pipeline.

The goal of these transformations is to produce a subtle, muted
photograph: colors are desaturated, the picture is slightly darkened
and de‑contrasted, a low‑pass filtered copy is blended in to remove
fine detail, and finally a medium strength motion blur is applied.
The defaults are tuned to create a calm, “quiet” result, but each
parameter can be adjusted by the caller.

Typical usage::

    from quietshot.processing import process_image
    process_image("input.jpg", "output.jpg")

"""
from __future__ import annotations

import math
import numpy as _np
from PIL import Image, ImageEnhance, ImageFilter


def _motion_blur_kernel(length: int, angle: float) -> _np.ndarray:
     """Construct a motion blur convolution kernel.

     The kernel is a square matrix with a line of ones oriented at the given
     angle running through its centre. Pixels falling more than 0.5 pixels
     away from this line are set to zero. The kernel is normalised so that
     the sum of all coefficients is one.

     Parameters
     ----------
     length: int
         Nominal length of the blur. If even, it is incremented to ensure
         an odd kernel size so the blur is symmetric about the centre.
     angle: float
         Angle of the motion blur in degrees, measured clockwise from
         the horizontal axis.

     Returns
     -------
     numpy.ndarray
         A 2‑D kernel suitable for use with :class:`PIL.ImageFilter.Kernel`.
     """
     # Ensure length is a positive integer and odd
     size = max(int(length), 1)
     if size % 2 == 0:
         size += 1
     centre = size // 2
     # Convert angle to radians; PIL uses a coordinate system where y increases
     # downwards, so invert the angle to get a visual motion in the expected
     # direction.
     theta = math.radians(angle % 360)
     cos_t = math.cos(theta)
     sin_t = math.sin(theta)
     # Precompute denominator for distance to line
     # The line passes through the kernel centre and has direction (cos_t, sin_t).
     kernel = _np.zeros((size, size), dtype=float)
     for i in range(size):
         for j in range(size):
             # Coordinates relative to centre (x to the right, y down)
             y = i - centre
             x = j - centre
             # Perpendicular distance from (x, y) to the line through the
             # centre with direction (cos_t, sin_t) can be computed via the
             # cross product magnitude divided by the length of the direction
             # vector. Since the direction vector has length one, denominator
             # is one.
             # distance = |x * sin(theta) - y * cos(theta)|
             distance = abs(x * sin_t - y * cos_t)
             if distance < 0.5:
                 kernel[i, j] = 1.0
     # Normalise the kernel to preserve brightness
     total = kernel.sum()
     if total > 0:
         kernel /= total
     else:
         # In the unlikely event no pixels were set, fall back to a no‑op kernel
         kernel[centre, centre] = 1.0
     return kernel


def _apply_motion_blur(image: Image.Image, length: int, angle: float) -> Image.Image:
    """Apply a directional motion blur to the image.

    This implementation simulates motion blur by averaging multiple
    shifted copies of the image along a line oriented at ``angle``.
    Each shifted copy is offset by an integer number of pixels derived
    from the ``length`` and ``angle``, and the final result is the mean
    of these copies. This avoids the limitations of Pillow's built‑in
    kernel filtering (which has size restrictions) and works for
    arbitrary blur lengths.

    Parameters
    ----------
    image: PIL.Image.Image
        Input image in RGB mode.
    length: int
        Number of samples along the motion path. Must be positive.
    angle: float
        Angle of the blur in degrees. Zero degrees corresponds to
        horizontal blur towards the right. Positive angles rotate the
        motion clockwise.

    Returns
    -------
    PIL.Image.Image
        The blurred image.
    """
    if length <= 0:
        return image
    # Convert image to numpy array for efficient shifting and averaging
    arr = _np.array(image, dtype=_np.float32)
    h, w = arr.shape[:2]
    # Prepare output accumulator
    acc = _np.zeros_like(arr, dtype=_np.float32)
    # Compute directional offsets
    theta = math.radians(angle)
    dx = math.cos(theta)
    dy = math.sin(theta)
    # Centre index; ensures blur is symmetric around the original image
    centre = (length - 1) / 2.0
    for i in range(length):
        # Distance from centre along the motion vector
        offset_fraction = i - centre
        shift_x = int(round(offset_fraction * dx))
        shift_y = int(round(offset_fraction * dy))
        # Determine padding amounts; positive shift_x means image is moved
        # right, so pad on the left; negative shift_x pads on the right.
        pad_left = max(shift_x, 0)
        pad_right = max(-shift_x, 0)
        pad_top = max(shift_y, 0)
        pad_bottom = max(-shift_y, 0)
        # Pad the array by extending edge values so that rolling
        # doesn't wrap around.
        padded = _np.pad(
            arr,
            ((pad_top, pad_bottom), (pad_left, pad_right), (0, 0)),
            mode="edge",
        )
        # Crop the shifted region corresponding to the original image size
        start_y = pad_top - shift_y
        start_x = pad_left - shift_x
        # Extract the region
        cropped = padded[start_y : start_y + h, start_x : start_x + w]
        # Accumulate
        acc += cropped
    # Average the accumulated result
    acc /= float(length)
    # Clip to valid range and convert back to uint8
    acc = _np.clip(acc, 0, 255).astype("uint8")
    return Image.fromarray(acc, mode=image.mode)


def _apply_lowpass_blend(image: Image.Image, blend_ratio: float) -> Image.Image:
     """Blend the image with a heavily blurred copy to suppress detail.

     The blurred copy acts as a low‑frequency component. A higher blend ratio
     yields a softer image with less obvious subjects.

     Parameters
     ----------
     image: PIL.Image.Image
         Input image.
     blend_ratio: float
         Factor between 0 and 1 controlling how much of the blurred image
         contributes to the result. A value of 0 leaves the image untouched,
         whereas 1 yields the blurred copy.

     Returns
     -------
     PIL.Image.Image
         The blended image.
     """
     if blend_ratio <= 0:
         return image
     # Use a relatively large box blur to remove detail; Gaussian blur would
     # also work but box blur is faster and suffices for our purpose.
     radius = max(image.size) // 10 or 10
     lowpass = image.filter(ImageFilter.BoxBlur(radius))
     return Image.blend(image, lowpass, min(max(blend_ratio, 0.0), 1.0))


def process_image(
     input_path: str,
     output_path: str,
     saturation: float = 0.55,
     brightness: float = 0.88,
     contrast: float = 0.85,
     motion_length: int = 20,
     motion_angle: float = 20.0,
     lowpass_blend: float = 0.3,
 ) -> None:
     """Process an image according to the quietshot pipeline.

     The image at ``input_path`` is opened, converted to RGB and then
     processed as follows:

       1. Desaturate by the ``saturation`` factor (<1 reduces colour)
       2. Darken via the ``brightness`` factor (<1 darkens)
       3. Reduce contrast via the ``contrast`` factor (<1 lowers contrast)
       4. Blend in a low‑frequency version via ``lowpass_blend``
       5. Apply a directional motion blur via ``motion_length`` and ``motion_angle``

     Parameters
     ----------
     input_path: str
         Path to the input image file.
     output_path: str
         Path where the processed image will be saved. The format is
         inferred from the file extension.
     saturation: float, optional
         Multiplicative factor for colour saturation. Values less than
         one mute the colours. Defaults to 0.55.
     brightness: float, optional
         Multiplicative factor for brightness. Values less than one
         darken the image. Defaults to 0.88.
     contrast: float, optional
         Multiplicative factor for contrast. Values less than one
         reduce contrast. Defaults to 0.85.
     motion_length: int, optional
         Approximate length of the motion blur streak in pixels. Zero
         disables the blur. Defaults to 20.
     motion_angle: float, optional
         Angle of the motion blur in degrees. Defaults to 20 degrees.
     lowpass_blend: float, optional
         Blend factor for mixing a blurred copy of the image. Defaults
         to 0.3.
     """
     img = Image.open(input_path).convert("RGB")
     # Desaturate
     if saturation is not None:
         saturator = ImageEnhance.Color(img)
         img = saturator.enhance(float(saturation))
     # Adjust brightness
     if brightness is not None:
         brightener = ImageEnhance.Brightness(img)
         img = brightener.enhance(float(brightness))
     # Adjust contrast
     if contrast is not None:
         contraster = ImageEnhance.Contrast(img)
         img = contraster.enhance(float(contrast))
     # Blend in low‑frequency image
     if lowpass_blend is not None and float(lowpass_blend) > 0:
         img = _apply_lowpass_blend(img, float(lowpass_blend))
     # Apply motion blur
     if motion_length is not None and int(motion_length) > 0:
         img = _apply_motion_blur(img, int(motion_length), float(motion_angle or 0.0))
     # Save output
     img.save(output_path)
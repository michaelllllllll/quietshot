 # quietshot

 _A calming image processor: mute colours, darken tones, reduce contrast, blend in a low‑frequency copy and add a gentle motion blur._

 ## Features

 * **Desaturate** – Lower the saturation of your photo so that colours feel subdued and subtle.
 * **Darken and de‑contrast** – Reduce brightness and contrast for a moodier ambience.
 * **Low‑frequency blend** – Merge the original with a heavy blur to remove distracting detail and prevent a dominant subject from emerging.
 * **Motion blur** – Apply a directional motion blur of configurable length and angle for that dreamy, in‑motion effect.
 * **Command‑line interface** – Use the tool from your terminal and adjust parameters to taste.

 ## Installation

 You need Python ≥ 3.8 with [Pillow](https://python-pillow.org/) and [NumPy](https://numpy.org/) installed. If you install from the source repository, the dependencies are declared in the `pyproject.toml` and will be pulled in automatically. To install in an isolated environment:

 ```bash
 python -m venv .venv
 source .venv/bin/activate  # on Windows use .\.venv\Scripts\activate
 pip install --upgrade pip
 pip install .
 ```

 After installation you will have a new command `quietshot` available on your PATH.

 ## Usage

 To process an image, supply the input path and output path. The defaults create a tastefully muted result:

 ```bash
 quietshot input.jpg -o output.jpg
 ```

 You can customise the transformations via command‑line options:

 | Option | Description | Default |
 |-------:|------------|:-------|
 | `--saturation` | Multiplicative factor for colour saturation. Values < 1 mute colours; > 1 increase them. | 0.55 |
 | `--brightness` | Multiplicative factor for brightness. Values < 1 darken the image. | 0.88 |
 | `--contrast` | Multiplicative factor for contrast. Values < 1 reduce contrast. | 0.85 |
 | `--lowpass-blend` | Blend factor for mixing a low‑pass filtered version of the image. Higher values yield a softer image. | 0.30 |
 | `--motion-length` | Approximate length of the motion blur streak in pixels. Set to 0 to disable. | 20 |
 | `--motion-angle` | Angle of the motion blur in degrees (0 = horizontal). | 20.0 |

 Example with customised options:

 ```bash
 quietshot portrait.jpg -o portrait_quiet.jpg \
   --saturation 0.45 \
   --brightness 0.80 \
   --contrast 0.75 \
   --lowpass-blend 0.4 \
   --motion-length 30 \
   --motion-angle 10
 ```

## Graphical User Interface

If you prefer a point‑and‑click workflow, quietshot also provides a simple GUI. Launch it with the command:

```bash
quietshot-gui
```

The interface opens in full‑screen mode (press **Esc** to toggle out of full‑screen) and lets you browse for an input image and choose an output directory using standard file dialogs. The chosen output directory is remembered between sessions, so the next time you run the GUI it defaults to your last location. Once you've selected your image and destination, click **Process** to apply the default quietshot effects.

 ## Contributing

 Contributions, bug reports and feature requests are welcome! Please file an issue or open a pull request on GitHub.

 ## License

 This project is licensed under the MIT License – see the [LICENSE](LICENSE) file for details.
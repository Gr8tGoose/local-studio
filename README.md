# Local Studio

A local browser interface for creating images and short animations with ComfyUI on Apple silicon. It uses an existing ComfyUI installation and stores prompts and generated media on the local machine. The repository contains the application source, not the large model weights or generated content.

## Features and limitations

- Text-to-image with Stable Diffusion 1.5.
- Image-to-video with Stable Video Diffusion XT.
- Text-to-video first creates a still image, then animates it. The video model does not use the prompt to direct motion.
- Local gallery, MP4 export, progress, and a stop control. Outputs are saved under `~/ComfyUI-Shared/output/Studio`.
- Clips are silent at 512 × 288, 6 fps, 8 or 14 frames. Quality and motion are limited. On an M3 MacBook Air with 16 GB shared memory, an eight-frame draft took about three minutes for image animation and five and a half minutes for the two-stage text workflow.
- No additional content filter or visible watermark is added by Local Studio. Model licenses and restrictions still apply. See the [Stable Diffusion 1.5 model card](https://huggingface.co/Comfy-Org/stable-diffusion-v1-5-archive) and [Stable Video Diffusion XT model card](https://huggingface.co/stabilityai/stable-video-diffusion-img2vid-xt); the latter has separate commercial-use terms.

## Requirements

The current app is tailored to macOS on Apple silicon and the particular directory layout below. A standard ComfyUI installation may use different locations, so verify them before installing. See the [official ComfyUI installation guide](https://docs.comfy.org/installation/system_requirements).

- ComfyUI: `~/ComfyUI-Installs/ComfyUI/ComfyUI/main.py`
- Its Python environment: `~/ComfyUI-Installs/ComfyUI/standalone-env/bin/python`, including ComfyUI's requirements, PyTorch, aiohttp, and Pillow
- Shared models: `~/ComfyUI-Shared/models/checkpoints/`

Place the following independently obtained files in that checkpoints directory. Model downloads total approximately 11.7 GB and are not included in this repository:

- [`v1-5-pruned-emaonly-fp16.safetensors`](https://huggingface.co/Comfy-Org/stable-diffusion-v1-5-archive/blob/main/v1-5-pruned-emaonly-fp16.safetensors) (2.13 GB)
- [`svd_xt.safetensors`](https://huggingface.co/stabilityai/stable-video-diffusion-img2vid-xt/blob/main/svd_xt.safetensors) (9.56 GB)

When the app starts its own ComfyUI process, it disables external custom nodes and online API nodes. If it reuses an existing process, that process retains its own settings. It was tested against ComfyUI 0.30.2 with the MPS backend; other versions and hardware have not been verified. The app binds to `127.0.0.1` on ports 8190 and 8189. It reuses a running service on 8189; reserve that port for the intended local ComfyUI instance.

## Install the launcher

On a Mac that meets the requirements above, run `./install-launcher.sh` from this directory. This copies the two source files into `~/Library/Application Support/Local Studio` and creates `~/Applications/Local Studio.app`. It does not install ComfyUI or download models. Open the app from Applications and wait for “Local engine ready.” Click **Stop engine** when finished; closing the browser tab alone does not stop it. If Local Studio connected to an already-running ComfyUI process, Stop engine closes Local Studio but does not stop that independently started process.

The tested installation on the original machine uses `/Applications/Local Studio.app`; the source installer uses the per-user Applications folder. Reinstalling the launcher replaces the support copies of `server.py` and `index.html`. The user’s generated media and models are not part of the installation script.

## Development

Run the server with the ComfyUI environment's Python and open `http://127.0.0.1:8190/`. The app starts its own local ComfyUI process when port 8189 is unavailable. `server.py` and `index.html` are the runtime source files. Generated files, local logs, models, virtual environments and app bundles are excluded from version control. Uploaded images are copied into `~/ComfyUI-Shared/input`; prompts and workflow data may also be stored locally in ComfyUI history, logs, or output metadata. Do not expose either local server to an untrusted network.

## Tests

Run `"$HOME/ComfyUI-Installs/ComfyUI/standalone-env/bin/python" -m unittest discover -s tests -v` to check workflow construction. These fast checks do not load models or verify GPU generation. Image and short-video generation were manually tested on the hardware described above; other installations are not yet verified.

## Source permissions

No open-source license has been selected for the Local Studio source. Public visibility alone does not grant an open-source license. The separately downloaded models have their own license terms.

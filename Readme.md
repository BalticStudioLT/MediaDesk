# MediaDesk Studio

Windows desktop app for searching footage by speech, images or screen text, making selects for Resolve, reviewing duplicates, and creating verified H.265 derivatives for supported camera files.

## Setup

Use Windows 10/11, Python 3.13 with Tk, and a full FFmpeg build with ffmpeg, ffprobe and ffplay on PATH. The encoder needs libx265. Run in PowerShell from the checkout.

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe download_models.py
.\.venv\Scripts\python.exe -m unittest -v test_studio
.\Open.cmd
```

The downloader retrieves about 1 GB of pinned Paprika and CLIP models from Hugging Face. Processing uses local models. CPU is the default. For a compatible NVIDIA driver, CUDA speech inference additionally needs the NVIDIA cuBLAS and cuDNN runtime packages in the same environment.

```powershell
.\.venv\Scripts\python.exe -m pip install nvidia-cublas-cu12 nvidia-cudnn-cu12
```

No footage, database, transcripts, model weights or personal settings are distributed. A clean checkout opens an empty library. Adding files and starting the queue are separate actions. Use a short test clip first. Keep the checkout on a writable local drive. The root Git ignore list intentionally admits only project files. See the [Studio guide](Studio-guide.md) for workflow, sample mode and third-party credits.

## Search

Speech uses Lithuanian word prefixes and ignores most accents. Try `šventė` or `miesto`. Visual uses English descriptions such as `restaurant`. It ranks the nearest sampled frames, even if none are relevant. Files searches paths. Double-click to play the original near a result. The FFplay window closes with Q. Export transcripts writes a CSV with source paths and segment times in seconds.

Speech uses voice activity detection, and quiet passages, songs or languages other than Lithuanian can produce omissions or false transcripts. Visual search can miss short shots, faces near frame edges and details between samples. No identity matching is performed. The SQLite database includes paths, transcript text, technical metadata, thumbnails and CLIP vectors. Treat the local database and any exports as private. This app does not upload media.

## Index queue

No jobs run on launch. Add specific files or a project folder, select the frame interval, then use Start. CUDA uses the GPU for speech. CPU uses four threads. Image analysis uses CPU. Pause stops after the current inference or frame read. Closing the window does not stop jobs already started. Restart the app and use Start to resume after a reboot. Saved chunks are two minutes long. Already indexed portions retain their previous frame interval.

Queue only stable local or mapped paths. A and K are excluded. Use a short pilot before a large job. It reads all audio streams separately and can index similar recordings more than once. Files with neither a usable audio track nor a decodable video track may fail. BRAW, R3D and proprietary camera formats outside the supported list require separate proxies. The queue checks for at least 8 GB free on the database drive. Clear waiting list removes nonrunning jobs, including completed entries, without erasing the searchable database.

## Preserve camera data

Select a supported nonfragmented Sony RTMD MP4 or Atomos MOV. Pick a separate output folder with room for both the temporary video and the finished file. Choose a CRF and preset. The encoder retains resolution and frame timing and writes H.265 10-bit 4:2:0. Color subsampling, original codec-specific bitstream data and some video-level metadata can change. Physical camera descriptors and XML describe the original acquisition and may refer to the original codec, size or card. Matching same-folder sidecars are copied, not entire card trees.

Each new package includes a verification report. The app checks track bytes, timing fields, frame counts, tags, decodability and recognized Sony gyro records. The output video hash covers the new encoded samples. This does not certify playback in a particular editor. Validate color, timecode, audio, stabilization and relinking there before relying on a derivative. A gyro count of zero does not establish that no motion data exists. The app leaves originals intact and refuses existing package names. Preserve card backups, project files and contractual retention copies independently.

## Attribution

Paprika Whisper LT v3 by Kristijonas Jakubsonas, quantized to CT2 int8 by RobertasTa, CC BY 4.0. https://huggingface.co/kristijonas/paprika-whisper-lt-v3 and https://huggingface.co/RobertasTa/paprika-whisper-lt-v3-ct2-int8 . License https://creativecommons.org/licenses/by/4.0/

OpenAI CLIP ViT-B/32, quantized ONNX conversion by Xenova. https://huggingface.co/Xenova/clip-vit-base-patch32 . See models/clip/LICENSE.

Sony gyro field interpretation follows the E43B description in https://github.com/AdrianEddy/telemetry-parser/blob/master/src/sony/rtmd_tags.rs .


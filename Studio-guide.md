# MediaDesk Studio

Open **Open.cmd**. A new clone contains no samples. To lock the interface for a demonstration, create an empty file named `sample-only` beside desk.pyw before launch. The optional local `sample-previews.json` file lists MP4 preview filenames as a JSON array, relative to the parent of the app folder. Both files are ignored by Git. The examples below refer to the development demo.

## Sample tour

1. Try **Speech + scene**. In Combined mode, `šventė | crowd` filters transcript segments by Lithuanian words and ranks nearby frames by the English prompt. This considers up to 2,000 speech matches with 15-second margins for nearby frames. Similarity scores do not guarantee relevance.
2. Select a result. **Similar frames** uses the nearest indexed frame as a reference. **Search by image** accepts a local screenshot.
3. Choose **+ Select**. In **Selects**, adjust in and out times in seconds relative to the file, reorder clips and edit marker notes. **Export FCPXML** makes a timeline file. The first clip sets the timeline format. Source timecode is used when available. Check edit points for variable and mixed frame rates. The sample timeline references the first six seconds of each original. No editor project has been modified.
4. Choose **Subtitles + JSON** on a speech result. Each export creates a new folder with SRT, WebVTT, two transcript JSON formats and a metadata JSON with combined search chunks. Long subtitles from the cached demo use approximate subdivisions because the previous version stored segment times only. Future transcripts use word times to form Paprika cues. Multiple audio tracks may overlap. Proofread before publishing.
5. **Duplicates** compares five corresponding grayscale frames from clips of similar duration. Similarity is 100 × (1 − mean absolute pixel error / 255). The 20 sample pairs come from two groups of five encodes. Avoid adding up their sizes. Visual matches may differ in audio, color, edits or metadata. Only equal size and matching full SHA-256 earn an exact label. Decisions are notes only. Recheck after changes.
6. In **Archive**, choose delivery dates for future review or keep a source indefinitely. No automatic expiry. **Verify sample copies** checks stored track hashes and gyro counts and lists vendor UUIDs. Newly created packages also check 1KeyTranscoder's track flags and vendor UUID hashes against the original. The two demo packages predate this extra comparison. They have independently verified timed track hashes.
7. In **Index queue**, **Tag frames** runs a local CLIP label shortlist and **Read screen text** runs Windows OCR on cached thumbnails. Search with **Screen text**. No text was recognized on the demo frames. A separate test title card passed. Recognition depends on installed language packs and thumbnail resolution. Rerun these two actions after indexing new files.

## Scope

When enabled, sample mode locks indexing and archive copy creation. Sample playback opens the referenced source at the selected time and limits duration to the indexed range. Browsing uses the local database. To change modes later, use the explicit control on Index queue and reopen the app. No automatic scans start. A and K remain excluded. There is no Tdarr installation, auto-delete, cloud processing or automatic Resolve import.

Back up MediaDesk with the app and worker closed. Leave the previews in the parent folder for comparison. Exports can contain private text and original paths. See Readme.md for requirements and preservation limitations.

## Source and licenses

Replaceable Python source and license files are in vendor.

- [1KeyTranscoder](https://github.com/Eureka175/1KeyTranscoder/tree/e86b0dd962a592f2e54a13fad0a6716298f78184), LGPL-3.0-or-later. Unmodified preservation/isobmf.py in vendor/onekey for UUID inspection, track flags and SHA-256. No full transcoder or Gyroflow backend.
- [Paprika](https://github.com/kristijonasatpro/paprika/tree/f9e212404656ecb237e3a65ca9b5220a2f1079d3), Apache-2.0. Unmodified transcribe_file.py in vendor/paprika supplies subtitle cue grouping and layout. The existing Lithuanian CT2 model runs separately. Diarization is not enabled.
- [AI Video Indexer](https://github.com/LeonitusVIII/ai-video-indexer/tree/5621d04e73b0a0b2270b5b421a135702ad38455c), MIT. vendor/indexer contains disk_space.py plus build_search_chunks extracted from scripts/build_metadata.py with attribution.
- [VideoSeek](https://github.com/6v17/VideoSeek), [StoryToolkitAI](https://github.com/octimot/StoryToolkitAI) and [Video Duplicate Finder](https://github.com/0x90d/videoduplicatefinder) informed the design. MediaDesk independently implements screenshot search, OCR, timeline export, transcript adapters and visual comparisons. These apps are not bundled. Live Resolve and StoryToolkitAI imports remain untested.


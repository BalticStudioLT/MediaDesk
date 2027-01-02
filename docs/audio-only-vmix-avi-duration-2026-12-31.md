# Audio-only vMix AVI files can lack container duration

Verified on FFmpeg/ffprobe 8.1.1 and local MediaDesk revision `e3d8f15` on 2026-12-31.

## Observation
Four AVI inputs reported a vMix video stream descriptor with duration 0, no readable video packets, and a 48 kHz four-channel PCM float audio stream with positive sample and packet counts. The container omitted `format.duration`. `ffprobe -count_packets` completed successfully for all four. Decoding the first audio stream to raw float PCM using `ffmpeg -v error -i <input> -map 0:a:0 -vn -c:a pcm_f32le -f f32le pipe:1` succeeded for all four, with exact byte counts consistent with the header's audio sample counts and no stderr. No source size or mtime changed; no decoded audio was saved. Adjacent camera AVI files had positive video and container duration.

## Current failure
`library.index` accesses `info['format']['duration']` before registration; `catalog.register` also requires this field. The failure appears as `KeyError('duration')`. A stream descriptor alone is not proof of actual video frames. Do not retry these as a missing codec or report them as corrupt solely because duration is absent.

## Candidate (not implemented)
Use bounded evidence to distinguish an empty video stream from a genuinely present one; derive audio-only duration from validated sample count/sample rate or packet timestamps if container duration is missing. Pass a consistent normalized duration to both index and register; do not generate thumbnails for proven audio-only files. Preserve raw probe metadata separately. Reject missing/invalid/nonpositive duration when no defensible fallback exists. Test synthetic audio-only AVI, ordinary video+audio, missing sample count, truncated audio, misleading video stream descriptor, nonzero video packets, and catalog resume consistency. Keep production queue unchanged until regression and controlled retry acceptance.

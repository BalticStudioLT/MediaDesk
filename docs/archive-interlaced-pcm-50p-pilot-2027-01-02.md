# Interlaced eight-channel PCM archive pilot — 2027-01-02

The existing progressive archive cohort has reached its terminal boundary. Do not silently include interlaced MXF inputs in that worker. Two small, separate, copy-only pilots tested a possible viewing/archive derivative. No source was replaced; no production worker or editor project changed.

## Isolated controls

Both sources were 1920 × 1080 MPEG-2 4:2:2, top-field-first 25 frames/s, 8 separate mono 48 kHz 24-bit PCM tracks, with non-drop 25 fps timecode. The original file bytes, length and modification time were unchanged before/after. Output was MOV HEVC Main10 1920 × 1080 4:2:0 progressive, using bwdif send_field (tff), NVIDIA p5 VBR 8 Mb/s, max 12 Mb/s, 24 Mb buffer, full-resolution multipass, spatial AQ, lookahead 32, all eight PCM tracks stream-copied. Original XML sidecars were copied separately and SHA-256 verified. Full output decoding succeeded.

| Control | Duration | Source frames | Output frames | Source bytes | MOV bytes | SSIM versus deinterlaced 4:2:0 reference |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| A | 2.16 s | 54 | 108 | 17,446,460 | 4,802,914 | 0.994790 |
| B | 14.96 s | 374 | 748 | 113,974,844 | 33,157,614 | 0.986666 |

Both output streams were 50 fps progressive with exactly twice the decoded frame count and matching duration. All eight decoded PCM SHA-256 values matched in original stream order for each source, with matching codec, rate, channel count, sample depth, start/duration. The converted timecode track and video tags report the same clock time at 50 fps, with the original 25 fps frame component doubled. Source probe JSON (including original timecode and package IDs) and output probe JSON retained privately. Source range and transfer were TV/bt709; source matrix and primaries were unspecified in the probe, while output was tagged bt709, so this is not exact color-metadata parity. The source's format identification differs (MXF vs MOV), and preserving tags in MOV does not preserve the MXF package structure. Three corresponding frames of control B were inspected side by side; no obvious framing/color difference, some fine texture is softer.

## Acceptance boundaries

SSIM compares to a bwdif-deinterlaced reference, NOT to original interlaced video or a proof of lossless quality. This is a transform, not native field preservation. The two samples are short; extrapolated savings or runtime are not guaranteed. Before expanding beyond the isolated pilot, verify representative motion, source/output cadence and timestamps, non-zero starting PTS and timecode conventions, native editor playback and timecode/track interpretation, source identity before and after each job, full output decode, XML association and byte identity, and metadata limitations. Any unsupported field order, unusual stream layout, missing timecode, discontinuity, changed source, or incompatible editor behavior must hold rather than silently transcode. Keep original MXF and sidecars; do not relink, replace, delete or reclassify source files on the basis of these two controls.

## Follow-up: inventory preflight and longer cadence control

A sequential metadata-only preflight of all 55 interlaced candidates completed. All had unchanged inventory size/mtime, one 1920 × 1080 MPEG-2 yuv422p top-first 25 fps stream plus eight separate mono 48 kHz 24-bit PCM tracks, source video/audio start at zero and matching stream duration, supported non-drop timecode, expected XML sidecar, and compatible color metadata (matrix/primaries unspecified). This is only header eligibility; no assertion of successful full decode of every input or automatic editor interchange. Total duration 20,387.68 s; original aggregate 153,630,907,108 bytes. No batch encoding was started.

A third copy-only control, 51.68 s, produced 114,735,111 bytes from a 389,986,876-byte input (70.58% smaller), SSIM 0.973159 against the same bwdif reference, 79.20 s including encode, full verification, audio, and SSIM. Source SHA and stat unchanged; all eight decoded audio hashes match, XML copy SHA verified. Decoded source frames exactly 1,292 with PTS i/25, each interlaced/top-first/no repeat; output exactly 2,584 with PTS i/50, all progressive. Output native timecode tag has doubled frame component at 50 fps. Three paired stills inspected: framing and broad colors match, some fine texture softer. No native editor import or relink; the GUI has an existing production project open, which was left alone. All three are derivative controls, not exact MXF replacements. Before bulk handling, decide the explicit derivative-versus-native interchange boundary and verify editor behavior in a disposable project when safe.

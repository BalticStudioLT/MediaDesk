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

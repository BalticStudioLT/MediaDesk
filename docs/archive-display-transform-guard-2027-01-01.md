# Archive display transform guard — 2027-01-01

## Observed

A real archive candidate was intentionally held with `AssertionError('Unsupported display transform')`. A bounded, read-only FFprobe of video stream 0 confirmed H.264, 1920×1080, 10-bit 4:2:2, 50 fps, 8.16 s, and a Display Matrix with rotation -180 degrees (not an unsupported codec). Original file length and mtime were unchanged across the probe. No replacement was published by the archival operation.

The archive worker disables auto-rotation (`-noautorotate`), encodes the stored raster, and remuxes original track metadata. Its current track-header gate requires version-0 92-byte `tkhd` headers and identity display transforms for both original and newly encoded video before replacing the output width/height fields. A nonidentity 180-degree matrix correctly fails the current safety gate. The encode step happens before this track-header check, which can waste encoding time on intentionally unsupported candidates.

## Decision and next qualification

Keep the original and the hold. Do not remove the display matrix, blindly enable autorotation, or publish a rotated derivative that loses original orientation. Consider a separate isolated extension only after a pre-encode metadata guard, using synthetic upright and rotated fixtures with visible asymmetrical markers. The acceptance check should verify stored-raster orientation, displayed orientation in independent playback, exact source matrix or an explicitly qualified physical rotation, dimensions, sample timing, audio and metadata invariants, and complete decode. Verify portrait or mirrored transforms separately; do not generalize this one 180-degree case.

No production code, existing archives or source files were changed. No orientation-preserving replacement has yet been qualified.

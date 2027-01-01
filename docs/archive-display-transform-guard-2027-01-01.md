# Archive display transform guard — 2027-01-01

## Observed

A real archive candidate was intentionally held with `AssertionError('Unsupported display transform')`. A bounded, read-only FFprobe of video stream 0 confirmed H.264, 1920×1080, 10-bit 4:2:2, 50 fps, 8.16 s, and a Display Matrix with rotation -180 degrees (not an unsupported codec). Original file length and mtime were unchanged across the probe. No replacement was published by the archival operation.

The archive worker disables auto-rotation (`-noautorotate`), encodes the stored raster, and remuxes original track metadata. Its current track-header gate requires version-0 92-byte `tkhd` headers and identity display transforms for both original and newly encoded video before replacing the output width/height fields. A nonidentity 180-degree matrix correctly fails the current safety gate. The encode step happens before this track-header check, which can waste encoding time on intentionally unsupported candidates.

## Decision and next qualification

Keep the original and the hold. Do not remove the display matrix, blindly enable autorotation, or publish a rotated derivative that loses original orientation. Consider a separate isolated extension only after a pre-encode metadata guard, using synthetic upright and rotated fixtures with visible asymmetrical markers. The acceptance check should verify stored-raster orientation, displayed orientation in independent playback, exact source matrix or an explicitly qualified physical rotation, dimensions, sample timing, audio and metadata invariants, and complete decode. Verify portrait or mirrored transforms separately; do not generalize this one 180-degree case.

No production code, existing archives or source files were changed. No orientation-preserving replacement has yet been qualified.

## Additional verified transform, later in the same archive run

A second held candidate independently reported H.264, stored 1920×1080, 10-bit 4:2:2, 50 fps, duration 9.12 s and a 90-degree Display Matrix. File length and mtime were unchanged across the read-only probe. This is a separate quarter-turn case: displayed aspect orientation is different from the first 180-degree case even though the stored raster dimensions match. The existing identity-only guard correctly holds both. A future regression should include the 90-degree case and check the displayed dimensions/aspect as well as the actual orientation; passing an upside-down landscape example alone is insufficient. Neither source was replaced.

Two later held paths also show the same +90-degree display matrix, 1920×1080 stored H.264 10-bit 4:2:2 at 50 fps (10.08 s). Both current file stats match their historical inventory and the historical full digest is identical across the two paths. This is evidence of a historical duplicate-path pair, not a new independent transform class or freshly rehashed byte identity. Preserve both; do not make a deletion decision from this observation. Four held paths now cover at least the two observed transform classes.

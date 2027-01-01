# Low-resolution container hold — 2027-01-01

## Verified observation

The archive worker held one candidate with `ValueError('Only nonfragmented MOV or Sony XAVC supported')`. A bounded, read-only FFprobe reports an H.264 720×540 24 fps, full-range 8-bit 4:2:0 video stream, AAC audio and MOV text subtitles, MP4 major brand avc1, duration 145.458333 s. This is a low-resolution derivative candidate, not an ordinary upright 16:9 1080p camera source. It should not be upscaled to 1080p simply to make the archive recipe accept it.

A read-only top-level atom walk found a valid readable ftyp/mdat/moov/free sequence. At offset 83,886,080 the next apparent atom type is not on the preservative parser's allowlist and further apparent length overruns the file. The current parser intentionally rejects unrecognized top-level atom types or impossible bounds. The diagnostic establishes a nonconforming trailing region for this parser, not that the recording is fragmented, corrupt, or missing a codec; vendor-specific trailing metadata is possible. FFprobe reading the header is not a full-decode test. Source file length and mtime were unchanged across both probes.

## Decision

Preserve the original and retain the hold. A low-resolution derivative requires its own separate validation of resolution/aspect, metadata and relationship to a source master before considering any storage change. Do not remove opaque tail bytes or expand the parser allowlist merely to force this candidate through the current camera archive workflow. No production code, existing archives or source files changed.

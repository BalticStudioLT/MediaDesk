# Archive verification and duplicate accounting findings (27 December 2026)

This is an anonymized engineering handoff. No private source names, filenames, account details, paths, recordings, or storage inventory are published. No production code change is included.

## Archive codec choice

Use HEVC Main10 1920 × 1080 4:2:0, NVENC VBR target 8 Mb/s, peak 12 Mb/s, full-resolution multipass, lookahead 32, spatial AQ. Preserve original acquisition metadata and audio; archive copies are lossy viewing derivatives, not a claim of source-format or conform equivalence.

Three actual 12-second clips, 1,500 frames per arm, common lossless 1080p 10-bit 420 reference (one 422 source first subsampled, so this is not a chroma-preservation test):

| Mode | Bytes MB | Actual Mb/s | VMAF |
|---|---:|---:|---:|
| Prior 12M, max 24, fullres/default LA | 58.282 | 12.952 | 96.898 |
| 8M max12 single/default LA | 38.951 | 8.656 | 95.897 |
| 8M fullres/default LA | 38.256 | 8.501 | 95.609 |
| 8M fullres/LA32 | 39.781 | 8.840 | 96.095 |

LA64 request clipped to 55 and yielded identical encoded hashes to LA32 on these three clips; no measurable benefit here. 8–12 LA32 was ~32% smaller than previous 12M with ~0.8 VMAF loss. Multipass in NVENC is an internal per-frame operation, not two whole-file passes; a peak cap is not guaranteed for every arbitrary time interval. Benchmark wall time is not a reliable whole-archive ETA.

Actual native 1080p Sony progressive pilot verified all 552 video frames and full output decode; PCM and RTMD track payload hashes, sample counts, gyro vectors, timecode, and format tags preserved. Actual 4K 422 to 1080p 420 Main10 pilot verified 144 frames, original byte-exact PCM and RTMD (5,760 gyro vectors), camera XML SHA, output frame rate/timing/color tags. Update video track display dimensions as well as encoded sample description; retain acquisition XML unmodified as source metadata. Original files untouched, no silent data-track drop. An initial serial batch confirmed this path on 97 unique clips; do not extrapolate short-clip savings or speeds to all footage.

## Safe conversion and relink gates

- Stage derivatives on a distinct volume. Bind manifest to original size/mtime and exact path; never overwrite. Atomic publication only after full video/audio decode, correct frame count, timing, codec/size, exact copied audio and camera metadata track hashes, timecode, matching XML SHA, and output SHA. Retain original until separate approved replacement and verified editor relink. Receipts make retries resumable. No output counted as disk space reclaimed until original retirement is authorized and physical capacity changes.
- Never assume all media are Sony/Atomos. Hold unsupported containers, HDR, nonstandard aspect ratios, BRAW, damaged files, drone telemetry, proxies and previous HEVC until family-specific tests. Fail closed for unknown track structures and unsupported timing. Preserve relative directories; do not create duplicate paths.
- Interlaced XDCAM pilot is a separate gate: inspect real field dominance and movement to distinguish true 50-field motion from PsF. Compare BWDIF one frame per field (50p) against 25p at the selected bitrate. 50p changes video count by 2×, not duration. Preserve eight independent ordered 48 kHz mono PCM24 tracks exactly. Original 25-count timecode must map to the same physical time under the actual output container/editor convention (copying a nonzero frame count without conversion can shift conform). Verify nonzero start and a late cut/audio sync in duplicate Resolve project; label viewing-only if uncertain.
- Missing MP4 moov plus substantial zero-filled mdat tails cannot be fixed by installing a decoder. Hold, inspect matching verified backups, never overwrite a damaged source with a speculative repair.
- Storage/speed guard: stop at a file boundary when disk headroom falls below reserve or GPU is booked. One encoder per bounded batch, below-normal priority, no concurrent GPU work that would distort timing.

## Duplicate scan verification

- Filename/size equality is only a candidate, not confirmation. Sample first and full SHA-256 on matches, check metadata before and after read. Canonicalize mapped SMB roots without escaping allowed scope. Same physical ID aliases are not duplicate allocations. Disjoint paths across mapped shares can still represent the same underlying physical storage; don't add reported logical surplus to physical free space.
- Existing report stages can overlap; consolidate by hash, exact byte size and normalized path, then physical identity. Keep recycle/versions/backups separately and protect referenced/active media/sidecars. No delete authorization follows from a hash match.
- Resumable scanner should preserve exact candidate ordering, durable group-completed events and manifest version. When a share disconnects, defer groups containing it, finish only disjoint available-root groups, and resume the remaining disjoint subset when restored. Do not start a parallel competing native scanner. An initial UNC guard failure produced no content reads and must not be counted.
- Potential UI bug to test: cached exact-match badge can be stale after same-size replacement. Regression should bind displayed exactness to file version/mtime/physical identity and invalidate stale content cache before action. This is a candidate audit finding, not a live-app patch or proof that all prior reports are wrong.

## Implementation backlog

Add the proven serial archive settings and metadata-preserving 1080p video track rewrite to review branch after full test coverage. Test source-family behavior, actual Resolve conform, interrupted-run recovery, non-overwriting output, and stale identity badges. Keep the existing app and original source files unchanged until a reviewed integration is accepted.

## 14:34 archive window verification

A real progressive 4K 4:2:2 camera family has now produced 178 unique verified 1920×1080 10-bit 4:2:0 HEVC archival derivatives: 27.03 GB source to 3.50 GB output (87.0% smaller), zero holds in this cohort, all 178 output paths present with expected byte sizes. Each receipt records full output decode, exact copied audio and camera-data payload checks, original frame timing, source metadata and copied sidecar hash, and output SHA. Original sources remain untouched, so this is potential 23.53 GB savings, not physical free capacity reclaimed. Editor reconform has not been tested. Subsequent camera families still require independent pilot gates, especially true interlaced material with eight independent mono PCM tracks, source timecode and field cadence. GPU batches are serialized; no interruption mid-file.

### Duplicate/derivative overlap accounting (interim verified report join)

Compression receipts and duplicate reports must not be added as independent savings. A read-only snapshot of current report data joined exact canonical source path, byte size and source version timestamp against the archive receipt/manifest and native full-hash records; no additional media hash scan was run. Of 178 verified progressive derivatives, 169 source versions (22.797 GB source, 2.837 GB staged video) were listed in exact-content duplicate pairs spanning two shares. 63 counterpart full-hash records were also found in the selected native logs (6.259 GB); the remainder have report-level membership only and counterpart version/physical independence remain unresolved from this join. Nine receipt paths had no report match yet; an active scan's absence is not evidence of uniqueness. This is a report-level, non-final accounting result, not a deletion decision. Cross-share physical aliases and backup/retention roles must be confirmed before treating any source as excess.

Use a per-volume object ledger rather than summing “duplicate surplus + compression savings”. A toy example: two byte-identical 100 GB originals and one already-staged 20 GB derivative. Keeping one exact original and the derivative yields 80 GB net reduction versus pre-staging (200→120) or 100 GB incremental reduction versus the staged state (220→120). Removing both originals implies a different lossy retention policy, not an ordinary deduplication. The measured staged footprint for the 178 receipts is 3.500808 GB video plus 0.000383 GB copied XML; no original capacity has been reclaimed. Keep source and destination volume changes separate; no claim about physical free change, snapshots, aliases or Resolve relinking. Final join must be refreshed from stable completed reports. True interlaced-to-50p derivatives must remain viewing-only until intended frame-rate/timecode/late-cut conform is explicitly verified; do not infer native same-frame-rate proxy compatibility from progressive tests.

### Completed archive-cohort scan: final receipt overlap

The archive-cohort duplicate report completed on December 28. A fresh report-only join against the completed cohort report and existing full-hash records now matches **all 178 of 178** receipt source versions, rather than 169 in the interim snapshot. The matched sources total 27.027653 GB, with 3.500808 GB staged video plus 0.000383 GB sidecars; originals remain intact. This is a material accounting correction: none of these staged derivatives is an independent additional duplicate-recovery opportunity. It does not establish that the counterpart is safe to remove or that the lossy derivative can replace an archival master. No media rehash sweep or deletion was executed.

A completed report can separately summarize (a) ordinary exact-content group surplus across all included shares, (b) surplus among paths within the selected archive shares, and (c) same-letter logical surplus. Those are different scopes, not additive. Count canonical content keys and path memberships across completed reports, distinguish file-ID aliases and unresolved cross-share physical identity, and identify the retention role of each copy before proposing a deletion. A report that counts a matching copy outside the archive does not prove that the archive itself contains removable copies. Measure actual volume free-space change only after a separately authorized and verified retention action, never from logical group bytes alone. Other drive reports were still running at this check; no cross-report final total is asserted.


### All three completed reports: consolidated accounting (December 28)

The final report-only reconciliation from three stable completed CSVs used the pair `(byte length, full SHA-256)` as the content key and canonicalized path memberships. It produced 31,386 ordinary content groups and 82,133 distinct paths, totaling 3.582216 TB of logical surplus (0.951161 TB within drive letters, 2.631056 TB across letters). These are decimal figures, not verified physical capacity. The main and additional reports shared 192 group keys and 409 canonical paths; the archive-cohort and additional reports shared 12 keys and 27 paths. The original 178 derivative receipts overlap the completed archive cohort and are not additive. Separate file-ID alias rows and recycle rows were not added.

Anonymized role-screen finding: the largest within-letter subtotal was primarily photographs and older backup-directory path pairs. A report-only screen did not establish independently disposable files, and none of the ten largest groups passed the role gate. The correct result is HOLD rather than moving to another backup volume or treating matching content as permission to delete. Completed reports also included 2,871 error records, predominantly changed/missing paths and access restrictions; completion does not mean every file was readable. No media rehash, move, original replacement or deletion was performed for this reconciliation.

### Indexing failure: unknown secondary audio codec in otherwise usable media

While the existing GPU index continued, a new cluster of 22 M4V assets failed with the same FFmpeg message: `Decoding requested, but no decoder found for: none`. One representative actual input header showed HEVC video, audio ordinal 0 AAC stereo, and audio ordinal 1 with codec tag `apac`, four channels, and no recognized `codec_name`; additional streams were metadata. A controlled one-second CPU decode with the existing audio mapping succeeded for ordinal 0 (32,000 bytes of 16 kHz mono signed PCM) but failed for ordinal 1 with FFmpeg return code -22 and no PCM output. This is evidence of an unsupported second audio decoder, not proof the video or primary audio is corrupt.

The current indexing loop iterates every stream with `codec_type == "audio"`, so one unsupported secondary stream throws before it can commit the otherwise usable chunk. A follow-up isolated regression should preserve original audio ordinals, retain all stream metadata, index decodable audio and video where possible, and explicitly report unsupported audio coverage as partial rather than falsely reporting a fully indexed file. Test interleaved audio/video/data streams, a supported secondary track, unknown first or secondary audio with an otherwise usable stream, and an all-unsupported audio-only input. Do not retry every failure as though transient, silently drop the unsupported track, alter original media, or modify/restart the running production index. The diagnosis and one-second control are verified; the proposed implementation and full indexing regressions are not yet executed.

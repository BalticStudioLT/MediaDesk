# Speech query cue boundaries and thumbnail age

Verified on 2027-01-01 against installed library.py SHA-256 `74cd15657149c6b8f693d15b1eda11cff6f0ba1f924a9d20d08676d0be00a749`. Extracted the actual search function using Python AST and ran it unchanged with an in-memory SQLite FTS5 fixture using the native unicode61 remove_diacritics 2 schema. No real transcript, files, UI or live catalog were accessed by the test.

## Results

Synthetic rows: two adjacent captions containing "Statmena" and "linija" separately, one caption with both in that order, one with both reversed, and two captions containing inflected forms of "žirklės". A quiet example has a frame but no caption.

| Query | Observed |
|---|---|
| statmena or linija separately | Each finds the split row plus the two same-row controls |
| statmena linija | Only same-row controls; adjacent caption pair is missed |
| "statmena linija" | Identical result; quotes are not an ordered phrase switch |
| linija statmena | Identical result; AND prefix order is not positional |
| žirklės / zirkles | Each finds the same exact-form row |
| žirkl | Both inflected rows found |
| quiet | No speech hit, as expected |

The installed search creates ANDed quoted prefixes within a single FTS row. The result uses the cue start and the most recent sampled thumbnail at or before start + one second. A synthetic cue at 30 seconds returned a frame at 0 seconds (30 seconds old); a cue at 40 seconds returned a frame at 40.5 seconds. These are valid under the present lookup, not proof of a matched demonstration frame.

## Acceptance before any search-only change

- Confirm known source is indexed and resolves to its actual available location. A missing source or missing ASR text is not a query bug.
- For an adjacent-cue feature, require a bounded same-source and temporally adjacent window, preserve current same-row positives, and define order/phrase semantics explicitly. Do not silently join distant captions or different audio tracks.
- Treat old/absent preview frames explicitly; keep cue timestamp separate from sampled image time. Do not promise frame-accurate edit points from this result alone.
- Verify with a known spoken cue, a confirmed adjacent-cue phrase, and a quiet visual demonstration in a later editorial review. A quiet visual negative is not a speech regression.

This document verifies search semantics, not overall ASR/ranking quality or any specific edit. No production changes or reindexing.

# Terminal queue / catalog reconciliation and sub-millisecond audio

Verified against the installed worker and catalog on 2027-01-01, using short read-only SQLite transactions after the worker terminated normally. No media or production database modifications were made.

## Completion is not only the queue state

The queue had no Waiting or Running rows. The worker's final status and supervisor log both recorded a normal drain. The supervisor's last JSON heartbeat still contained an earlier Running count and a false completion flag; the terminal log and current database were newer. A monitor must reconcile timestamps and process lifetime rather than restart a drained worker from stale heartbeat data.

Join queue.path to locations.path and locations.fid to files.id, instead of assuming queue.path is always the canonical files.path. Verified online copies and versions can point to an existing completed catalog record. A direct path join would falsely report these aliases as missing. Check catalog state and cursor separately for actual coverage; keep partial and failed records distinct.

## Reproduced state discrepancy in existing test fixtures

Eight dependency-package WAV test fixtures (not programme media) were marked queue Complete but catalog Ready, with done=0 in each. Saved probe metadata reports 8 kHz, three channels and five sample frames (0.000625 seconds). File sizes are 90–164 bytes. The installed library.index registers the file, then enters its indexing loop only if `start < end - .001`. For start=0 and end=0.000625, the condition is false, so it returns without updating the cursor or catalog state. The outer worker unconditionally marks the queue Complete when index() returns without raising. This is a terminal-state inconsistency, not evidence that useful recorded speech is missing.

## Regression acceptance

- Synthetic 0.000625-second WAV, a duration exactly at the tolerance boundary, and an ordinary longer audio file: distinguish intentionally skipped/no-indexable-content from genuinely indexed Complete. Do not mark a catalog Ready record as queue Complete without explicit policy.
- Confirm actual cursor plus terminal file and queue state; aliases must resolve through locations.
- Simulate the last supervisor heartbeat being stale despite normal exit; current terminal state should not trigger a restart.
- Do not broadly exclude real media based solely on a path or extension. Consider a separate explicit dependency-test-fixture exclusion when enumerating developer workspaces.
- Preserve source media, partial index and source-exception evidence. No blanket retries and no changes deployed.

No raw filenames, customer content, storage paths, transcripts, or private catalog records are included.

# Archive source-version guard: changed size with matching timestamp

Verified on 2027-01-01 in the existing archive exception review. Frozen manifest entries were retained rather than automatically refreshed. The source-version guard rejected 101 current paths whose byte lengths had all decreased while the modification timestamps remained equal to the frozen manifest. All had historical full-digest matches to an alternate copy, whose current reported byte length still matched the old inventory.

Two representative alternate copies were independently rehashed and matched their historical full SHA-256 exactly, with source stat unchanged. Bounded header checks on the two current changed paths identified 1080p 4:2:0 10-bit HEVC and AAC instead of the original alternate's 1080p 4:2:2 10-bit H.264, PCM audio and data stream. Video duration and frame count matched for these samples. This is evidence of a changed representation for those two paths, not a missing codec or proof of a particular writer. The remaining alternate copies were length-checked but not freshly hashed, so they are recovery candidates, not newly certified identical originals.

## Guard and receipt policy

- Keep the original manifest and source-version evidence. Equal modification times do not establish equal bytes; a changed-size source is a hold, not an encode failure.
- Preserve the exact historical digest and match against independent copies rather than blindly refreshing the manifest or treating a same-name or playable file as the original.
- A viewing derivative which already exists is not evidence that the source's audio, auxiliary data or other metadata survived. Decode/stream validation cannot establish byte identity.
- If a new source version is intentionally admitted later, bind its own receipt to that version and distinct output; never overwrite or relabel an earlier receipt.
- No source replacement, deletion, bulk retry or production policy change was performed. No user filenames, paths or media are published here.

## Expanded reconciliation, 20:45 local check

All 354 changed-source holds at this check had a historical full-digest match to a distinct alternate copy on an independent drive. All 354 current alternate lengths AND modification times matched their historical recorded stat; all 354 changed-source paths were smaller with the original inventory modification timestamp unchanged. Aggregate original inventory length 25,352,100,093 bytes, current changed-source lengths 3,945,531,215 bytes (the alternates retain the complete original byte lengths). Two additional representative alternate files, selected from the newly held population, were freshly SHA-256 rehashed and matched their historical full hashes with stat unchanged, bringing freshly verified examples to four. Their 6.72 s/336-frame and 9.60 s/480-frame video headers again show original H.264 1080p 10-bit 4:2:2 with PCM and auxiliary data versus smaller HEVC 10-bit 4:2:0 and AAC without the data stream. No implication about who changed these files. The other 350 are historical hash + fresh stat matches, not freshly full-hashed certifications. No destructive operation or replacement; exact full-digest verification of any selected alternate remains necessary before a decision affecting that version.

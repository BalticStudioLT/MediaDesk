# Larger progressive source boundary pilots — 2027-01-02

The first automated progressive cohort deliberately excluded sources of 3,000,000,000 bytes or more. At that frozen boundary, every eligible source had a unique terminal receipt. Two separately selected, current-stat-matched progressive sources were tested with the existing worker's explicit manual-path mode, without changing its automatic filter or any source file.

Both were H.264 1920 × 1080 50 fps progressive 4:2:2 10-bit bt709, with PCM twos and Sony rtmd. The larger source exceeded 4 GiB; its top-level atom walk reached EOF and included a 4,429,185,040-byte mdat with a 16-byte extended header. The existing parser accepts extended-size mdat and uses 64-bit chunk offsets in its rewrite. No change was required for these two samples.

| Input bytes | Output bytes | Source duration | Wall time | Video / rtmd samples | Gyro vectors |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 3,087,364,901 | 943,473,829 | 431.04 s | 248.40 s | 21,552 | 862,079 |
| 4,429,651,457 | 1,352,906,866 | 620.16 s | 344.64 s | 31,008 | 1,240,320 |

Both produced 1080p 4:2:0 Main10 HEVC, with copied original PCM and rtmd track sample hashes/tables, matching stream timing, original XML sidecar hash, full output decode and source stat checks. The output sizes are below 4 GiB: these tests exercise a >4 GiB *source*, not a >4 GiB output. The original source full-file hash was not freshly computed for these two runs. No native editor relink test and no source replacement.

A read-only preflight of the 195 remaining large non-drone candidates classified 104 as matching this narrow header family, 20 as changed since inventory, 66 as another video/audio/data format, and 5 as another stream layout. Header eligibility is not full verification. Only explicitly selected current-stat-matched candidates within the validated family can enter bounded manual batches; the actual worker still repeats its original stat, container, display transform, metadata, disk, sample parity, and full decode gates. A hold must stop the current manual batch, not be retried automatically. Do not silently include changed sources, drone/action metadata, protected RAW, HDR, interlaced, nonstandard dimensions, or unvalidated stream layouts. Originals and sidecars remain retained; potential space savings are not reclaimed space.

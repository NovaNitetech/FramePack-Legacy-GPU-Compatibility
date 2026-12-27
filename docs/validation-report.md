# Initial implementation and validation report

Date: 2026-12-27. Status: experimental; implementation prepared for review.

## Reference environment (operator-reported)

| Component | Observed |
| --- | --- |
| Host | Windows with Stability Matrix |
| GPU | NVIDIA GeForce GTX 1660 SUPER, 6 GB VRAM |
| RAM | 32 GB DDR4 |
| PyTorch | 2.11.0+cu128 |
| CUDA build | 12.8 |
| Native BF16 | False |
| xformers metadata | 0.0.36 (attention import failed) |
| mslk metadata | 0.0.0 (import reported unavailable) |
| PyAV | 12.1.0; libx264 codec instantiated |
| FramePack source revision | Not recorded |

## Evidence from the reference machine

| Validation | Result |
| --- | --- |
| Load original checkpoint after pagefile change | 4/4 shards loaded |
| Original native SDPA fallback | Failed: CUDA OOM, allocation request 31.56 GiB |
| Chunked attention fallback | Log confirmed 64-token chunks; 25/25 sampling steps completed in 1:35:15 |
| Original export after sampling | Failed: torchvision.io.write_video missing |
| Manual PyAV replacement | Syntax validation passed |
| Synthetic export, 1×3×30×64×64 zero tensor | Export function returned successfully |
| Decode/playback of synthetic output | Not yet reported |
| Full generated video with both patches | Pending |

The reported 25-step sampling run was one generation section, not proof of a
complete requested five-second clip. The manual fixes preceded this repository;
the operator has not yet validated the packaged manager against their live installation.

## Repository verification

Standard-library tests run with Python 3.12.16 on Linux: 12 passed.
Python compileall for scripts and tests: passed.

Coverage: exact matching, read-only status, independent patch selection,
apply/restore round-trip, idempotency, CRLF preservation, manual patch detection,
preflight before mutation, ambiguous source rejection, backup collisions, refusal
to restore modified files, syntax rejection and missing targets.

These are fixture-based software tests, not Windows integration, CUDA numerical
validation, or actual video encoding tests. The development environment did not
have PyTorch, PyAV, an NVIDIA GPU or PowerShell available. The included
`verify_export.py` is intended to validate the real export/decode path on the
target machine and was not executed in this environment.

## Remaining acceptance checks

- [ ] Run diagnostics and patch-manager status on the reference installation.
- [ ] Run the synthetic export/decode check through the packaged script.
- [ ] Complete a short image-to-video diagnostic with both patches.
- [ ] Open the resulting MP4 and inspect duration, motion, and visual fidelity.
- [ ] Document exact installed FramePack commit/version and generation settings.
- [ ] Validate an untouched installation and manager rollback on Windows before
      recommending the procedure beyond experimental use.

No universal compatibility, performance gain, visual quality, or end-to-end
generation claim is made. The repository can be reviewed as an experimental
initial version independently of these pending device checks.

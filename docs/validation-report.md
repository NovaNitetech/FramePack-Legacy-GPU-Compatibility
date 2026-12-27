# Initial implementation and validation report

Date: 2026-12-27. Status: experimental; successful reference-device video generation reported.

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
| Synthetic MP4 decode (30 frames, 64 x 64 input) | Passed: operator reported `PASS: 30 decoded frames` |
| Short image-to-video diagnostic with both manual fixes | Operator reported successful MP4 export and playback with visible flame movement |

The reported 25-step sampling run was one generation section, not proof of a
complete requested five-second clip. The manual fixes preceded this repository;
the operator has not yet validated the packaged manager against their live installation.

## Follow-up reference test (2026-12-27)

A later diagnostic run requested a five-second video. The first generation
section completed 5/5 sampling steps in 34:42; the log showed
`is_last_section = False`. VAE processing completed without a reported error,
but export still raised `AttributeError: module 'torchvision.io' has no attribute 'write_video'`.
The traceback displayed `import av` at the failing source line, suggesting
that the already-running Python process may have retained the old function.

A fresh interpreter inspection showed the PyAV/libx264 implementation in
`save_bcthw_as_mp4`, with no old `write_video` call. The operator then ran
an inline synthetic check using a zero tensor of shape 1 x 3 x 30 x 64 x 64,
30 FPS and CRF 16. The reported result was `PASS: 30 decoded frames`.
The packaged `verify_export.py` was not itself run in this check.

After being instructed to restart FramePack and use a one-second diagnostic
(5 sampling steps, TeaCache enabled, both manual fixes unchanged), the
operator reported that one second was configured and that export completed
successfully with visible flame movement in the resulting video. This is
operator-reported end-to-end evidence of a playable generated MP4 on the
reference device. The final complete terminal log, actual clip duration,
resolution, exact generation settings, total runtime and output file were not
provided for independent verification. The 34:42 time above refers to the
earlier failed-export section, not this successful run.

The two manual fixes have therefore demonstrated practical functionality
on the reference device, but this does not validate installation or rollback
using the packaged Windows patch manager, numerical equivalence, or broader
hardware compatibility.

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
- [x] Run a synthetic export/decode check on the reference installation (inline command, 30/30 frames; operator-reported).
- [x] Produce and play a short image-to-video diagnostic with both manual fixes (operator-reported visible flame movement).
- [ ] Run the equivalent check through the packaged `verify_export.py` script.
- [ ] Retain the final run log and inspect the actual MP4 duration, resolution and visual fidelity.
- [ ] Document exact installed FramePack commit/version and generation settings.
- [ ] Validate an untouched installation and manager rollback on Windows before
      recommending the procedure beyond experimental use.

The operator-reported end-to-end result is limited to this reference device
and its manually patched installation. No universal compatibility, performance
gain, visual quality, or automated installation claim is made. The repository
remains experimental pending the remaining checks.

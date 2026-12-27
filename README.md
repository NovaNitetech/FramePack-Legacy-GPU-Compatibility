# FramePack Legacy GPU Compatibility

Experimental, community-maintained compatibility patches for running an existing
FramePack installation on older NVIDIA GPUs, especially the GTX 1660 SUPER (6 GB).
Started by NovaNite technologies after diagnosing a real Windows / Stability Matrix setup.

**Status: experimental — successful reference-device video generation reported.**
On 2026-12-27, the operator reported a playable MP4 with visible motion on the
GTX 1660 SUPER (6 GB) after both manual fixes were installed. A separate synthetic
export/decode check recovered all 30 frames. See the [validation report](docs/validation-report.md)
for the evidence and its limits. The packaged patch manager has not yet been
validated on Windows. This is not official FramePack support, a performance
optimization guarantee, or a claim that all 6 GB GPUs work.

## What this fixes

| Symptom | Workaround |
| --- | --- |
| CUDA OOM during fallback scaled dot-product attention | Process 64 query tokens at a time, keeping all keys and values. Only applies to the unmasked, non-variable-length fallback on CUDA devices with compute capability major below 8. |
| Removed torchvision.io.write_video API | Encode RGB frames with PyAV and libx264 instead. |
| Checkpoint loading stalls | See the troubleshooting guide for system commit memory observations; not a source patch. |

The two source patches are independent. There is no model download, dependency
installation, driver modification, or automatic Windows configuration.

## Quick start (Windows / Stability Matrix)

Prerequisites: an existing FramePack installation with a working Python virtual
environment (Python 3.9+ for the patch manager), model files, and CUDA-capable
PyTorch. For the export patch, PyAV with libx264 must be available in that same
environment. The tested PyAV version was 12.1.0; this is not a universal version pin.

1. Stop FramePack completely in Stability Matrix. Back up your installation or
   ensure that you can restore its original files.
2. Clone/download this repository **outside** the FramePack package directory.
3. In PowerShell, from this repository's directory, set the correct package path
   (replace the example with your actual path):

    ```powershell
    $fp = "D:\StabilityMatrix\Data\Packages\FramePack"
    $py = Join-Path $fp "venv\Scripts\python.exe"
    & $py .\scripts\diagnose.py
    & $py .\scripts\manage_patches.py status --framepack-root $fp
    ```

4. Review the status. Apply only the patch(es) you need:

    ```powershell
    & $py .\scripts\manage_patches.py apply --framepack-root $fp --patch all
    & $py .\scripts\manage_patches.py status --framepack-root $fp
    ```

    Replace `all` with `attention` or `export` to select one fix. Already
    manually patched files matching the exact supplied change are skipped and
    never adopted or overwritten.

5. Before starting a long GPU run, test the actual export function:

    ```powershell
    & $py .\scripts\verify_export.py --framepack-root $fp
    ```

    The test uses a temporary 64 x 64, 30-frame video, verifies that PyAV can
    decode all frames, and cleans up the file. It does not test GPU sampling
    or generation quality.

6. Restart FramePack. Use a short diagnostic run (e.g. 1 second, 5 steps with
   TeaCache enabled, if available) and confirm that the resulting MP4 opens.
   These settings are a diagnostic only, not a recommended quality preset.

The equivalent PowerShell wrapper is:
```powershell
.\scripts\Manage-FramePackPatches.ps1 -FramePackRoot $fp -Action status
```
Use the direct Python commands above if local PowerShell script policy prevents
running the wrapper. No execution-policy change is required.

## Safety and rollback

The manager checks exact source blocks and validates Python syntax before
writing. It preserves LF/CRLF, creates separate `.py.novanite.bak` backups,
and replaces files individually using temporary files. It does not touch
existing manual `.py.bak` files.

```powershell
& $py .\scripts\manage_patches.py restore --framepack-root $fp --patch all
```

Restore works only for backups created by this manager and only if the current
file exactly matches the expected patched backup. For manually patched files,
restore your own known-good original backup instead. A conflicting or unknown
file is rejected; do not delete backups blindly. All requested patches are
preflighted, but the operation is not a multi-file transaction: if disk or
permission errors interrupt writing, inspect status and retain the backups.
Do not run the manager concurrently with FramePack or another patch operation.

| Status | Meaning |
| --- | --- |
| original | Exact original block found |
| managed | Patched file matches manager backup |
| already-patched-unmanaged | Exact patch detected without manager backup |
| conflicting-backup | Existing backup and current file do not match expected state |
| unsupported | Exact source pattern missing or ambiguous |

FramePack updates may replace patched files. Recheck status after every update;
do not force patches against unknown versions. The exact upstream commit of the
reference installation was not captured.

## Documentation and tests

- [Troubleshooting](docs/troubleshooting.md)
- [Validation report](docs/validation-report.md)
- [Attention patch](patches/attention.patch)
- [Export patch](patches/export.patch)

Run the standard-library tests from the repository root:

```text
python -m unittest discover -s tests -v
```

These tests do not require FramePack, CUDA, or PyAV and exercise the patch manager
using source fixtures. The real runtime export check is separate.

## Upstream and licensing

This repository is an independent compatibility project, not a fork or a
distribution of FramePack or its models. The source fragments modified by the
patches originate from [FramePack by lllyasviel](https://github.com/lllyasviel/FramePack)
(Apache-2.0). See [LICENSE](LICENSE). Upstream model and dependency licenses
remain separate. No endorsement or official support is implied.

Please include anonymized diagnostics, GPU model, software versions, source
revision and exact error messages when reporting compatibility results. Do not
include local usernames, personal paths, credentials, or private images.

# Troubleshooting the reference setup

## 1. Checkpoint loading stalls

On the reference machine, Windows reported 32 GB RAM and an initially small
2 GB pagefile. Loading stopped at 2/4 checkpoint shards for an extended time.
A system-managed pagefile on C: was retained and a fixed 51,200 MB pagefile
was added on a secondary SSD with sufficient free space. On the next attempt,
all four shards loaded. This is an observed correlation, not proof of the sole
cause or a universal pagefile recommendation.

Use Task Manager to inspect RAM, committed memory, and disk activity. A pagefile
can increase the commit limit; it does not add GPU VRAM or provide RAM-equivalent
performance. Check available disk space and follow Windows instructions for
virtual memory configuration; restart when prompted. Avoid disabling the
system-managed pagefile without understanding the implications.

## 2. Download timeouts or DNS failures

A read timeout and a temporary DNS resolution failure occurred on model downloads.
The process retried/resumed and later progressed. These issues are independent of
model inference. Check connection stability and available disk space; do not
delete completed cached downloads merely because a retry is displayed.

The Xet and Windows symlink messages in the reference log were warnings:
the downloader fell back to HTTP, and caching could use additional disk space.
No network or cache change is performed by this project.

## 3. CUDA OOM at the first sampling step

Reference error: PyTorch attempted to allocate 31.56 GiB on a 6 GB GPU.
Only 1.70 GiB was free at the time. This was in the fallback
`torch.nn.functional.scaled_dot_product_attention` call.

The GTX 1660 SUPER does not support native BF16. The reference environment
reported xformers installed but its memory-efficient attention import failed
after an mslk import error; Flash Attention and Sage Attention were also
unavailable. The appearance of native SDP backend names in a log does not
prove that an efficient kernel is usable for the actual tensors/device.
Use the diagnostic script rather than assuming a package listed by pip works.

The attention patch keeps all K/V tokens and splits only Q into 64-token chunks.
For this unmasked, noncausal, zero-dropout attention path, the computation is
mathematically equivalent to full attention (floating-point rounding may differ).
It reduces the largest intermediate attention allocation at the cost of more
kernel calls. It does not change model weights, solve all OOM conditions, or
implement the variable-length attention path. If an earlier Sage, Flash or
xformers branch is selected, this fallback is not used.

The reference run was very slow: 25 sampling steps took 95 minutes and 15 seconds,
not a complete five-second video. Do not interpret that duration as a benchmark
for other GPUs or full clips.

## 4. Sampling completes but no MP4 appears

Reference error:
```text
AttributeError: module 'torchvision.io' has no attribute 'write_video'
```
The export patch uses PyAV directly, with libx264, yuv420p, the supplied integer
FPS and CRF, and flushes the encoder at the end. It assumes FramePack's existing
conversion has produced RGB uint8 THWC frames with encoder-compatible dimensions.
It produces silent video; no audio is added. Only the original export call is
replaced.

Check PyAV and the encoder in the FramePack environment:
```powershell
& $py -c "import av; print(av.__version__); print(av.Codec('libx264', 'w'))"
```
If this fails, resolve the dependency separately for your installed environment
before applying the export patch. Do not blindly upgrade Torch or torchvision
to address a removed API.

## References

- [Upstream FramePack](https://github.com/lllyasviel/FramePack)
- [PyTorch SDPA documentation](https://docs.pytorch.org/docs/stable/generated/torch.nn.functional.scaled_dot_product_attention.html)
- [Torchvision video API deprecation](https://docs.pytorch.org/vision/0.22/generated/torchvision.io.write_video.html)
- [PyAV documentation](https://pyav.org/docs/stable/)
- [MSLK compatibility information](https://github.com/meta-pytorch/MSLK)

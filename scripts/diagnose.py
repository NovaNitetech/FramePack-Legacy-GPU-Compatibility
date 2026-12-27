"""Read-only dependency/GPU diagnostics; no package installation."""
import importlib.metadata
import importlib.util
import platform

print("Python:", platform.python_version())
for name in ("torch", "torchvision", "xformers", "mslk", "av"):
    try:
        print(name, importlib.metadata.version(name))
    except importlib.metadata.PackageNotFoundError:
        print(name, "not installed")
import torch
print("CUDA build:", torch.version.cuda)
print("CUDA available:", torch.cuda.is_available())
if torch.cuda.is_available():
    print("GPU:", torch.cuda.get_device_name(0))
    print("Compute capability:", torch.cuda.get_device_capability(0))
    print("Free/total bytes:", torch.cuda.mem_get_info(0))
    try:
        print("Native BF16:", torch.cuda.is_bf16_supported(including_emulation=False))
    except TypeError:
        print("Native BF16: unknown (older torch API)")
try:
    from xformers.ops import memory_efficient_attention
    print("xformers attention import:", memory_efficient_attention is not None)
except Exception as error:
    print("xformers attention unavailable:", type(error).__name__, str(error))
try:
    import av
    print("PyAV libx264:", av.Codec("libx264", "w").name)
except Exception as error:
    print("PyAV encoder unavailable:", type(error).__name__, str(error))

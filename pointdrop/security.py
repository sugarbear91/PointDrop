"""Disable unused, vulnerable Pillow integer arithmetic inside this process."""
# GHSA-rr9w-vmjp-9cg9 concerns these native integer operations.
# Older distro Pillow loads ImageMath when registering its GIF plugin, so
# excluding the entire module would break GIF imports. Remove only the two
# operator capsules. No distro-managed file or other process is modified.
BLOCKED = ("div_I", "mod_I")


def protect_runtime():
    from PIL import _imagingmath
    for name in BLOCKED:
        if hasattr(_imagingmath,name):
            delattr(_imagingmath,name)
    return verify_runtime()


def verify_runtime():
    from PIL import _imagingmath
    if any(hasattr(_imagingmath,name) for name in BLOCKED):
        raise RuntimeError("Unused Pillow integer arithmetic is still accessible.")
    return True

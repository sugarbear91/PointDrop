"""Record direct dependency versions and the scoped process-level mitigation."""
import json
import platform
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from PIL import __version__ as pillow_version
from pointdrop.security import protect_runtime, verify_runtime

packages = ("python3", "python3-gi", "python3-gi-cairo", "gir1.2-gtk-3.0",
            "python3-pil", "xfconf", "libc6", "libx11-6", "libxfixes3",
            "libxcursor1", "shared-mime-info", "hicolor-icon-theme")
inventory = {}
for name in packages:
    result = subprocess.run(["dpkg-query", "-W", "-f=${Version}\t${Architecture}\t${db:Status-Abbrev}", name],
                            capture_output=True, text=True, check=False)
    fields = result.stdout.split("\t")
    inventory[name] = {"version": fields[0], "architecture": fields[1]} if (
        result.returncode == 0 and len(fields) == 3 and fields[2].startswith("ii")) else "not recorded in build package database"
protect_runtime()
print(json.dumps({
    "source_commit": sys.argv[1],
    "architecture": platform.machine(),
    "python_version": platform.python_version(),
    "pillow_version": pillow_version,
    "direct_os_dependencies": inventory,
    "pillow_advisory": "GHSA-rr9w-vmjp-9cg9",
    "unused_integer_arithmetic_capsules_disabled": verify_runtime(),
    "scope": "Build-host direct dependency inventory and scoped mitigation check; not a full CVE scan. Runtime libraries are distribution-managed; keep them patched.",
}, indent=2, sort_keys=True))

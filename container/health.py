"""Check the browser endpoint, VNC socket and actual editor window."""
import socket
import subprocess
import urllib.request

with urllib.request.urlopen("http://127.0.0.1:6080/vnc.html", timeout=2) as response:
    if response.status != 200:
        raise RuntimeError("noVNC unavailable")
with socket.create_connection(("127.0.0.1", 5900), timeout=2) as conn:
    if not conn.recv(12).startswith(b"RFB "):
        raise RuntimeError("VNC unavailable")
subprocess.run(["xdotool", "search", "--onlyvisible", "--name", "^Point Drop$"],
               check=True, stdout=subprocess.DEVNULL, timeout=2)

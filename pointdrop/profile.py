"""Private per-user storage and a kernel-managed single-writer lock."""
import errno
import fcntl
import os
import stat
from pathlib import Path

DATA=Path(os.environ.get("XDG_DATA_HOME",Path.home()/".local/share"))/"pointdrop"

def ensure_private_profile(path):
    path=Path(path);path.mkdir(parents=True,exist_ok=True,mode=0o700)
    if path.is_symlink() or path.stat().st_uid!=os.getuid() or not path.is_dir():
        raise ValueError("Point Drop data folder must be a local directory owned by you.")
    path.chmod(0o700)
    return path

class ProfileBusyError(RuntimeError):
    pass

class ProfileLock:
    """Hold a lock while editing or performing maintenance. Never unlink it.

    The kernel releases this lock when the process exits, including crashes.
    The background native helper does not inherit the file descriptor.
    """
    def __init__(self,path=DATA):
        self.path=Path(path);self.fd=None
    def __enter__(self):
        if self.fd is not None:raise RuntimeError("Profile lock already held.")
        root=ensure_private_profile(self.path)
        fd=os.open(root/"editor.lock",os.O_RDWR|os.O_CREAT|os.O_CLOEXEC|os.O_NOFOLLOW|os.O_NONBLOCK,0o600)
        try:
            info=os.fstat(fd)
            if not stat.S_ISREG(info.st_mode) or info.st_uid!=os.getuid() or info.st_nlink!=1:
                raise ValueError("Invalid Point Drop lock file; no data was changed.")
            try:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
            except OSError as exc:
                if exc.errno in (errno.EACCES,errno.EAGAIN):
                    raise ProfileBusyError("Point Drop is already open for this collection. Use the existing window, or close it before running maintenance.") from exc
                raise
            os.fchmod(fd,0o600)
        except BaseException:
            os.close(fd);raise
        self.fd=fd
        return self
    def __exit__(self,*_):
        if self.fd is not None:
            fd=self.fd;self.fd=None;os.close(fd)

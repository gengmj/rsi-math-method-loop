"""Advisory file lock; closing the handle releases ownership, including on exit."""
import errno
import os


def acquire(path, blocking=False):
    handle = path.open("a+b")
    handle.seek(0)
    try:
        if os.name == "nt":
            import msvcrt
            msvcrt.locking(handle.fileno(), msvcrt.LK_LOCK if blocking else msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(handle, fcntl.LOCK_EX | (0 if blocking else fcntl.LOCK_NB))
    except OSError as exc:
        handle.close()
        if not blocking and exc.errno in (errno.EAGAIN, errno.EACCES):
            return None
        raise
    return handle

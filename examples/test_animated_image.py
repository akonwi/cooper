#!/usr/bin/env python3
"""Play an animated image against a Kitty-capable PTY protocol peer.

Each frame uploads once; later loops send only placements, and replacing the
animation with a still image deletes every frame's terminal data.
"""

import os
import pty
import signal

from test_harness import binary_path, build, drain, send, wait_exit, wait_for
from test_native_image import KittyScreen, commands, placements, size, uploads


def run(loops):
    ready_read, ready_write = os.pipe()
    pid, fd = pty.fork()
    if pid == 0:
        os.close(ready_write)
        os.read(ready_read, 1)
        os.close(ready_read)
        os.environ.update(TERM="xterm-256color", COLORTERM="truecolor", VAXIS_LOG_LEVEL="error")
        os.environ.pop("VAXIS_GRAPHICS", None)
        binary = binary_path("animated_image")
        os.execv(binary, [binary, str(loops)])
    os.close(ready_read)
    size(fd, 12, 40)
    os.write(ready_write, b"1")
    os.close(ready_write)
    return pid, fd, KittyScreen(fd, 12, 40)


def deleted_images(data):
    return {fields[b"i"] for fields, _ in commands(data)
            if fields.get(b"a") == b"d" and fields.get(b"d") == b"I"}


def endless():
    pid, fd, screen = run(0)
    try:
        wait_for(fd, screen, "ANIMATED READY")
        # Four 80ms frames make a 320ms loop. Startup may refresh and upload the
        # first frame again, so count steady loops after the first.
        drain(fd, screen, 0.5)
        uploaded = {u[b"i"] for u in uploads(screen.output)}
        assert len(uploaded) == 4, f"expected four frame uploads, got {uploaded}"
        steady = len(screen.output)
        drain(fd, screen, 1.0)
        looped = screen.output[steady:]
        assert not uploads(looped), "a retained frame was uploaded again"
        shown = [p["i"] for p in placements(looped)]
        assert len(set(shown)) == 4 and len(shown) >= 9, f"expected placement-only loops, got {shown}"
        assert not deleted_images(screen.output), "playback deleted retained frame data"
        assert "▀" not in screen.text(), "native path also painted cell fallback"

        start = len(screen.output)
        send(fd, "s")
        drain(fd, screen, 0.4)
        still = screen.output[start:]
        assert deleted_images(still) == uploaded, f"still image left frames uploaded: {deleted_images(still)} vs {uploaded}"
        assert len(uploads(still)) == 1, "expected one still upload"
        settled = len(screen.output)
        drain(fd, screen, 0.3)
        assert not placements(screen.output[settled:]), "a still image kept redrawing"

        send(fd, "q")
        assert wait_exit(pid, fd, screen) == 0
    finally:
        os.close(fd)
        try:
            os.kill(pid, signal.SIGTERM)
        except ProcessLookupError:
            pass


def finite():
    pid, fd, screen = run(1)
    try:
        wait_for(fd, screen, "ANIMATED READY")
        drain(fd, screen, 0.8)
        settled = len(screen.output)
        drain(fd, screen, 0.4)
        assert not placements(screen.output[settled:]), "a finished animation kept redrawing"
        last = placements(screen.output)[-1]["i"]
        frames = {u[b"i"] for u in uploads(screen.output)}
        assert last == max(int(i) for i in frames), "expected the last frame to hold"
        assert deleted_images(screen.output) == frames - {str(last).encode()}, "finished animation kept other frames uploaded"
        send(fd, "q")
        assert wait_exit(pid, fd, screen) == 0
    finally:
        os.close(fd)
        try:
            os.kill(pid, signal.SIGTERM)
        except ProcessLookupError:
            pass


def main():
    build("animated_image", "fixtures/animated_image.ard")
    endless()
    finite()
    print("✓ Animated image PTY test passed (one upload per frame, placement-only loops, finite hold releasing other frames, still replacement)")


if __name__ == "__main__":
    main()

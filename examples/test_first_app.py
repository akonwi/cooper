#!/usr/bin/env python3
"""Exercise the docs’ copyable programs in a terminal."""
import os
import signal

from test_harness import Screen, build, send, spawn, wait_exit, wait_for


def run(binary, prompt, text, submit, expected):
    pid, fd = spawn(binary)
    screen = Screen()
    try:
        wait_for(fd, screen, prompt)
        send(fd, text)
        wait_for(fd, screen, text)
        send(fd, submit)
        wait_for(fd, screen, expected)
        send(fd, "\x03")
        status = wait_exit(pid, fd, screen)
        if status is not None:
            pid = 0
        assert status is not None and os.waitstatus_to_exitcode(status) == 0
    finally:
        os.close(fd)
        if pid:
            try:
                os.kill(pid, signal.SIGKILL)
                os.waitpid(pid, 0)
            except ProcessLookupError:
                pass


def main():
    run(build("first_app"), "Type your name", "Ada", "\r", "Hello, Ada!")
    run(build("docs_cui", "fixtures/docs_cui.ard"), "Type your name", "Ada", "\r", "Hello, Ada!")
    run(build("docs_keymap", "fixtures/docs_keymap.ard"), "Type a note", "draft", "\x13", "Saved: draft")
    print("docs programs PTY tests passed")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Exercise the docs’ copyable programs in a terminal."""
import os
import signal

from test_harness import Screen, build, send, spawn, wait_exit, wait_for


def run(binary, prompt, text, submit, expected, before_submit=None):
    def interact(fd, screen):
        wait_for(fd, screen, prompt)
        send(fd, text)
        wait_for(fd, screen, before_submit or text)
        if before_submit:
            assert expected not in screen.text()
        send(fd, submit)
        wait_for(fd, screen, expected)

    run_in_terminal(binary, interact)


def run_in_terminal(binary, interact):
    pid, fd = spawn(binary)
    screen = Screen()
    try:
        interact(fd, screen)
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


def exercise_lifecycle(fd, screen):
    wait_for(fd, screen, "Panel open.")
    send(fd, "\x07")  # Ctrl+G
    wait_for(fd, screen, "Count: 1")
    send(fd, "\r")
    wait_for(fd, screen, "Panel closed.")
    send(fd, "\x07\r")
    wait_for(fd, screen, "Panel open.")
    assert "Count: 1" in screen.text()
    send(fd, "\x07")
    wait_for(fd, screen, "Count: 2")


def main():
    run(build("first_app"), "Type your name", "Ada", "\r", "Hello, Ada!")
    run(build("docs_layout", "fixtures/docs_layout.ard"), "Type your name", "Ada", "\r", "Confirmed: Ada",
        before_submit="Preview: Ada")
    run(build("docs_cui", "fixtures/docs_cui.ard"), "Type your name", "Ada", "\r", "Hello, Ada!")
    run_in_terminal(build("docs_cui_lifecycle", "fixtures/docs_cui_lifecycle.ard"), exercise_lifecycle)
    run(build("docs_keymap", "fixtures/docs_keymap.ard"), "Type a note", "draft", "\x13", "Saved: draft")
    print("docs programs PTY tests passed")


if __name__ == "__main__":
    main()

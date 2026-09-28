import time
import subprocess
import yuio.app
import yuio.io

@yuio.app.app
def main():
    with yuio.io.Task("Performing some task"):
        time.sleep(1)

        # Progress bars, prints, and so on are paused
        # inside of this context manager.
        with yuio.io.SuspendOutput() as o:
            # But you can manually bypass output suspension.
            o.stderr.info("Running `git status`:")

            subprocess.check_call(["git", "status"])

        time.sleep(1)

if __name__ == "__main__":
    main.run()

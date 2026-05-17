import time

import yuio.io


def download(task: yuio.io.LogTask, package: str):
    task.channel.info("%s: fetching versions", package)
    time.sleep(0.7)
    task.channel.info("%s: will use latest version", package)
    time.sleep(0.4)
    task.channel.info("%s: downloading package...", package)
    time.sleep(0.9)
    task.channel.success("%s: download successful", package)
    time.sleep(0.1)


def install(task: yuio.io.LogTask, package: str):
    task.channel.info("%s: unpacking %s.tar.gz into %s", package, package, package)
    time.sleep(0.4)
    task.channel.info("%s: running `configure`", package)
    time.sleep(0.4)
    task.channel.info("%s: `configure` successful", package)
    time.sleep(0.2)
    task.channel.info("%s: building a package", package)
    time.sleep(1.2)
    task.channel.info("%s: build successful", package)
    time.sleep(0.2)
    task.channel.info("%s: installing a package to `/usr/local`", package)
    time.sleep(0.3)
    task.channel.success("%s: install successful", package)
    time.sleep(0.1)


if __name__ == "__main__":
    packages = [
        "pyenv",
        "virtualenv",
        "yuio",
    ]

    yuio.io.heading("Yuio's LogTask showcase")
    yuio.io.info("Going to install some packages to demonstrate the LogTask widget!")

    # LogTask exposes a rolling pane of the last few log lines beneath the
    # task header. Feed messages via `task.channel.<level>(...)`.
    with yuio.io.LogTask("Installing packages") as task:
        # A bit of work.
        time.sleep(0.5)

        # `task.iter` will update progress as we iterate over packages.
        for package in task.iter(packages):
            # Set task's comment (shown on the header line).
            task.comment("downloading %s", package)

            # Some heavy work. Log lines stream into the pane.
            download(task, package)

            # Update task's comment.
            task.comment("installing %s", package)

            # More heavy work.
            install(task, package)

        time.sleep(0.3)

    yuio.io.success("Successfully installed %s", yuio.io.JoinStr(packages))

import time
from concurrent.futures import ThreadPoolExecutor, as_completed

import yuio.io


def install_package(package: str):
    time.sleep(0.7)

    with yuio.io.Task(package, persistent=True) as pkg_task:
        # Set task's comment.
        pkg_task.comment("downloading")

        for i in range(101):
            # Set progress as percentage, just for demonstration.
            pkg_task.progress(i / 100)

            time.sleep(0.05)

        # Clear progress, update task's comment.
        pkg_task.progress(None)
        pkg_task.comment("installing")

        time.sleep(1.6)


if __name__ == "__main__":
    packages = [
        "htop",
        "pyenv",
        "virtualenv",
        "node",
        "rust",
        "ruby",
        "cpp",
    ]

    yuio.io.heading("Yuio's tasks showcase")
    yuio.io.info("Going to install some packages to demonstrate you progressbars!")

    with (
        ThreadPoolExecutor(max_workers=8) as pool,
        yuio.io.Task("Installing packages") as task,
    ):
        time.sleep(2)

        task.progress(0)

        futures = []

        for package in packages:
            future = pool.submit(yuio.io.copy_current_context(install_package), package)
            futures.append(future)
            time.sleep(0.3)

        for future in task.iter(
            as_completed(futures), total=len(futures), unit=" packages"
        ):
            future.result()

    yuio.io.success("Successfully installed %s", yuio.io.JoinStr(packages))

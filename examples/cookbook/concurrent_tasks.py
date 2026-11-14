import asyncio
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

import yuio.io

PACKAGES = ["htop", "pyenv", "virtualenv", "node", "rust", "ruby", "cpp"]


def install_with_subtasks(packages: list[str]):
    def install_one(pkg: str):
        with yuio.io.Task(pkg, persistent=True) as pkg_task:  # [1]_
            pkg_task.comment("downloading")
            for i in range(20):
                pkg_task.progress((i + 1) / 20)
                time.sleep(0.2)
            pkg_task.comment("installing")
            time.sleep(0.1)

    with (
        yuio.io.Task("Installing packages") as task,
        ThreadPoolExecutor(max_workers=4) as pool,
    ):
        time.sleep(2)

        task.progress(0)

        futures = []

        for package in packages:
            future = pool.submit(
                yuio.io.copy_current_context(install_one),  # [2]_
                package,  # [3]_
            )
            futures.append(future)
            time.sleep(0.3)

        for future in task.iter(
            as_completed(futures),  # [4]_
            total=len(futures),  # [5]_
            unit=" packages",
        ):
            future.result()

    yuio.io.success("Done!")


async def install_async(packages: list[str]):
    async def install_one(i: int, pkg: str):
        await asyncio.sleep(i * 0.3)

        with yuio.io.Task(pkg, persistent=True) as pkg_task:  # [1]_
            pkg_task.comment("downloading")
            for step in range(20):
                pkg_task.progress((step + 1) / 20)
                await asyncio.sleep(0.2)
            pkg_task.comment("installing")
            await asyncio.sleep(0.5)

    with yuio.io.Task("Installing packages") as task:
        await asyncio.sleep(2)

        task.progress(0)

        futures = [install_one(i, package) for i, package in enumerate(packages)]

        for future in task.iter(
            asyncio.as_completed(futures),  # [2]_
            total=len(futures),  # [3]_
            unit=" packages",
        ):
            await future

    yuio.io.success("Done!")


if __name__ == "__main__":
    yuio.io.heading("Concurrent with thread pool")
    install_with_subtasks(PACKAGES)

    yuio.io.heading("Concurrent with async tasks")
    asyncio.run(install_async(PACKAGES))

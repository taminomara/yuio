import asyncio
import random

import yuio.io


def is_service_ready() -> bool:
    return random.random() < 0.05


def wait_for_service_sync(timeout: float = 30.0) -> None:
    with yuio.io.Task("Waiting for service") as task:  # [1]_
        for _ in task.iter_time(timeout, interval=0.5):  # [2]_
            if is_service_ready():
                break
        else:
            raise TimeoutError(f"service did not start in {timeout}s")  # [3]_


async def is_service_ready_async() -> bool:
    await asyncio.sleep(0)
    return random.random() < 0.05


async def wait_for_service_async(timeout: float = 30.0) -> None:
    with yuio.io.Task("Waiting for service") as task:
        async for _ in task.async_iter_time(timeout, interval=0.5):  # [1]_
            if await is_service_ready_async():
                break
        else:
            raise TimeoutError(f"service did not start in {timeout}s")


if __name__ == "__main__":
    yuio.io.heading("Bare wait")
    yuio.io.wait(2, "Cooling down")

    yuio.io.heading("Sync polling with timeout")
    try:
        wait_for_service_sync(timeout=5.0)
    except TimeoutError as exc:
        yuio.io.warning("%s", exc)

    yuio.io.heading("Async polling with timeout")
    try:
        asyncio.run(wait_for_service_async(timeout=5.0))
    except TimeoutError as exc:
        yuio.io.warning("%s", exc)

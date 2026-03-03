import asyncio
from typing import Set


class TTSTaskManager:
    def __init__(self):
        self.active_tasks: Set[asyncio.Task] = set()

    def add_task(self, task: asyncio.Task) -> None:
        self.active_tasks.add(task)
        task.add_done_callback(self.active_tasks.discard)

    async def cancel_all(self) -> None:
        for task in self.active_tasks.copy():
            if not task.done():
                task.cancel()
        await asyncio.gather(*self.active_tasks, return_exceptions=True)
        self.active_tasks.clear()

    def clear(self) -> None:
        self.active_tasks.clear()





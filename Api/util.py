import asyncio
from typing import Any, Literal
from pydantic import BaseModel
from Api.types import JobData
import asyncio
from playwright.async_api import Page

class ExpiringKVStore:
    def __init__(self, default_ttl_minutes: float = 5.0):
        self._store: dict[str, Any] = {}
        self._futures: dict[str, asyncio.Future] = {}
        self._expiry_tasks: dict[str, asyncio.Task] = {}
        self._default_ttl_seconds = default_ttl_minutes * 60
        self.timeout_seconds=30

    def _get_or_create_future(self, key: str) -> asyncio.Future:
        if key in self._store:
            # Already set, return a pre-completed future
            fut = asyncio.get_running_loop().create_future()
            fut.set_result(self._store[key])
            return fut

        if key not in self._futures:
            self._futures[key] = asyncio.get_running_loop().create_future()
        return self._futures[key]

    async def get(self, key: str) -> Any:
        """Awaits the value for a key.

        Throws asyncio.TimeoutError if it takes too long.
        """
        if key in self._store:
            return self._store[key]

        fut = self._get_or_create_future(key)

        try:
        # Automatically cancels/raises TimeoutError if duration is exceeded
            async with asyncio.timeout(self.timeout_seconds):
                return await fut
        except asyncio.TimeoutError:
          # Clean up if nobody else is waiting and it's still missing
            if key in self._futures and not self._futures[key].done():
                self._futures[key].cancel()
                self._futures.pop(key, None)
            raise

    def set(self, key: str, value: Any) -> None:
        """Sets the key-value pair, waking up any awaiters,

        and schedules its automatic deletion after x minutes.
        """
        self._store[key] = value

        # 1. Resolve the future if any coroutines are waiting for it
        if key in self._futures:
            fut = self._futures[key]
            if not fut.done():
                fut.set_result(value)

    # 2. Cancel any existing expiration timer for this key
        if key in self._expiry_tasks:
            self._expiry_tasks[key].cancel()

    # 3. Schedule automatic deletion after TTL
        self._expiry_tasks[key] = asyncio.create_task(self._expire_key(key, self._default_ttl_seconds))

    async def _expire_key(self, key: str, delay: float) -> None:
        try:
            await asyncio.sleep(delay)
        except asyncio.CancelledError:
            return  # Timer was reset or manually cleared

        # Delete the KV pair
        self._store.pop(key, None)
        self._futures.pop(key, None)
        self._expiry_tasks.pop(key, None)

description_storage=ExpiringKVStore()



class FormPayload(BaseModel):
    job_board:Literal["ashby", "lever"]
    html: str
    identifier:str
    user_experience_data:JobData
    user_additional_data:dict[str,str]

class ResumePayload(BaseModel):
    job_board:Literal["ashby", "lever"]
    text: str
    identifier:str
    user_experience_data:JobData

# The shared queue that holds our pre-opened pages
page_pool: asyncio.Queue[Page] = asyncio.Queue() 
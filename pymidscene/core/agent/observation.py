"""Sample one screen window and expose its frames to read-only Agent methods."""

import asyncio
import time

from ..screenshot_device import ScreenshotDevice


class _Frames(ScreenshotDevice):
    def __init__(self, frames):
        self.frames = tuple(frames)

    async def capture_screenshot_with_size(self):
        if not self.frames:
            raise RuntimeError("UI observation has been disposed")
        _, image, size = self.frames[-1]
        return image, size


class UIObservation:
    def __init__(self, agent, frames, started_at: int, ended_at: int):
        from .agent import Agent

        self.started_at = started_at
        self.ended_at = ended_at
        self._device = _Frames(frames)
        self._agent = Agent(self._device, driver_type="observation", enable_recording=False)
        self._agent.model_config_manager = agent.model_config_manager
        self._agent._ai_contexts = agent._ai_contexts.copy()
        self._agent._observed_frames = self._device.frames

    @property
    def frame_count(self) -> int:
        return len(self._device.frames)

    async def ai_query(self, prompt, **options):
        return await self._agent.ai_query(prompt, **options)

    async def ai_boolean(self, prompt, **options):
        return await self._agent.ai_boolean(prompt, **options)

    async def ai_number(self, prompt, **options):
        return await self._agent.ai_number(prompt, **options)

    async def ai_string(self, prompt, **options):
        return await self._agent.ai_string(prompt, **options)

    async def ai_ask(self, prompt, **options):
        return await self._agent.ai_ask(prompt, **options)

    async def ai_assert(self, assertion, message="", **options):
        return await self._agent.ai_assert(assertion, message, **options)

    async def dispose(self) -> None:
        self._device.frames = ()
        self._agent._observed_frames = ()


class UIObserver:
    def __init__(self, agent, interval_ms: int, max_frames: int, watchdog_ms: int):
        if type(interval_ms) is not int or interval_ms <= 0:
            raise ValueError("Observation interval must be positive milliseconds")
        if type(max_frames) is not int or not 1 <= max_frames <= 50:
            raise ValueError("Observation supports between 1 and 50 frames")
        if type(watchdog_ms) is not int or watchdog_ms <= 0:
            raise ValueError("Observation watchdog must be positive milliseconds")
        self._agent = agent
        self._interval = max(200, interval_ms) / 1000
        self._watchdog = watchdog_ms / 1000
        self._max_frames = max_frames
        self._frames = []
        self._frame_bytes = 0
        self._task = None
        self._observation = None
        self._lock = asyncio.Lock()
        self._disposed = False

    @property
    def buffered_frame_count(self) -> int:
        return len(self._frames)

    async def _capture(self) -> None:
        image, size = await self._agent._capture_live_frame()
        capture = round(time.time() * 1000), image, dict(size)
        self._frames.append(capture)
        self._frame_bytes += len(image)
        while len(self._frames) > self._max_frames or (
            len(self._frames) > 1 and self._frame_bytes > 80 * 1024 * 1024
        ):
            # Keep the endpoints whenever the configured capacity allows it.
            remove_at = 1 if len(self._frames) > 2 else 0
            if len(self._frames) > 3:
                remove_at = min(
                    range(1, len(self._frames) - 1),
                    key=lambda index: self._frames[index + 1][0] - self._frames[index - 1][0],
                )
            self._frame_bytes -= len(self._frames.pop(remove_at)[1])

    async def start(self) -> None:
        self._started_at = round(time.time() * 1000)
        await asyncio.wait_for(self._capture(), 3)
        self._task = asyncio.create_task(self._sample())

    async def _sample(self) -> None:
        deadline = time.monotonic() + self._watchdog
        try:
            while deadline - time.monotonic() > self._interval:
                await asyncio.sleep(self._interval)
                await asyncio.wait_for(self._capture(), 3)
            self._finish()
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            self._error = exc
            self._release_agent()

    def _release_agent(self) -> None:
        if self._agent._active_observer is self:
            self._agent._active_observer = None

    def _finish(self) -> None:
        self._observation = UIObservation(
            self._agent, self._frames, self._started_at, round(time.time() * 1000)
        )
        self._frames.clear()
        self._release_agent()

    async def stop(self) -> UIObservation:
        async with self._lock:
            if self._disposed:
                raise RuntimeError("UI observer has been disposed")
            if self._task is not None and not self._task.done():
                self._task.cancel()
                await asyncio.gather(self._task, return_exceptions=True)
            if error := getattr(self, "_error", None):
                raise RuntimeError("UI observation capture failed") from error
            if self._observation is None:
                try:
                    await asyncio.wait_for(self._capture(), 3)
                    self._finish()
                except BaseException:
                    self._release_agent()
                    raise
            return self._observation

    async def dispose(self) -> None:
        async with self._lock:
            self._disposed = True
            if self._task is not None and not self._task.done():
                self._task.cancel()
                await asyncio.gather(self._task, return_exceptions=True)
            self._frames.clear()
            if self._observation is not None:
                await self._observation.dispose()
            self._release_agent()

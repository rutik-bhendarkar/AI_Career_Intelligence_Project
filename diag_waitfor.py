"""Diagnostic 2: after wait_for fires, does the PROCESS hang joining the stuck thread (uvicorn sys.exit path)?"""
import asyncio
import sys
import threading
import time

from fastapi.concurrency import run_in_threadpool


def blocker():
    print(f"  [thread] entered, sleeping 15s at {time.monotonic():.1f}", flush=True)
    time.sleep(15)
    print(f"  [thread] finished at {time.monotonic():.1f}", flush=True)


async def main():
    t = time.monotonic()
    try:
        await asyncio.wait_for(run_in_threadpool(blocker), timeout=2)
    except asyncio.TimeoutError:
        print(f"deadline fired at {time.monotonic() - t:.2f}s (as in main.py lifespan)", flush=True)
    print("simulating uvicorn sys.exit(1) after 'Application startup failed. Exiting.'", flush=True)
    sys.exit(1)


asyncio.run(main())

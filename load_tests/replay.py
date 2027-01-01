"""Disposable prefork worker entry point for repeatable benchmark sleep draws."""
from multiprocessing import Value
import os
import random

from worker import tasks

if os.environ["FORGE_DB"] != "forge_test" or tasks.TEST:
    raise RuntimeError("Requires isolated full-duration worker")


class Sequence:
    # The prefork children inherit this shared index. Keep retry jitter untouched.
    index = Value("i", 0)

    @classmethod
    def randint(cls, low, high):
        if (low, high) != (30, 90):
            raise ValueError("Unexpected simulation bounds")
        with cls.index.get_lock():
            n = cls.index.value
            cls.index.value += 1
        return random.Random(11000+n).randint(low, high)


tasks.random = Sequence
celery = tasks.celery

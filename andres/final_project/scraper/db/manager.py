from prisma import Prisma

from typing import List, Optional
from prisma import Prisma

class PrismaClientSingleton:
    _instance = None

    @classmethod
    def get_instance(cls) -> Prisma:
        if cls._instance is None:
            cls._instance = Prisma()
        return cls._instance

    @classmethod
    async def connect(cls):
        instance = cls.get_instance()
        if not instance.is_connected():
            await instance.connect()

    @classmethod
    async def disconnect(cls):
        instance = cls.get_instance()
        if instance.is_connected():
            await instance.disconnect()

class BaseModel:
    prisma = PrismaClientSingleton.get_instance()

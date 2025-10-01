from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage

from Bronze.handler import router as сrouter
from Bronze.communication import router as comm_router
from Bronze.manicure_pedicure import router as manic_router
from Registration.registration import router as reg_router
from Bronze.solarium import router as solarium_router
from Bronze.second_keyboard import router as sec_key_router
from Bronze.creams import router as creams_router
from Bronze.admin_panel import router as ad_pan_router
from Registration.solarium_registration import router as sol_router
from Registration.hair_registration import router as hair_router

import asyncio

BOT_TOKEN = "Your Token"

bot = Bot(token=BOT_TOKEN)

storage = MemoryStorage()
dp = Dispatcher(storage=storage)

async def main():
    dp.include_router(сrouter)
    dp.include_router(comm_router)
    dp.include_router(manic_router)
    dp.include_router(reg_router)
    dp.include_router(solarium_router)
    dp.include_router(sec_key_router)
    dp.include_router(creams_router)
    dp.include_router(ad_pan_router)
    dp.include_router(sol_router)
    dp.include_router(hair_router)

    await dp.start_polling(bot)

if __name__ == '__main__':
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print('Bye')


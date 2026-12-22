import asyncio

from config.env import AppConfig
from module_future.dao.future_kdj_signal_dao import FutureKdjSignalDao


class FutureKdjSignalService:
    @classmethod
    async def get_signals(cls, contract_code: str, trade_date: str | None = None) -> dict:
        day = trade_date.replace('-', '') if trade_date else None
        return await asyncio.to_thread(
            FutureKdjSignalDao.get_signals, AppConfig.future_stat_db_path, contract_code.upper(), day
        )

    @classmethod
    async def get_daily_signals(cls, trade_date: str | None = None) -> dict:
        day = trade_date.replace('-', '') if trade_date else None
        return await asyncio.to_thread(
            FutureKdjSignalDao.get_daily_signals, AppConfig.future_stat_db_path, day
        )

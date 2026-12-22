from typing import Annotated

from fastapi import Query, Response

from common.router import APIRouterPro
from module_future.service.future_kdj_signal_service import FutureKdjSignalService
from utils.response_util import ResponseUtil

future_kdj_signal_controller = APIRouterPro(prefix='/future/kdj', order_num=42, tags=['期货-KDJ信号'])


@future_kdj_signal_controller.get('/signals', summary='查询期货多周期KDJ双叉信号')
async def get_future_kdj_signals(
    contract_code: Annotated[str, Query(alias='contractCode', min_length=3, max_length=60)],
    trade_date: Annotated[str | None, Query(alias='tradeDate', max_length=10)] = None,
) -> Response:
    data = await FutureKdjSignalService.get_signals(contract_code, trade_date)
    return ResponseUtil.success(data=data)


@future_kdj_signal_controller.get('/daily-signals', summary='查询期货日线KDJ9/KDJ90叉信号列表')
async def get_future_daily_kdj_signals(
    trade_date: Annotated[str | None, Query(alias='tradeDate', max_length=10)] = None,
) -> Response:
    data = await FutureKdjSignalService.get_daily_signals(trade_date)
    return ResponseUtil.success(data=data)

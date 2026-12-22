import request from '@/utils/request'

export const getFutureKline = params => request({ url: '/future/kline', method: 'get', params })
export const getFutureKdjSignals = params => request({ url: '/future/kdj/signals', method: 'get', params })
export const getFutureDailyKdjSignals = params => request({ url: '/future/kdj/daily-signals', method: 'get', params })

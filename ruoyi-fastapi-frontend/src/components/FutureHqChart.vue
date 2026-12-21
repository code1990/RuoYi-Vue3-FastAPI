<template>
  <div ref="element" class="hq-chart"><span v-if="error" class="chart-error">{{ error }}</span></div>
</template>

<script setup>
import { nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { getFutureKline } from '@/api/future/kline'
import { registerKdjSignals } from '@/utils/kdjSignal'

const props = defineProps({ contractCode: { type: String, required: true }, contractName: { type: String, default: '' }, period: { type: String, required: true } })
const element = ref(null)
const error = ref('')
let chart
let hqChartPromise
const hqChartUrl = '/hqchart/' + 'umychart.web.js'

const periodId = { '15m': 6, '60m': 8, '1d': 0 }
const hqSymbol = value => String(value || '').replace(/\.XSGE$/i, '.SHFE').replace(/\.XDCE$/i, '.DCE').replace(/\.XZCE$/i, '.CZCE').replace(/\.XGFE$/i, '.GZFE').replace(/\.XCFE$/i, '.CFFEX').replace(/\.SHGE$/i, '.SHFE')
const rowsForChart = rows => {
  let previous
  return rows.map(item => {
    const time = String(item.time)
    const row = [Number(time.slice(0, 8)), previous ?? item.open, item.open, item.high, item.low, item.close, item.volume || 0, item.turnover || 0]
    if (time.length > 8) row.push(Number(time.slice(8)))
    previous = item.close
    return row
  })
}
const minuteData = rows => {
  const last = rows.at(-1) || {}
  const time = String(last.time || '')
  return { code: 0, stock: [{ name: props.contractName || props.contractCode, symbol: hqSymbol(props.contractCode), date: Number(time.slice(0, 8)) || 0, time: Number(time.slice(8)) || 0, price: last.close || 0, open: last.open || 0, high: last.high || 0, low: last.low || 0, vol: last.volume || 0, amount: last.turnover || 0, yclose: rows[0]?.open || 0, yclearing: rows[0]?.open || 0, minute: rows.map(item => {
    const value = String(item.time)
    return { date: Number(value.slice(0, 8)), time: Number(value.slice(8)), price: item.close, open: item.open, high: item.high, low: item.low, vol: item.volume || 0, amount: item.turnover || 0, avprice: item.close }
  }) }] }
}
async function network(data, callback) {
  data.PreventDefault = true
  try {
    const response = await getFutureKline({ contractCode: props.contractCode, period: props.period, count: props.period === 'minute' ? 500 : 180 })
    const rows = response.data?.rows || []
    error.value = rows.length ? '' : '暂无行情数据'
    callback(props.period === 'minute' ? minuteData(rows) : { name: props.contractName || props.contractCode, symbol: hqSymbol(props.contractCode), data: rowsForChart(rows), ver: props.period.endsWith('m') ? 2 : undefined })
  } catch {
    error.value = '行情暂不可用'
    callback(props.period === 'minute' ? minuteData([]) : { name: props.contractCode, symbol: hqSymbol(props.contractCode), data: [] })
  }
}
function destroy() {
  chart?.ChartDestroy?.()
  chart = null
  if (element.value) element.value.replaceChildren()
}
async function create() {
  destroy()
  if (!element.value || !props.contractCode) return
  const HQChart = await (hqChartPromise ||= import(/* @vite-ignore */ hqChartUrl).then(module => module.default))
  if (!window.__futureKdjRegistered) { registerKdjSignals(HQChart.JSIndexScript); window.__futureKdjRegistered = true }
  HQChart.JSChart.GetResource().FrameLogo.Text = null
  chart = HQChart.JSChart.Init(element.value)
  const common = { Symbol: hqSymbol(props.contractCode), Border: { Left: 0, Right: 0, Top: 0, Bottom: 20 }, IsAutoUpdate: false, IsShowRightMenu: false, NetworkFilter: network }
  chart.SetOption(props.period === 'minute'
    ? { ...common, Type: '分钟走势图', DayCount: 1, Windows: [{ Index: 'MACD' }], MinuteVol: { BarColorType: 0 } }
    : { ...common, Type: '历史K线图', Windows: [{ Index: 'MA' }, { Index: 'KDJ9_SIGNAL' }, { Index: 'KDJ90_SIGNAL' }], KLine: { Period: periodId[props.period], PageSize: 80, RightSpaceCount: 0 }, Frame: [{ IsShowRightText: false }, { IsShowRightText: false }, { IsShowRightText: false }] })
}

onMounted(() => nextTick(() => void create()))
onBeforeUnmount(destroy)
watch(() => [props.contractCode, props.period], () => nextTick(() => void create()))
</script>

<style scoped>
.hq-chart{position:relative;width:100%;height:100%;min-height:0;background:#fff}.chart-error{position:absolute;z-index:2;top:50%;left:0;width:100%;text-align:center;color:#8a96a8;font-size:13px}
</style>

<template>
  <div class="hq-chart">
    <div ref="element" class="hq-canvas"></div>
    <div v-if="period === 'minute'" class="signal-layer">
      <div v-for="marker in markers" :key="marker.key" class="signal-mark" :class="[marker.signalType, 'tf-' + marker.timeframe]" :style="{ left: marker.left + 'px', top: marker.top + 'px' }" :title="marker.title">
        <i class="signal-line" /><b>{{ marker.label }}</b>
      </div>
    </div>
    <span v-if="error" class="chart-error">{{ error }}</span>
  </div>
</template>

<script setup>
import { nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { getFutureKdjSignals, getFutureKline } from '@/api/future/kline'
import { registerKdjSignals, resolveKdjContractCode } from '@/utils/kdjSignal'

const props = defineProps({ contractCode: { type: String, required: true }, contractName: { type: String, default: '' }, period: { type: String, required: true }, refreshTick: { type: Number, default: 0 } })
const element = ref(null)
const error = ref('')
let chart
let hqChartPromise
let minuteTimes = []
let signalRows = []
let markerTimers = []
let resizeObserver
const markers = ref([])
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
    if (props.period === 'minute') minuteTimes = rows.map(item => Number(item.time)).filter(Number.isFinite)
    callback(props.period === 'minute' ? minuteData(rows) : { name: props.contractName || props.contractCode, symbol: hqSymbol(props.contractCode), data: rowsForChart(rows), ver: props.period.endsWith('m') ? 2 : undefined })
    if (props.period === 'minute') scheduleMarkers()
  } catch {
    error.value = '行情暂不可用'
    callback(props.period === 'minute' ? minuteData([]) : { name: props.contractCode, symbol: hqSymbol(props.contractCode), data: [] })
  }
}
function clearMarkerWork() {
  markerTimers.forEach(timer => clearTimeout(timer))
  markerTimers = []
  if (resizeObserver) { resizeObserver.disconnect(); resizeObserver = null }
}
function scheduleMarkers() {
  markerTimers.forEach(timer => clearTimeout(timer))
  markerTimers = [0, 120, 400, 1200].map(delay => setTimeout(drawMarkers, delay))
}
function drawMarkers() {
  if (props.period !== 'minute' || !chart || !signalRows.length || !minuteTimes.length || !element.value) { markers.value = []; return }
  const container = chart.JSChartContainer || chart
  const frame = container?.Frame?.SubFrame?.[0]?.Frame
  const width = element.value.clientWidth || 1
  const lanes = { '15m': 4, '60m': 24, '1d': 44 }
  const labels = { '15m': '15', '60m': '60', '1d': '1d' }
  const result = []
  signalRows.forEach(signal => {
    const barTime = Number(signal.barTime)
    let index = -1
    if (signal.timeframe === '1d') {
      const dateText = String(barTime).slice(0, 8)
      for (let i = minuteTimes.length - 1; i >= 0; i -= 1) { if (String(minuteTimes[i]).slice(0, 8) === dateText) { index = i; break } }
      if (index < 0) index = minuteTimes.length - 1
    } else {
      index = minuteTimes.findIndex(time => time === barTime)
      if (index < 0) index = minuteTimes.findIndex(time => time >= barTime)
      if (index < 0) index = minuteTimes.length - 1
    }
    if (index < 0) return
    let x = typeof frame?.GetXFromIndex === 'function' ? Number(frame.GetXFromIndex(index)) : (index + 0.5) / minuteTimes.length * width
    if (!Number.isFinite(x)) x = (index + 0.5) / minuteTimes.length * width
    x = Math.min(Math.max(x, 16), width - 16)
    const direction = signal.signalType === 'red' ? '红叉' : '绿叉'
    const k9 = signal.kdj9 || {}, k90 = signal.kdj90 || {}
    result.push({
      key: signal.timeframe + '-' + signal.barTime + '-' + signal.signalType,
      timeframe: signal.timeframe,
      signalType: signal.signalType,
      left: Math.round(x),
      top: lanes[signal.timeframe] || 4,
      label: (labels[signal.timeframe] || signal.timeframe) + '×' + (signal.crossCount || 0),
      title: (signal.timeframe === '1d' ? '日线' : signal.timeframe) + ' ' + direction + ' ' + (signal.crossCount || 0) + '叉 ' + barTime + ' | KDJ9 K=' + Number(k9.k ?? 0).toFixed(2) + ' D=' + Number(k9.d ?? 0).toFixed(2) + ' / KDJ90 K=' + Number(k90.k ?? 0).toFixed(2) + ' D=' + Number(k90.d ?? 0).toFixed(2),
    })
  })
  markers.value = result
}
async function loadSignals() {
  if (props.period !== 'minute') return
  try {
    const response = await getFutureKdjSignals({ contractCode: resolveKdjContractCode(props.contractCode) })
    signalRows = response.data?.rows || []
  } catch {
    signalRows = []
  }
  scheduleMarkers()
}
function destroy() {
  clearMarkerWork()
  markers.value = []
  minuteTimes = []
  signalRows = []
  chart?.ChartDestroy?.()
  chart = null
  if (element.value) element.value.replaceChildren()
}
function loadHqChart() {
  hqChartPromise ||= fetch(hqChartUrl).then(response => {
    if (!response.ok) throw new Error('hqchart load failed: ' + response.status)
    return response.text()
  }).then(text => {
    const url = URL.createObjectURL(new Blob([text], { type: 'text/javascript' }))
    return import(/* @vite-ignore */ url).then(module => module.default)
  })
  return hqChartPromise
}
async function create() {
  destroy()
  if (!element.value || !props.contractCode) return
  const HQChart = await loadHqChart()
  if (!window.__futureKdjRegistered) { registerKdjSignals(HQChart.JSIndexScript); window.__futureKdjRegistered = true }
  HQChart.JSChart.GetResource().FrameLogo.Text = null
  chart = HQChart.JSChart.Init(element.value)
  const common = { Symbol: hqSymbol(props.contractCode), Border: { Left: 0, Right: 0, Top: 0, Bottom: 20 }, IsAutoUpdate: false, IsShowRightMenu: false, NetworkFilter: network }
  chart.SetOption(props.period === 'minute'
    ? { ...common, Type: '分钟走势图', DayCount: 1, Windows: [], MinuteVol: { BarColorType: 0 }, Frame: [{ SplitCount: 2 }] }
    : { ...common, IsApiPeriod: true, Type: '历史K线图', Windows: [{ Index: 'MA' }, { Index: 'KDJ9_SIGNAL' }, { Index: 'KDJ90_SIGNAL' }], KLine: { Period: periodId[props.period], PageSize: 24, RightSpaceCount: 0 }, Frame: [{ IsShowRightText: false }, { IsShowRightText: false }, { IsShowRightText: false }] })
  if (props.period === 'minute') {
    if (typeof ResizeObserver !== 'undefined' && element.value) {
      resizeObserver = new ResizeObserver(() => scheduleMarkers())
      resizeObserver.observe(element.value)
    }
    void loadSignals()
  }
}

onMounted(() => nextTick(() => void create()))
onBeforeUnmount(destroy)
watch(() => [props.contractCode, props.period], () => nextTick(() => void create()))
watch(() => props.refreshTick, () => { if (props.period === 'minute') void loadSignals() })
</script>

<style scoped>
.hq-chart{position:relative;width:100%;height:100%;min-height:0;background:#fff;overflow:hidden}.hq-canvas{width:100%;height:100%;min-height:0}.chart-error{position:absolute;z-index:2;top:50%;left:0;width:100%;text-align:center;color:#8a96a8;font-size:13px}
.signal-layer{position:absolute;inset:0;z-index:3;overflow:hidden;pointer-events:none}
.signal-mark{position:absolute;display:flex;justify-content:center;transform:translateX(-50%);font-size:10px;line-height:1}
.signal-mark b{padding:2px 4px;border-radius:3px;color:#fff;white-space:nowrap;font-weight:600;box-shadow:0 1px 3px #00000026}
.signal-mark.red b{background:#d84343}.signal-mark.green b{background:#19a06c}
.signal-mark.tf-15m b{outline:1px solid #ffd166}.signal-mark.tf-60m b{outline:1px solid #6fa8ff}.signal-mark.tf-1d b{outline:1px solid #c08cff}
.signal-mark.red{color:#d84343}.signal-mark.green{color:#19a06c}
.signal-line{position:absolute;top:16px;width:1px;height:2000px;background:currentColor;opacity:.28}
</style>

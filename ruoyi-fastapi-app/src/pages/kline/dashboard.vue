<template>
  <view class="dashboard">
    <aside class="contracts">
      <view class="brand"><b>期货行情大屏</b><text>模拟交易研究</text></view>
      <input v-model="keyword" class="search" placeholder="搜索品种或合约" />
      <scroll-view scroll-y class="contract-list">
        <view v-for="item in filteredContracts" :key="item.code" :class="['contract', { active: item.code === code }]" @click="select(item)">
          <view><b>{{ item.name || item.code }}</b><text>{{ item.code }}</text></view>
          <view :class="Number(item.change) >= 0 ? 'up' : 'down'"><b>{{ price(item.price) }}</b><text>{{ signed(item.change) }}%</text></view>
        </view>
        <view v-if="!filteredContracts.length" class="empty">暂无品种</view>
      </scroll-view>
    </aside>
    <main class="content">
      <header><view><b>{{ selected.name || code || '选择品种' }}</b><text>{{ code }} · {{ updatedAt }}</text></view><button size="mini" @click="loadQuotes">刷新列表</button></header>
      <section class="minute-panel"><view class="panel-title"><b>分时走势</b><text>当日实时行情</text></view><div id="future-dashboard-minute" class="chart"></div></section>
      <section class="period-grid">
        <view v-for="period in periods" :key="period.value" class="period-panel"><view class="panel-title"><b>{{ period.label }}</b><text>KDJ 9 / 90</text></view><div :id="`future-dashboard-${period.value}`" class="chart"></div></view>
      </section>
      <text v-if="error" class="error">{{ error }}</text>
    </main>
  </view>
</template>

<script setup>
import { computed, nextTick, onBeforeUnmount, ref } from 'vue'
import { onLoad, onShow, onHide } from '@dcloudio/uni-app'
// #ifdef H5
import HQChart from '@/vendor/hqchart/umychart.uniapp.h5'
// #endif
import { registerKdjSignals } from '@/utils/kdj9Signal'
import { getFutureKline } from '@/api/future/kline'
import { getFutureQuotes } from '@/api/future/paper-trading'

const code = ref(''), selected = ref({}), contracts = ref([]), keyword = ref(''), error = ref(''), updatedAt = ref('--')
const periods = [{ value: '15m', label: '15 分钟' }, { value: '60m', label: '60 分钟' }, { value: '1d', label: '日线' }]
const chartIds = ['minute', ...periods.map(item => item.value)]
const charts = new Map(); let timer
const filteredContracts = computed(() => { const term = keyword.value.trim().toLowerCase(); return term ? contracts.value.filter(item => `${item.name || ''}${item.code || ''}`.toLowerCase().includes(term)) : contracts.value })
const price = value => value == null ? '--' : Number(value).toFixed(2)
const signed = value => value == null ? '--' : `${Number(value) >= 0 ? '+' : ''}${Number(value).toFixed(2)}`
const hqSymbol = value => String(value || '').replace(/\.XSGE$/i, '.SHFE').replace(/\.XDCE$/i, '.DCE').replace(/\.XZCE$/i, '.CZCE').replace(/\.XGFE$/i, '.GZFE').replace(/\.XCFE$/i, '.CFFEX')
function normalise(row) { return { code: row.contractCode || row.contract_code || row.code, name: row.contractName || row.contract_name || row.name, price: row.lastPrice ?? row.last_px ?? row.price, change: row.changeRate ?? row.px_change_rate ?? row.change } }
function rowsToKline(rows) { let previous; return rows.map(item => { const text = String(item.time); const data = [Number(text.slice(0, 8)), previous ?? item.open, item.open, item.high, item.low, item.close, item.volume || 0, item.turnover || 0]; if (text.length > 8) data.push(Number(text.slice(8))); previous = item.close; return data }) }
function minuteData(rows) { const last = rows.at(-1) || {}; const text = String(last.time || ''); return { code: 0, stock: [{ name: selected.value.name || code.value, symbol: hqSymbol(code.value), date: Number(text.slice(0, 8)) || 0, time: Number(text.slice(8)) || 0, price: last.close || 0, open: last.open || 0, high: last.high || 0, low: last.low || 0, yclose: rows[0]?.open || 0, minute: rows.map(item => { const value = String(item.time); return { date: Number(value.slice(0, 8)), time: Number(value.slice(8)), price: item.close, open: item.open, high: item.high, low: item.low, vol: item.volume || 0, amount: item.turnover || 0, avprice: item.close } }) }] } }
function callback(done, payload) { done(payload) }
function network(period) { return async (data, done) => { data.PreventDefault = true; try { const response = await getFutureKline({ contractCode: code.value, period, count: period === 'minute' ? 500 : 180 }); const rows = response.data?.rows || []; if (data.Name?.includes('Minute')) return callback(done, minuteData(rows)); callback(done, { name: selected.value.name || code.value, symbol: hqSymbol(code.value), data: rowsToKline(rows) }) } catch { error.value = '行情读取失败，请稍后重试'; callback(done, data.Name?.includes('Minute') ? minuteData([]) : { name: code.value, symbol: hqSymbol(code.value), data: [] }) } } }
function option(period) { const base = { Symbol: hqSymbol(code.value), IsAutoUpdate: false, IsShowRightMenu: false, Border: { Left: 0, Right: 0, Top: 0, Bottom: 8 }, NetworkFilter: network(period) }; return period === 'minute' ? { ...base, Type: '分钟走势图', DayCount: 1 } : { ...base, Type: '历史K线图', Windows: [{ Index: 'MA' }, { Index: 'KDJ9_SIGNAL' }, { Index: 'KDJ90_SIGNAL' }], KLine: { Period: { '15m': 6, '60m': 8, '1d': 0 }[period], PageSize: 24, RightSpaceCount: 0 }, Frame: [{ IsShowRightText: false }, { IsShowRightText: false }, { IsShowRightText: false }] } }
function clearCharts() { charts.forEach(chart => chart.ChartDestroy?.()); charts.clear(); if (typeof document === 'undefined') return; chartIds.forEach(id => { const node = document.getElementById(`future-dashboard-${id}`); if (node) node.innerHTML = '' }) }
function renderCharts() { if (!code.value || typeof document === 'undefined') return; clearCharts(); registerKdjSignals(HQChart.JSIndexScript); chartIds.forEach(id => { const node = document.getElementById(`future-dashboard-${id}`); if (!node) return; const chart = HQChart.JSChart.Init(node); chart.SetOption(option(id)); charts.set(id, chart) }) }
async function select(item) { if (item.code === code.value) return; code.value = item.code; selected.value = item; error.value = ''; await nextTick(); renderCharts() }
async function loadQuotes() { try { const response = await getFutureQuotes({ pageSize: 200 }); contracts.value = (response.data?.rows || response.data?.list || []).map(normalise).filter(item => item.code); if (!code.value && contracts.value[0]) await select(contracts.value[0]); updatedAt.value = new Date().toLocaleTimeString('zh-CN', { hour12: false }) } catch { error.value = '品种列表读取失败' } }
function start() { stop(); loadQuotes(); timer = setInterval(loadQuotes, 30000) }
function stop() { clearInterval(timer); timer = undefined }
onLoad(start); onShow(start); onHide(stop); onBeforeUnmount(() => { stop(); clearCharts() })
</script>

<style scoped>
.dashboard{display:flex;width:100vw;height:100vh;overflow:hidden;background:#08111f;color:#dbe7f8}.contracts{width:280px;flex:none;background:#0d1b2d;border-right:1px solid #1f344d;display:flex;flex-direction:column}.brand{padding:24px 20px 18px;border-bottom:1px solid #1f344d}.brand b{display:block;font-size:20px;letter-spacing:1px}.brand text,.panel-title text,header text{display:block;margin-top:5px;font-size:12px;color:#7288a3}.search{margin:14px;width:auto;padding:9px 12px;background:#101f32;border:1px solid #29415e;border-radius:4px;color:#dbe7f8;font-size:13px}.contract-list{flex:1}.contract{display:flex;justify-content:space-between;gap:10px;padding:13px 16px;border-bottom:1px solid #172b42}.contract.active{background:#163557;box-shadow:inset 3px 0 #4ca5ff}.contract b,.contract text{display:block}.contract b{font-size:14px}.contract text{margin-top:4px;font-size:11px;color:#7c91aa}.contract>view:last-child{text-align:right}.up{color:#ff6767!important}.down{color:#44c596!important}.empty{padding:30px;text-align:center;color:#7288a3}.content{min-width:0;flex:1;padding:18px;display:grid;grid-template-rows:auto minmax(280px,1fr) minmax(250px,1fr);gap:14px}header{display:flex;justify-content:space-between;align-items:center}header b{font-size:20px}header button{margin:0;background:#1e70bb;color:#fff;border:0;font-size:12px}.minute-panel,.period-panel{min-width:0;background:#0d1b2d;border:1px solid #1f344d}.panel-title{height:32px;padding:0 12px;display:flex;align-items:center;justify-content:space-between;border-bottom:1px solid #1b3048}.panel-title b{font-size:13px}.panel-title text{margin:0}.chart{height:calc(100% - 32px);min-height:0}.period-grid{min-height:0;display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px}.error{position:fixed;right:24px;bottom:20px;padding:8px 12px;background:#722b3b;color:#fff;border-radius:4px;font-size:12px}@media(max-width:1000px){.contracts{width:220px}.content{padding:10px;gap:10px}.period-grid{gap:10px}.contract{padding:11px}.brand{padding:18px 14px}.dashboard{min-width:900px}}
</style>

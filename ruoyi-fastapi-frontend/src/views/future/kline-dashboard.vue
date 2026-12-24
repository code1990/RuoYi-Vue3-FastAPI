<template>
  <main class="dashboard">
    <header>
      <div><b>期货多周期行情</b><small>FUTURES MULTI-TIMEFRAME WORKSTATION</small></div>
      <span>{{ updatedAt || '—' }}</span>
      <button @click="loadQuotes">刷新行情</button>
      <button class="return" @click="router.push('/index')">返回系统</button>
    </header>
    <section class="body">
      <aside class="contracts">
        <div class="side-title">
          <span>国内可交易合约 <em>{{ sortedQuotes.length }}/{{ quotes.length }}</em></span>
          <span
            class="signal-summary"
            :class="{ active: signalOnly }"
            :title="`日线 ${signalTradeDate || ''} KDJ9/KDJ90：红叉 ${redSignalCount} 个，绿叉 ${greenSignalCount} 个；点击仅看有信号合约`"
            @click="signalOnly = !signalOnly"
          >
            <i class="msg-dot red" /><b>{{ redSignalCount }}</b>
            <i class="msg-dot green" /><b>{{ greenSignalCount }}</b>
          </span>
        </div>
        <div class="quote-head">
          <span>品种 / 合约</span>
          <span>最新</span>
          <span class="sortable" :class="sortField === 'change' ? sortOrder : ''" title="点击切换涨跌正序 / 倒序" @click="toggleChangeSort">
            涨跌{{ sortField === 'change' ? (sortOrder === 'desc' ? '↓' : '↑') : '⇅' }}
          </span>
          <span
            class="sortable signal-sort"
            :class="sortField === 'signal' ? sortOrder : ''"
            :title="sortField === 'signal' ? (sortOrder === 'desc' ? '红叉信号在前（点击切换绿叉信号在前）' : '绿叉信号在前（点击切换红叉信号在前）') : '点击按日线叉信号排序：红叉在前 / 绿叉在前'"
            @click="toggleSignalSort"
          >
            信号{{ sortField === 'signal' ? (sortOrder === 'desc' ? '↓' : '↑') : '⇅' }}
          </span>
        </div>
        <div v-if="!sortedQuotes.length" class="list-empty">暂无合约</div>
        <button
          v-for="quote in sortedQuotes"
          :key="quote.contractCode"
          :class="{ selected: selectedCode === quote.contractCode, 'has-signal': quote.dailySignal }"
          :title="signalTitle(quote.dailySignal)"
          @click="selectedCode = quote.contractCode"
        >
          <span class="contract-main">
            <b>{{ quote.contractName || quote.contractCode }}</b>
            <small>
              {{ quote.contractCode }}
              <span v-if="quote.dailySignal" class="daily-tag" :class="quote.dailySignal.signalType">
                {{ quote.dailySignal.signalType === 'red' ? '红叉' : '绿叉' }}
              </span>
            </small>
            <em v-if="quote.nearDelivery" class="delivery-tag">临近交割 {{ quote.deliveryDays }}天</em>
          </span>
          <strong>{{ price(quote.lastPx) }}</strong>
          <i :class="trend(quote.pxChangeRate)">{{ percent(quote.pxChangeRate) }}</i>
          <span class="signal-cell">
            <template v-if="quote.dailySignal">
              <i class="msg-dot" :class="quote.dailySignal.signalType" />
              <b :class="quote.dailySignal.signalType">{{ quote.dailySignal.crossCount || 0 }}</b>
            </template>
            <span v-else class="signal-none">--</span>
          </span>
        </button>
      </aside>
      <section class="charts">
        <div class="selected">
          <b>{{ selected?.contractName || '选择合约' }}</b>
          <span>{{ selected?.contractCode }}</span>
          <em v-if="selected?.nearDelivery" class="delivery-selected">临近交割 · 剩余 {{ selected.deliveryDays }} 天（最后交易日 {{ selected.lastTradeDate }}）</em>
          <strong :class="trend(selected?.pxChangeRate)">{{ price(selected?.lastPx) }}　{{ percent(selected?.pxChangeRate) }}</strong>
        </div>
        <article class="intraday">
          <h2>分时图 <small>实时行情</small></h2>
          <FutureHqChart v-if="selectedCode" :contract-code="selectedCode" :contract-name="selected?.contractName" period="minute" :refresh-tick="refreshTick" />
        </article>
        <div class="periods">
          <article v-for="item in periods" :key="item.value">
            <h2>{{ item.label }} <small>KDJ9 / KDJ90</small></h2>
            <FutureHqChart v-if="selectedCode" :contract-code="selectedCode" :contract-name="selected?.contractName" :period="item.value" />
          </article>
        </div>
      </section>
    </section>
  </main>
</template>

<script setup name="FutureKlineDashboard">
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import FutureHqChart from '@/components/FutureHqChart.vue'
import { listFutureQuote } from '@/api/future/market'
import { getFutureDailyKdjSignals } from '@/api/future/kline'
import { resolveKdjContractCode } from '@/utils/kdjSignal'

const router = useRouter()
const quotes = ref([])
const dailySignals = ref({})
const signalTradeDate = ref('')
const signalOnly = ref(false)
const selectedCode = ref('')
const updatedAt = ref('')
const sortField = ref('change')
const sortOrder = ref('desc')
const refreshTick = ref(0)

const periods = [
  { label: '15 分钟', value: '15m' },
  { label: '60 分钟', value: '60m' },
  { label: '日线', value: '1d' }
]

const quotesWithSignals = computed(() =>
  quotes.value.map(quote => ({
    ...quote,
    dailySignal: dailySignals.value[quote.contractCode] || dailySignals.value[String(quote.contractCode || '').toUpperCase()] || dailySignals.value[resolveKdjContractCode(quote.contractCode)] || null
  }))
)

function signalSortValue(signal) {
  if (!signal) return 0
  const count = Number(signal.crossCount || 0)
  if (signal.signalType === 'red') return count
  if (signal.signalType === 'green') return -count
  return 0
}

const sortedQuotes = computed(() => {
  let list = quotesWithSignals.value
  if (signalOnly.value) list = list.filter(item => item.dailySignal)
  return [...list].sort((a, b) => {
    const left = sortField.value === 'signal'
      ? signalSortValue(a.dailySignal)
      : Number(a.pxChangeRate || 0)
    const right = sortField.value === 'signal'
      ? signalSortValue(b.dailySignal)
      : Number(b.pxChangeRate || 0)
    const diff = left - right
    return sortOrder.value === 'asc' ? diff : -diff
  })
})

const redSignalCount = computed(() => quotesWithSignals.value.filter(item => item.dailySignal?.signalType === 'red').length)
const greenSignalCount = computed(() => quotesWithSignals.value.filter(item => item.dailySignal?.signalType === 'green').length)

function toggleChangeSort() {
  if (sortField.value === 'change') {
    sortOrder.value = sortOrder.value === 'asc' ? 'desc' : 'asc'
  } else {
    sortField.value = 'change'
    sortOrder.value = 'desc'
  }
}

function toggleSignalSort() {
  if (sortField.value === 'signal') {
    sortOrder.value = sortOrder.value === 'asc' ? 'desc' : 'asc'
  } else {
    sortField.value = 'signal'
    sortOrder.value = 'desc'
  }
}

const selected = computed(() => quotesWithSignals.value.find(item => item.contractCode === selectedCode.value))
const price = value => value === null || value === undefined ? '--' : Number(value).toFixed(2)
const percent = value => value === null || value === undefined ? '--' : `${Number(value) >= 0 ? '+' : ''}${Number(value).toFixed(2)}%`
const trend = value => Number(value) > 0 ? 'rise' : Number(value) < 0 ? 'fall' : 'flat'

function signalTitle(signal) {
  if (!signal) return ''
  const direction = signal.signalType === 'red' ? '红叉' : '绿叉'
  const k9 = signal.kdj9 || {}
  const k90 = signal.kdj90 || {}
  return `日线 ${direction} ${signal.crossCount || 0} 叉 · ${signal.tradeDate || ''} · KDJ9 K=${Number(k9.k ?? 0).toFixed(2)} D=${Number(k9.d ?? 0).toFixed(2)} / KDJ90 K=${Number(k90.k ?? 0).toFixed(2)} D=${Number(k90.d ?? 0).toFixed(2)}`
}

async function loadDailySignals() {
  try {
    const response = await getFutureDailyKdjSignals()
    const data = response.data || {}
    const map = {}
    ;(data.rows || []).forEach(row => { map[row.contractCode] = row })
    dailySignals.value = map
    signalTradeDate.value = data.tradeDate || ''
  } catch {
    /* keep last signal snapshot */
  }
}

async function loadQuotes() {
  try {
    const [response] = await Promise.all([
      listFutureQuote({ scope: 'domestic', contractMode: 'real', pageNum: 1, pageSize: 200 }),
      loadDailySignals()
    ])
    quotes.value = response.rows || response.data?.rows || []
    if (!quotes.value.some(item => item.contractCode === selectedCode.value)) {
      selectedCode.value = quotes.value[0]?.contractCode || ''
    }
    updatedAt.value = new Date().toLocaleTimeString('zh-CN', { hour12: false })
    refreshTick.value += 1
  } catch {
    /* keep last snapshot */
  }
}

onMounted(() => {
  loadQuotes()
})
</script>

<style scoped>
.dashboard { min-width: 1180px; height: 100vh; overflow: hidden; background: #eef2f7; color: #27364d; font-family: "Microsoft YaHei", sans-serif; }
header { height: 58px; display: flex; align-items: center; gap: 16px; padding: 0 20px; background: #152846; color: #fff; }
header div { display: flex; align-items: baseline; gap: 10px; }
header b { font-size: 17px; letter-spacing: .5px; }
header small { color: #a9b8ce; font-size: 10px; letter-spacing: 1px; }
header > span { margin-left: auto; color: #aebbd0; font-size: 12px; }
header button { border: 1px solid #647894; background: transparent; color: #eef3fb; padding: 6px 10px; cursor: pointer; font-size: 12px; }
.return { border-color: #c78a2a; color: #f0c36c; }
.body { display: grid; grid-template-columns: 320px minmax(0, 1fr); height: calc(100vh - 58px); min-height: 0; overflow: hidden; box-sizing: border-box; gap: 12px; padding: 12px; }
.contracts, .intraday, .periods article { overflow: hidden; border: 1px solid #d9e0e9; background: #fff; box-shadow: 0 1px 4px #1d30420d; }
.contracts { overflow-y: auto; min-height: 0; }
.side-title { display: flex; align-items: center; justify-content: space-between; gap: 8px; padding: 13px 12px 10px; color: #1d3557; font-size: 14px; font-weight: 700; }
.side-title em { font-style: normal; font-weight: 400; color: #8490a3; }
.signal-summary { display: inline-flex; align-items: center; gap: 4px; padding: 2px 6px; border: 1px solid #e3e8ef; border-radius: 10px; background: #f7f9fc; color: #64748b; font-size: 11px; font-weight: 600; cursor: pointer; user-select: none; white-space: nowrap; }
.signal-summary b { font-weight: 700; }
.signal-summary.active { border-color: #1d3557; background: #e8f0fb; color: #1d3557; }
.msg-dot { width: 7px; height: 7px; border-radius: 50%; display: inline-block; flex-shrink: 0; }
.msg-dot.red { background: #d84343; box-shadow: 0 0 0 2px rgba(216, 67, 67, .14); }
.msg-dot.green { background: #19a06c; box-shadow: 0 0 0 2px rgba(25, 160, 108, .14); margin-left: 3px; }
.quote-head, .contracts button { display: grid; grid-template-columns: minmax(0, 1fr) 64px 57px 54px; gap: 5px; align-items: center; }
.quote-head { padding: 8px 12px; background: #f3f6f9; color: #8692a3; font-size: 11px; }
.quote-head span:not(:first-child) { text-align: right; }
.quote-head .sortable { cursor: pointer; user-select: none; color: #1d3557; white-space: nowrap; }
.quote-head .sortable:hover { color: #c78a2a; }
.quote-head .sortable.desc.sort-signal { color: #d84343; }
.quote-head .sortable.asc.sort-signal { color: #19a06c; }
.list-empty { padding: 24px 12px; text-align: center; color: #94a0b2; font-size: 12px; }
.contracts button { width: 100%; border: 0; border-bottom: 1px solid #edf0f4; background: #fff; padding: 9px 12px; text-align: right; cursor: pointer; }
.contracts button:hover, .contracts button.selected { background: #f6f9fc; }
.contracts button.selected { box-shadow: inset 3px 0 #c78a2a; }
.contract-main { text-align: left; overflow: hidden; display: block; }
.contracts b, .contracts small { display: block; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.contracts b { font-size: 12px; color: #2d3b50; }
.contracts small { margin-top: 3px; color: #909bad; font-size: 10px; }
.daily-tag { display: inline-block; margin-left: 4px; padding: 0 4px; border-radius: 2px; font-size: 10px; line-height: 15px; vertical-align: baseline; }
.daily-tag.red { color: #d84343; background: #fdecec; }
.daily-tag.green { color: #19a06c; background: #e8f7f0; }
.delivery-tag { display: inline-block; margin-top: 2px; padding: 0 4px; border-radius: 2px; color: #19a06c; background: #e8f7f0; font-size: 10px; line-height: 15px; font-style: normal; }
.selected .delivery-selected { padding: 2px 6px; border-radius: 3px; background: #e8f7f0; color: #19a06c; font-size: 11px; font-style: normal; }
.contracts strong, .contracts i { font-size: 12px; font-style: normal; }
.signal-cell { display: inline-flex; align-items: center; justify-content: flex-end; gap: 4px; font-size: 12px; font-weight: 700; }
.signal-cell b.red { color: #d84343; }
.signal-cell b.green { color: #19a06c; }
.signal-cell .msg-dot.green { margin-left: 0; }
.signal-cell .signal-none { color: #b5bfcc; font-weight: 400; }
.charts { display: grid; grid-template-rows: auto minmax(0, 1fr) minmax(0, 2fr); gap: 12px; min-width: 0; min-height: 0; overflow: hidden; }
.selected { display: flex; align-items: baseline; gap: 10px; padding: 0 3px; }
.selected b { font-size: 16px; }
.selected span { color: #8490a3; font-size: 12px; }
.selected strong { margin-left: auto; font-size: 17px; }
.intraday, .periods article { display: grid; grid-template-rows: 38px minmax(0, 1fr); min-height: 0; overflow: hidden; }
h2 { display: flex; align-items: center; margin: 0; padding: 0 12px; border-bottom: 1px solid #e7ebf0; color: #1d3557; font-size: 13px; }
h2 small { margin-left: auto; color: #8c98a8; font-weight: 400; font-size: 11px; }
.periods { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 12px; min-height: 0; overflow: hidden; }
.rise { color: #d84343 !important; }
.fall { color: #19a06c !important; }
.flat { color: #738096 !important; }
@media (max-width: 1280px) {
  .body { grid-template-columns: 260px minmax(0, 1fr); gap: 8px; padding: 8px; }
  .periods { gap: 8px; }
}
</style>

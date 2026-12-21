<template>
  <main class="dashboard" v-loading="loading">
    <header><div><b>期货多周期行情</b><small>FUTURES MULTI-TIMEFRAME WORKSTATION</small></div><span>{{ updatedAt || '正在连接行情' }}</span><button @click="loadQuotes">刷新行情</button><button class="return" @click="router.push('/index')">返回系统</button></header>
    <section class="body">
      <aside class="contracts"><div class="side-title">国内主力合约 <em>{{ quotes.length }}</em></div><div class="quote-head"><span>品种 / 合约</span><span>最新</span><span>涨跌</span></div><button v-for="quote in quotes" :key="quote.contractCode" :class="{ selected: selectedCode === quote.contractCode }" @click="selectedCode = quote.contractCode"><span><b>{{ quote.contractName || quote.contractCode }}</b><small>{{ quote.contractCode }}</small></span><strong>{{ price(quote.lastPx) }}</strong><i :class="trend(quote.pxChangeRate)">{{ percent(quote.pxChangeRate) }}</i></button></aside>
      <section class="charts"><div class="selected"><b>{{ selected?.contractName || '选择合约' }}</b><span>{{ selected?.contractCode }}</span><strong :class="trend(selected?.pxChangeRate)">{{ price(selected?.lastPx) }}　{{ percent(selected?.pxChangeRate) }}</strong></div><article class="intraday"><h2>分时图 <small>实时行情</small></h2><FutureHqChart v-if="selectedCode" :contract-code="selectedCode" :contract-name="selected?.contractName" period="minute" /></article><div class="periods"><article v-for="item in periods" :key="item.value"><h2>{{ item.label }} <small>KDJ9 / KDJ90</small></h2><FutureHqChart v-if="selectedCode" :contract-code="selectedCode" :contract-name="selected?.contractName" :period="item.value" /></article></div></section>
    </section>
  </main>
</template>

<script setup name="FutureKlineDashboard">
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import FutureHqChart from '@/components/FutureHqChart.vue'
import { listFutureQuote } from '@/api/future/market'

const router = useRouter()
const quotes = ref([]), selectedCode = ref(''), loading = ref(false), updatedAt = ref('')
const periods = [{ label: '15 分钟', value: '15m' }, { label: '60 分钟', value: '60m' }, { label: '日线', value: '1d' }]
const selected = computed(() => quotes.value.find(item => item.contractCode === selectedCode.value))
const price = value => value === null || value === undefined ? '--' : Number(value).toFixed(2)
const percent = value => value === null || value === undefined ? '--' : `${Number(value) >= 0 ? '+' : ''}${Number(value).toFixed(2)}%`
const trend = value => Number(value) > 0 ? 'rise' : Number(value) < 0 ? 'fall' : 'flat'
async function loadQuotes() {
  loading.value = true
  try { const response = await listFutureQuote({ scope: 'domestic', pageNum: 1, pageSize: 100 }); quotes.value = response.rows || response.data?.rows || []; if (!quotes.value.some(item => item.contractCode === selectedCode.value)) selectedCode.value = quotes.value[0]?.contractCode || ''; updatedAt.value = new Date().toLocaleTimeString('zh-CN', { hour12: false }) } finally { loading.value = false }
}
let timer
onMounted(() => { loadQuotes(); timer = window.setInterval(loadQuotes, 30000) })
onBeforeUnmount(() => window.clearInterval(timer))
</script>

<style scoped>
.dashboard{min-width:1180px;min-height:100vh;background:#eef2f7;color:#27364d;font-family:"Microsoft YaHei",sans-serif}header{height:58px;display:flex;align-items:center;gap:16px;padding:0 20px;background:#152846;color:#fff}header div{display:flex;align-items:baseline;gap:10px}header b{font-size:17px;letter-spacing:.5px}header small{color:#a9b8ce;font-size:10px;letter-spacing:1px}header>span{margin-left:auto;color:#aebbd0;font-size:12px}header button{border:1px solid #647894;background:transparent;color:#eef3fb;padding:6px 10px;cursor:pointer;font-size:12px}.return{border-color:#c78a2a;color:#f0c36c}.body{display:grid;grid-template-columns:285px minmax(0,1fr);height:calc(100vh - 58px);gap:12px;padding:12px}.contracts,.intraday,.periods article{overflow:hidden;border:1px solid #d9e0e9;background:#fff;box-shadow:0 1px 4px #1d30420d}.contracts{overflow-y:auto}.side-title{padding:14px 13px 10px;color:#1d3557;font-size:14px;font-weight:700}.side-title em{font-style:normal;font-weight:400;color:#8490a3}.quote-head,.contracts button{display:grid;grid-template-columns:minmax(0,1fr) 64px 57px;gap:5px;align-items:center}.quote-head{padding:8px 12px;background:#f3f6f9;color:#8692a3;font-size:11px}.quote-head span:not(:first-child){text-align:right}.contracts button{width:100%;border:0;border-bottom:1px solid #edf0f4;background:#fff;padding:9px 12px;text-align:right;cursor:pointer}.contracts button:hover,.contracts button.selected{background:#f6f9fc}.contracts button.selected{box-shadow:inset 3px 0 #c78a2a}.contracts span{text-align:left;overflow:hidden}.contracts b,.contracts small{display:block;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}.contracts b{font-size:12px;color:#2d3b50}.contracts small{margin-top:2px;color:#909bad;font-size:10px}.contracts strong,.contracts i{font-size:12px;font-style:normal}.charts{display:grid;grid-template-rows:auto minmax(300px,1fr) minmax(280px,1fr);gap:12px;min-width:0}.selected{display:flex;align-items:baseline;gap:10px;padding:0 3px}.selected b{font-size:16px}.selected span{color:#8490a3;font-size:12px}.selected strong{margin-left:auto;font-size:17px}.intraday,.periods article{display:grid;grid-template-rows:38px minmax(0,1fr)}h2{display:flex;align-items:center;margin:0;padding:0 12px;border-bottom:1px solid #e7ebf0;color:#1d3557;font-size:13px}h2 small{margin-left:auto;color:#8c98a8;font-weight:400;font-size:11px}.periods{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px;min-height:0}.rise{color:#d84343!important}.fall{color:#19a06c!important}.flat{color:#738096!important}@media(max-width:1280px){.body{grid-template-columns:240px minmax(0,1fr)}.periods{gap:8px}.body{gap:8px;padding:8px}}
</style>

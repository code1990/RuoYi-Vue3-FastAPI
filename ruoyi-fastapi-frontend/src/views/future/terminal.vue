<template>
  <main class="terminal" v-loading="loading">
    <header class="terminal-header">
      <div class="brand"><span class="brand-mark">AI</span><div><strong>期货 AI 交易终端</strong><small>FUTURES INTELLIGENCE WORKSTATION</small></div></div>
      <nav class="module-nav" aria-label="终端功能">
        <button v-for="item in modules" :key="item.id" :class="{ active: activeModule === item.id }" @click="goTo(item.id)">{{ item.label }}</button>
      </nav>
      <div class="header-status"><i :class="{ offline: requestError }" />{{ requestError ? '行情暂不可用' : '行情连接正常' }}<time>{{ updatedAt }}</time></div>
      <button class="menu-return" @click="router.push('/index')">进入传统菜单</button>
    </header>

    <section class="terminal-body">
      <template v-if="activeModule === 'market'">
        <aside class="panel quote-panel">
          <div class="panel-title"><span>全市场行情</span><em>{{ domestic.length }} 个合约</em></div>
          <div class="quote-head"><span>品种 / 主力合约</span><span>最新价</span><span>涨跌幅</span></div>
          <button v-for="quote in sortedDomestic" :key="quote.contractCode" class="quote-row" :class="{ selected: selectedCode === quote.contractCode }" @click="selectedCode = quote.contractCode">
            <span><b>{{ quote.contractName || quote.contractCode }}</b><small>{{ quote.contractCode }}</small></span>
            <strong>{{ price(quote.lastPx) }}</strong>
            <em :class="trendClass(quote.pxChangeRate)">{{ percent(quote.pxChangeRate) }}</em>
          </button>
        </aside>

        <section class="main-column">
          <div class="warning-banner"><span>市场异动播报</span><b>{{ alertText }}</b><small>{{ selectedQuote?.marketDate || '等待行情' }} · 自动根据现有涨跌幅筛选</small></div>
          <div class="metric-grid">
            <article class="metric"><small>上涨 / 下跌</small><strong><i class="rise">{{ marketMood.rise }}</i> / <i class="fall">{{ marketMood.fall }}</i></strong><span>市场广度</span></article>
            <article class="metric"><small>平均涨跌幅</small><strong :class="trendClass(marketMood.average)">{{ percent(marketMood.average) }}</strong><span>基于当前合约快照</span></article>
            <article class="metric"><small>短线异动</small><strong :class="trendClass(selectedQuote?.min5Chgpct)">{{ percent(selectedQuote?.min5Chgpct) }}</strong><span>所选合约近 5 分钟</span></article>
            <article class="metric"><small>夜盘状态</small><strong>{{ selectedQuote?.nightSessionOpen ? '交易中' : '日盘 / 休市' }}</strong><span>{{ selectedQuote?.marketName || '—' }}</span></article>
          </div>
          <article class="panel selected-market">
            <div class="panel-title"><span>{{ selectedQuote?.contractName || '选择一个合约' }} <em>{{ selectedQuote?.contractCode }}</em></span><button class="refresh" @click="loadQuotes">刷新行情</button></div>
            <div class="price-line"><strong>{{ price(selectedQuote?.lastPx) }}</strong><span :class="trendClass(selectedQuote?.pxChangeRate)">{{ signed(selectedQuote?.pxChange) }}　{{ percent(selectedQuote?.pxChangeRate) }}</span></div>
            <div class="range"><span :style="{ width: rangePosition + '%' }" /><i :style="{ left: rangePosition + '%' }" /></div>
            <div class="price-labels"><span>低 {{ price(selectedQuote?.lowPx) }}</span><span>开 {{ price(selectedQuote?.openPx) }}</span><span>高 {{ price(selectedQuote?.highPx) }}</span></div>
            <div class="quote-details"><span>昨结 <b>{{ price(selectedQuote?.prevSettlement) }}</b></span><span>涨停 <b class="rise">{{ price(selectedQuote?.upPx) }}</b></span><span>跌停 <b class="fall">{{ price(selectedQuote?.downPx) }}</b></span><span>品种 <b>{{ selectedQuote?.productName || '—' }}</b></span></div>
          </article>
          <article class="panel ranking"><div class="panel-title"><span>强弱排名</span><em>按当前涨跌幅</em></div><div v-for="(quote, index) in leaders" :key="quote.contractCode" class="rank-row"><b>{{ index + 1 }}</b><span>{{ quote.contractName || quote.contractCode }}</span><i :class="trendClass(quote.pxChangeRate)">{{ percent(quote.pxChangeRate) }}</i><u><em :class="trendClass(quote.pxChangeRate)" :style="{ width: `${Math.min(100, Math.abs(Number(quote.pxChangeRate || 0)) / leaderMax * 100)}%` }" /></u></div></article>
        </section>

        <aside class="right-column">
          <article class="panel capital-panel"><div class="panel-title"><span>内外盘关联</span><em>实时快照</em></div><div v-if="relations.length"><div v-for="item in relations.slice(0, 5)" :key="item.linkId" class="relation-row"><span>{{ item.sourceContract || item.marketCode }}<b :class="trendClass(item.sourceChangeRate)">{{ percent(item.sourceChangeRate) }}</b></span><i>↔</i><span>{{ item.relatedContract || item.relatedMarketCode }}<b :class="trendClass(item.relatedChangeRate)">{{ percent(item.relatedChangeRate) }}</b></span></div></div><el-empty v-else :image-size="52" description="暂无关联配置" /></article>
          <article class="panel scanner"><div class="panel-title"><span>自动筛品种</span><em>涨跌异动候选</em></div><div v-for="quote in movers" :key="quote.contractCode" class="scan-row"><span><b>{{ quote.contractName || quote.contractCode }}</b><small>{{ quote.contractCode }}</small></span><strong :class="trendClass(quote.pxChangeRate)">{{ percent(quote.pxChangeRate) }}</strong><em>{{ Math.abs(Number(quote.pxChangeRate || 0)).toFixed(2) }} 分</em></div><p>突破形态、沉淀资金及多周期共振需接入对应历史行情后计算。</p></article>
          <article class="disclaimer">▶ 不构成投资建议。期货有风险，入市需谨慎。</article>
        </aside>
      </template>

      <section v-else class="module-page panel">
        <div class="module-hero"><span>{{ activeItem?.id }}</span><div><h1>{{ activeItem?.label }}</h1><p>{{ activeItem?.description }}</p></div><button class="refresh" @click="loadQuotes">刷新基础行情</button></div>
        <div class="module-layout">
          <article class="module-card"><h2>{{ activeItem?.source }}</h2><p>{{ activeItem?.ready ? '本终端已接入当前行情快照，可用于查看品种、涨跌幅和短线变化。' : '该页面已作为独立终端路由建立；在专用采集与计算任务接入前，不会显示推测结果。' }}</p><div class="module-stat"><b>{{ activeItem?.ready ? domestic.length : '待接入' }}</b><span>{{ activeItem?.ready ? '当前国内行情合约' : '专用数据计算状态' }}</span></div></article>
          <article class="module-card"><h2>{{ activeItem?.tableTitle || '当前行情候选' }}</h2><div v-for="quote in movers.slice(0, 6)" :key="quote.contractCode" class="scan-row"><span><b>{{ quote.contractName || quote.contractCode }}</b><small>{{ quote.contractCode }}</small></span><strong :class="trendClass(quote.pxChangeRate)">{{ percent(quote.pxChangeRate) }}</strong></div></article>
          <article class="module-card method"><h2>计算口径</h2><p>{{ activeItem?.method }}</p><small>数据期：{{ updatedAt }}。研究观察，不构成交易信号。</small></article>
        </div>
      </section>
    </section>
  </main>
</template>

<script setup name="FutureTerminal">
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { listFutureQuote } from '@/api/future/market'
import { listFutureRelations } from '@/api/future/relation'

const modules = [
  { id: 'market', label: '行情情报', description: '全市场行情、异动播报、价差与关联监控。', source: '实时行情快照', ready: true, method: '按当前行情接口的最新价、涨跌幅和近 5 分钟变化展示。' },
  { id: 'breakout', label: '突破形态', description: '识别横盘箱体与有效突破，按形态质量排序。', source: '日线 K 线与箱体识别任务', tableTitle: '突破候选行情', method: '需按近 60–120 根日线、回测次数、整理天数和量能计算。' },
  { id: 'capital', label: '沉淀资金', description: '横向比较品种资金流入、流出与板块分布。', source: '持仓、保证金与合约参数', tableTitle: '资金关注品种', method: '沉淀资金 = 持仓量 × 合约乘数 × 保证金比例 × 价格。' },
  { id: 'sentiment', label: '市场情绪', description: '市场广度、板块热力与强弱排名。', source: '全市场行情快照', tableTitle: '强弱品种排行', ready: true, method: '当前页面以涨跌家数和平均涨跌幅反映市场广度。' },
  { id: 'resonance', label: '短线共振', description: '15 / 30 / 60 分钟与日线的多周期方向一致性。', source: '多周期 K 线与共振计算任务', tableTitle: '共振观察品种', method: '四个周期方向一致为全共振；三同向一中性为准共振。' },
  { id: 'push', label: '手机推送', description: '信号门槛、冷却去重与移动端预警记录。', source: '信号表与消息网关', tableTitle: '待推送候选', method: '全共振且强度达门槛后，按品种和方向进行冷却去重。' },
  { id: 'spread', label: '内外盘价差', description: '汇率、进口成本和净差的自动折算。', source: '内外盘报价、汇率与成本参数', tableTitle: '价差观察品种', method: '净差 = 内盘价 −（外盘价 × 汇率 × 单位换算 + 税费 + 运费）。' },
  { id: 'overlay', label: 'K线叠加', description: '内外盘同图、双轴和比价曲线。', source: '内外盘历史 K 线', tableTitle: '叠加观察品种', method: '按交易日对齐两条序列，以双轴或归一化方式进行对比。' },
  { id: 'open-data', label: '量价仓', description: '成交量、持仓量与四象限多空主动标签。', source: '交易所成交量和持仓量', tableTitle: '量价异动品种', method: '按价格和持仓量的涨跌标记增仓上行、减仓上行等四象限。' },
  { id: 'seat', label: '席位洞察', description: '主力多空席位、净持仓与连续增减仓。', source: '交易所席位持仓排名', tableTitle: '席位关注品种', method: '按品种聚合同名席位，计算净持仓和连续同向变化。' },
  { id: 'agri', label: '农产品逻辑', description: '产业链、定价锚与基本面多空因素。', source: '产业链公开数据', tableTitle: '农产品行情', method: '以供给、需求、库存及成本变量形成可追溯的基础面结论。' },
  { id: 'option', label: '期权辅助', description: '末日轮、IV 异动与 Gamma 监控。', source: '期权链与希腊值', tableTitle: '标的行情观察', method: '筛选临近到期、高杠杆合约，并监控 IV 与 Gamma。' },
  { id: 'report', label: '研报中心', description: '每日自动归档盘后复盘与资金报告。', source: '各模块结构化结果', tableTitle: '当日市场摘要', method: '收盘后汇总行情、资金、席位和异动结果生成可下载报告。' },
  { id: 'backtest', label: '历史回测', description: '胜率、盈亏比、夏普和最大连亏验证。', source: '历史 K 线与策略信号', tableTitle: '回测标的候选', method: '仅用决策时点及之前的数据，并计入手续费和滑点。' },
  { id: 'ai', label: 'AI 问盘', description: '围绕终端数据和公开资料进行问答。', source: '结构化结果与可引用资料', tableTitle: '可引用行情上下文', method: '数据型回答必须引用已计算结果和明确的数据期。' },
  { id: 'news', label: '资讯中心', description: '按品种、关键词和重要性聚合资讯。', source: '授权公开资讯源', tableTitle: '行情关联品种', method: '依据关键词给资讯打品种标签并去重排序。' }
]
const route = useRoute(), router = useRouter()
const activeModule = computed(() => modules.some(item => item.id === route.params.module) ? route.params.module : 'market')
const domestic = ref([]), overseas = ref([]), relations = ref([]), selectedCode = ref(''), loading = ref(false), requestError = ref(false), updatedAt = ref('—')
const activeItem = computed(() => modules.find(item => item.id === activeModule.value))
const sortedDomestic = computed(() => [...domestic.value].sort((a, b) => Number(b.pxChangeRate || 0) - Number(a.pxChangeRate || 0)))
const selectedQuote = computed(() => domestic.value.find(item => item.contractCode === selectedCode.value) || sortedDomestic.value[0])
const marketMood = computed(() => { const values = domestic.value.map(item => Number(item.pxChangeRate || 0)); const rise = values.filter(value => value > 0).length; const fall = values.filter(value => value < 0).length; return { rise, fall, average: values.length ? values.reduce((sum, value) => sum + value, 0) / values.length : 0 } })
const movers = computed(() => [...domestic.value].sort((a, b) => Math.abs(Number(b.pxChangeRate || 0)) - Math.abs(Number(a.pxChangeRate || 0))).slice(0, 6))
const leaders = computed(() => sortedDomestic.value.slice(0, 7))
const leaderMax = computed(() => Math.max(0.1, ...leaders.value.map(item => Math.abs(Number(item.pxChangeRate || 0)))))
const rangePosition = computed(() => { const q = selectedQuote.value; const low = Number(q?.lowPx), high = Number(q?.highPx), last = Number(q?.lastPx); return Number.isFinite(low) && high > low && Number.isFinite(last) ? Math.max(0, Math.min(100, (last - low) / (high - low) * 100)) : 50 })
const alertText = computed(() => { const q = movers.value[0]; return q ? `${q.contractName || q.contractCode} ${percent(q.pxChangeRate)}，当前全市场波动较显著` : '等待最新行情快照' })
function price(value) { return value === null || value === undefined || value === '' ? '—' : Number(value).toLocaleString('zh-CN', { maximumFractionDigits: 2 }) }
function percent(value) { return value === null || value === undefined ? '—' : `${Number(value) > 0 ? '+' : ''}${Number(value).toFixed(2)}%` }
function signed(value) { return value === null || value === undefined ? '—' : `${Number(value) > 0 ? '+' : ''}${price(value)}` }
function trendClass(value) { return Number(value) > 0 ? 'rise' : Number(value) < 0 ? 'fall' : 'flat' }
function goTo(module) { router.push(module === 'market' ? '/future-terminal' : `/future-terminal/${module}`) }
function updateTime() { updatedAt.value = new Intl.DateTimeFormat('zh-CN', { hour: '2-digit', minute: '2-digit', second: '2-digit', hour12: false }).format(new Date()) }
async function loadQuotes() { loading.value = true; requestError.value = false; try { const [domesticResponse, overseasResponse] = await Promise.all([listFutureQuote({ scope: 'domestic', pageNum: 1, pageSize: 100 }), listFutureQuote({ scope: 'overseas', pageNum: 1, pageSize: 100 })]); domestic.value = domesticResponse.data?.rows || []; overseas.value = overseasResponse.data?.rows || []; relations.value = (await listFutureRelations().catch(() => ({ data: [] }))).data || []; if (!domestic.value.some(item => item.contractCode === selectedCode.value)) selectedCode.value = domestic.value[0]?.contractCode || ''; updateTime() } catch { requestError.value = true } finally { loading.value = false } }
let timer
onMounted(() => { loadQuotes(); timer = window.setInterval(loadQuotes, 30000) })
onBeforeUnmount(() => window.clearInterval(timer))
watch(() => route.params.module, module => { if (module && !modules.some(item => item.id === module)) router.replace('/future-terminal') })
</script>

<style scoped>
.terminal{min-height:100vh;background:#edf1f5;color:#273244;font-family:"Microsoft YaHei",sans-serif}.terminal-header{height:64px;display:flex;align-items:center;gap:24px;padding:0 24px;background:#1b2a4a;color:#fff;box-shadow:0 2px 12px #0a142a33}.brand{display:flex;align-items:center;gap:10px;min-width:245px}.brand-mark{display:grid;place-items:center;width:33px;height:33px;border:1px solid #c8861a;color:#e5b459;font:bold 13px Georgia}.brand strong{display:block;font-size:17px;letter-spacing:1px}.brand small{display:block;margin-top:2px;font-size:8px;letter-spacing:1.1px;color:#aeb9cd}.module-nav{display:flex;flex:1;align-items:center;gap:2px;overflow-x:auto;scrollbar-width:none}.module-nav button{flex:0 0 auto;border:1px solid transparent;background:transparent;color:#c8d0dd;padding:7px 8px;font-size:12px;cursor:pointer}.module-nav button:hover,.module-nav button.active{border-color:#c8861a;color:#f0c46f;background:#ffffff0d}.header-status{display:grid;grid-template-columns:auto auto;gap:1px 7px;align-items:center;min-width:120px;font-size:11px;color:#bdc8da}.header-status i{width:7px;height:7px;border-radius:50%;background:#2fa84f}.header-status i.offline{background:#e23b3b}.header-status time{grid-column:2;color:#8090aa}.menu-return{flex:0 0 auto;border:1px solid #8492aa;background:transparent;color:#e6ecf4;padding:6px 9px;font-size:11px;cursor:pointer}.menu-return:hover{border-color:#c8861a;color:#f0c46f}.terminal-body{display:grid;grid-template-columns:290px minmax(450px,1fr) 330px;gap:14px;padding:14px;min-height:calc(100vh - 64px)}.panel{border:1px solid #dce2e9;border-radius:8px;background:#fff;box-shadow:0 2px 8px #26384b0d}.panel-title{display:flex;justify-content:space-between;align-items:center;padding:13px 15px;border-bottom:1px solid #e8edf2;font-weight:700;font-size:14px;color:#1b2a4a}.panel-title em{font-style:normal;font-size:11px;font-weight:400;color:#7d8797}.quote-panel{overflow:hidden}.quote-head,.quote-row{display:grid;grid-template-columns:1fr 70px 62px;gap:6px;align-items:center}.quote-head{padding:9px 12px;background:#f5f7fa;color:#7d8797;font-size:11px}.quote-row{width:100%;padding:9px 12px;border:0;border-bottom:1px solid #f0f2f5;background:#fff;text-align:right;cursor:pointer;font-size:12px}.quote-row:hover,.quote-row.selected{background:#f8fafc}.quote-row.selected{box-shadow:inset 3px 0 #c8861a}.quote-row span{text-align:left;overflow:hidden}.quote-row b,.quote-row small{display:block;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}.quote-row b{font-weight:600;color:#303b4d}.quote-row small{margin-top:2px;color:#8a95a5;font-size:10px}.quote-row strong{font-size:12px}.quote-row em{font-style:normal;font-weight:600}.main-column,.right-column{display:flex;flex-direction:column;gap:14px;min-width:0}.warning-banner{display:grid;grid-template-columns:auto 1fr auto;gap:12px;align-items:center;padding:11px 14px;border:1px solid #efb5b5;border-radius:8px;background:#fce8e8;font-size:12px}.warning-banner span{padding:4px 7px;background:#e23b3b;color:#fff;font-weight:700}.warning-banner b{font-size:13px}.warning-banner small{color:#986464}.metric-grid{display:grid;grid-template-columns:repeat(4,1fr);gap:10px}.metric{padding:13px 15px;border:1px solid #dce2e9;border-radius:8px;background:#fff}.metric small,.metric span{display:block;color:#7e8999;font-size:11px}.metric strong{display:block;margin:7px 0 4px;font-size:18px;color:#24334d}.metric i{font-style:normal}.selected-market{padding-bottom:14px}.selected-market .panel-title{margin-bottom:14px}.refresh{border:1px solid #c8861a;background:#fff;color:#9d6510;border-radius:3px;padding:5px 10px;font-size:11px;cursor:pointer}.price-line{display:flex;align-items:baseline;gap:15px;padding:0 18px}.price-line strong{font-size:28px;letter-spacing:.5px}.price-line span{font-weight:700;font-size:14px}.range{position:relative;height:7px;margin:20px 18px 8px;background:linear-gradient(90deg,#2fa84f,#f1d578,#e23b3b);border-radius:10px}.range span{display:block;height:100%;background:#fff4}.range i{position:absolute;top:-4px;width:14px;height:14px;border:2px solid #1b2a4a;border-radius:50%;background:#fff;transform:translateX(-50%)}.price-labels,.quote-details{display:flex;justify-content:space-between;padding:0 18px;color:#7e8999;font-size:11px}.quote-details{margin-top:18px;padding-top:12px;border-top:1px solid #edf0f4}.quote-details b{display:block;margin-top:4px;color:#394457;font-size:13px}.ranking{padding-bottom:7px}.rank-row{display:grid;grid-template-columns:22px 76px 54px 1fr;gap:8px;align-items:center;padding:8px 15px;font-size:12px}.rank-row>b{color:#9aa4b1}.rank-row i{font-style:normal;text-align:right;font-weight:700}.rank-row u{height:6px;background:#edf0f4;text-decoration:none}.rank-row u em{display:block;height:100%;min-width:2px}.rank-row u .rise{background:#e23b3b}.rank-row u .fall{background:#2fa84f}.rise{color:#e23b3b!important}.fall{color:#2fa84f!important}.flat{color:#7c8796!important}.capital-panel,.scanner{overflow:hidden}.relation-row{display:grid;grid-template-columns:1fr 16px 1fr;gap:3px;align-items:center;padding:10px 14px;border-bottom:1px solid #f0f2f5;font-size:11px}.relation-row span{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}.relation-row b{display:block;margin-top:3px}.relation-row i{text-align:center;font-style:normal;color:#c8861a}.scan-row{display:grid;grid-template-columns:1fr auto auto;gap:8px;align-items:center;padding:10px 14px;border-bottom:1px solid #f0f2f5;font-size:12px}.scan-row b,.scan-row small{display:block}.scan-row small{margin-top:2px;color:#939dab;font-size:10px}.scan-row em{padding:2px 4px;border-radius:2px;background:#f5f7fa;color:#798493;font-style:normal;font-size:10px}.scanner p{margin:0;padding:12px 14px;color:#7e8999;line-height:1.65;font-size:11px}.disclaimer{margin-top:auto;padding:12px 14px;border-radius:6px;background:#1b2a4a;color:#e6ecf4;font-size:11px}.module-page{grid-column:1/-1;padding:0;overflow:hidden}.module-hero{display:flex;align-items:center;gap:16px;padding:24px;background:#1b2a4a;color:#fff}.module-hero>span{display:grid;place-items:center;min-width:48px;height:48px;border:1px solid #c8861a;color:#e6b75b;font:bold 13px Georgia}.module-hero h1{margin:0;font-size:20px}.module-hero p{margin:7px 0 0;color:#b8c3d6;font-size:13px}.module-hero .refresh{margin-left:auto}.module-layout{display:grid;grid-template-columns:repeat(3,1fr);gap:16px;padding:18px}.module-card{min-height:210px;padding:18px;border:1px solid #e1e6ec;border-radius:6px;background:#fff}.module-card h2{margin:0 0 14px;font-size:15px;color:#1b2a4a}.module-card p{color:#657184;line-height:1.75;font-size:13px}.module-stat{margin-top:28px}.module-stat b,.module-stat span{display:block}.module-stat b{font-size:24px;color:#c8861a}.module-stat span,.module-card small{margin-top:4px;color:#8792a2;font-size:11px}.method{background:#f8fafc}@media (max-width:1320px){.terminal-header{gap:12px;padding:0 14px}.brand{min-width:205px}.terminal-body{grid-template-columns:240px minmax(400px,1fr) 285px}.metric-grid{grid-template-columns:repeat(2,1fr)}}@media (max-width:980px){.terminal-header{height:auto;min-height:64px;flex-wrap:wrap;padding:10px}.module-nav{order:3;flex-basis:100%}.terminal-body{grid-template-columns:1fr}.right-column{display:grid;grid-template-columns:1fr 1fr}.disclaimer{margin-top:0}.module-layout{grid-template-columns:1fr}.module-hero{align-items:flex-start}.module-hero .refresh{display:none}}@media (max-width:620px){.brand{min-width:auto}.header-status{margin-left:auto}.quote-panel{max-height:360px;overflow:auto}.right-column,.metric-grid{grid-template-columns:1fr}.warning-banner{grid-template-columns:1fr}.warning-banner small{display:none}.terminal-body{padding:8px}.module-hero{padding:18px}.module-hero h1{font-size:17px}}
</style>

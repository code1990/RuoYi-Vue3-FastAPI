import { createWebHistory, createRouter } from 'vue-router'
/* Layout */
import Layout from '@/layout'

export const constantRoutes = [
  {
    path: '/future-kline-dashboard',
    component: () => import('@/views/future/kline-dashboard.vue'),
    name: 'FutureKlineDashboard',
    meta: { title: '期货多周期行情' }
  },
  {
    path: '/future-terminal/:module?',
    component: () => import('@/views/future/terminal.vue'),
    name: 'FutureTerminal',
    meta: { title: '期货 AI 交易终端' }
  },
  {
    path: '/redirect',
    component: Layout,
    hidden: true,
    children: [
      {
        path: '/redirect/:path(.*)',
        component: () => import('@/views/redirect/index.vue')
      }
    ]
  },
  {
    path: '/login',
    component: () => import('@/views/login'),
    hidden: true
  },
  {
    path: '/register',
    component: () => import('@/views/register'),
    hidden: true
  },
  {
    path: '/401',
    component: () => import('@/views/error/401'),
    hidden: true
  },
  {
    path: '/main',
    component: Layout,
    hidden: true,
    children: [
      {
        path: '',
        component: () => import('@/views/stock/main.vue'),
        name: 'StockNightSuperMain',
        meta: { title: 'Stock Cards', breadcrumb: false }
      }
    ]
  },
  {
    path: '/chart',
    component: Layout,
    hidden: true,
    children: [
      {
        path: '',
        component: () => import('@/views/chart/index.vue'),
        name: 'ChartPage',
        meta: { title: 'Chart', breadcrumb: false }
      }
    ]
  },
  {
    path: '/project-research/function-combination/chart',
    component: Layout,
    hidden: true,
    children: [{ path: '', component: () => import('@/views/project-research/combination/chart.vue'), name: 'FunctionCombinationChart', meta: { title: '综合图表', activeMenu: '/project-research/function-combination' } }]
  },
  {
    path: '/feizhu/keyword-topics',
    component: Layout,
    hidden: true,
    children: [
      {
        path: '',
        component: () => import('@/views/feizhu/keyword-topics.vue'),
        name: 'FeizhuKeywordTopics',
        meta: { title: '关键词主题词', activeMenu: '/file-detail' }
      }
    ]
  },
  {
    path: '/feizhu/resource-search',
    component: Layout,
    children: [
      {
        path: '',
        component: () => import('@/views/feizhu/resource-search.vue'),
        name: 'FeizhuResourceSearch',
        meta: { title: '网盘资源搜索', activeMenu: '/file-detail' }
      }
    ]
  },
  {
    path: '/feizhu/resource-detail',
    component: Layout,
    hidden: true,
    children: [
      {
        path: '',
        component: () => import('@/views/feizhu/resource-detail.vue'),
        name: 'FeizhuResourceDetail',
        meta: { title: '资源详情', activeMenu: '/file-detail' }
      }
    ]
  },
  {
    path: '/chat',
    component: Layout,
    children: [
      {
        path: '',
        component: () => import('@/views/codex/chat/index.vue'),
        name: 'CodexChat',
        meta: { title: 'Codex Chat', icon: 'monitor' }
      }
    ]
  },
  {
    path: '/conversations',
    component: Layout,
    children: [
      {
        path: '',
        component: () => import('@/views/codex/conversations/index.vue'),
        name: 'CodexConversations',
        meta: { title: 'Codex Conversations', icon: 'monitor' }
      },
      {
        path: ':conversationId',
        component: () => import('@/views/codex/conversations/detail.vue'),
        name: 'CodexConversationDetail',
        hidden: true,
        meta: { title: 'Conversation Detail', activeMenu: '/conversations' }
      }
    ]
  },
  {
    path: '/codex',
    redirect: '/chat',
    hidden: true
  },
  {
    path: '/codex/chat',
    redirect: '/chat',
    hidden: true
  },
  {
    path: '/codex/conversations',
    redirect: '/conversations',
    hidden: true
  },
  {
    path: '/codex/conversations/:conversationId',
    redirect: to => `/conversations/${to.params.conversationId}`,
    hidden: true
  },
  {
    path: '/stock',
    component: Layout,
    redirect: '/stock/night-super',
    children: [
      {
        path: 'night-super',
        component: () => import('@/views/stock/nightSuper.vue'),
        name: 'StockNightSuper',
        meta: { title: 'Night Super', icon: 'chart' }
      }
    ]
  },
  {
    path: '',
    component: Layout,
    redirect: '/index',
    children: [
      {
        path: '/index',
        component: () => import('@/views/dashboard/index'),
        name: 'Index',
        meta: { title: 'Home', icon: 'dashboard', affix: true }
      }
    ]
  },
  {
    path: '/user',
    component: Layout,
    hidden: true,
    redirect: 'noredirect',
    children: [
      {
        path: 'profile/:activeTab?',
        component: () => import('@/views/system/user/profile/index'),
        name: 'Profile',
        meta: { title: 'Profile', icon: 'user' }
      }
    ]
  },
  {
    path: '/:pathMatch(.*)*',
    component: () => import('@/views/error/404'),
    hidden: true
  }
]

export const dynamicRoutes = [
  {
    path: '/autotest/task/execution-detail',
    component: Layout,
    hidden: true,
    permissions: ['autotest:task:list'],
    children: [
      {
        path: '',
        component: () => import('@/views/automation-test/task/executionDetail.vue'),
        name: 'AutoTestTaskExecutionDetail',
        meta: { title: '执行详情', activeMenu: '/project-implementation/automation-test/task' }
      }
    ]
  },
  {
    path: '/autotest/task/history',
    component: Layout,
    hidden: true,
    permissions: ['autotest:task:list'],
    children: [
      {
        path: '',
        component: () => import('@/views/automation-test/task/history.vue'),
        name: 'AutoTestTaskHistory',
        meta: { title: '历史统计', activeMenu: '/project-implementation/automation-test/task' }
      }
    ]
  },
  {
    path: '/autotest/task/monitor',
    component: Layout,
    hidden: true,
    permissions: ['autotest:task:list'],
    children: [
      {
        path: '',
        component: () => import('@/views/automation-test/task/monitor.vue'),
        name: 'AutoTestTaskMonitor',
        meta: { title: '任务执行监控', activeMenu: '/project-implementation/automation-test/task' }
      }
    ]
  },
  {
    path: '/project-research/requirement-detail',
    component: Layout,
    hidden: true,
    permissions: ['research:requirement:list'],
    children: [{ path: ':requirementId(new|\\d+)', component: () => import('@/views/project-research/requirement/detail.vue'), name: 'ResearchRequirementDetail', meta: { title: '需求详情', activeMenu: '/project-research/requirement' } }]
  },
  {
    path: '/exam/card-detail',
    component: Layout,
    hidden: true,
    permissions: ['exam:card:list'],
    children: [
      {
        path: ':cardId(\\d+)',
        component: () => import('@/views/exam/card-detail.vue'),
        name: 'ExamCardDetail',
        meta: { title: '题库详情', activeMenu: '/exam/java-cards' }
      }
    ]
  },
  {
    path: '/system/user-auth',
    component: Layout,
    hidden: true,
    permissions: ['system:user:edit'],
    children: [
      {
        path: 'role/:userId(\\d+)',
        component: () => import('@/views/system/user/authRole'),
        name: 'AuthRole',
        meta: { title: 'Auth Role', activeMenu: '/system/user' }
      }
    ]
  },
  {
    path: '/system/role-auth',
    component: Layout,
    hidden: true,
    permissions: ['system:role:edit'],
    children: [
      {
        path: 'user/:roleId(\\d+)',
        component: () => import('@/views/system/role/authUser'),
        name: 'AuthUser',
        meta: { title: 'Auth User', activeMenu: '/system/role' }
      }
    ]
  },
  {
    path: '/system/dict-data',
    component: Layout,
    hidden: true,
    permissions: ['system:dict:list'],
    children: [
      {
        path: 'index/:dictId(\\d+)',
        component: () => import('@/views/system/dict/data'),
        name: 'Data',
        meta: { title: 'Dict Data', activeMenu: '/system/dict' }
      }
    ]
  },
  {
    path: '/monitor/job-log',
    component: Layout,
    hidden: true,
    permissions: ['monitor:job:list'],
    children: [
      {
        path: 'index/:jobId(\\d+)',
        component: () => import('@/views/monitor/job/log'),
        name: 'JobLog',
        meta: { title: 'Job Log', activeMenu: '/monitor/job' }
      }
    ]
  },
  {
    path: '/tool/gen-edit',
    component: Layout,
    hidden: true,
    permissions: ['tool:gen:edit'],
    children: [
      {
        path: 'index/:tableId(\\d+)',
        component: () => import('@/views/tool/gen/editTable'),
        name: 'GenEdit',
        meta: { title: 'Gen Edit', activeMenu: '/tool/gen' }
      }
    ]
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes: constantRoutes,
  scrollBehavior(to, from, savedPosition) {
    if (savedPosition) {
      return savedPosition
    }
    return { top: 0 }
  },
})

export default router

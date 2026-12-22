import request from '@/utils/request'

export const listAutoTestFunctions = query => request({ url: '/autotest/function/list', method: 'get', params: query })
export const listAutoTestScenarios = query => request({ url: '/autotest/scenario/list', method: 'get', params: query })
export const listAutoTestCases = query => request({ url: '/autotest/case/list', method: 'get', params: query })
export const listAutoTestTasks = query => request({ url: '/autotest/task/list', method: 'get', params: query })
export const listAutoTestConfigs = query => request({ url: '/autotest/config/list', method: 'get', params: query })
export const listAutoTestVariables = query => request({ url: '/autotest/variable/list', method: 'get', params: query })
export const listAutoTestParams = query => request({ url: '/autotest/param/list', method: 'get', params: query })

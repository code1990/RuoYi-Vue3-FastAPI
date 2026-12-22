import request from '@/utils/request'

export const listTasks = query => request({ url: '/autotest/task/list', method: 'get', params: query })
export const getTask = taskId => request({ url: '/autotest/task/' + taskId, method: 'get' })
export const addTask = data => request({ url: '/autotest/task', method: 'post', data })
export const updateTask = data => request({ url: '/autotest/task', method: 'put', data })
export const delTasks = ids => request({ url: '/autotest/task/' + ids, method: 'delete' })
export const resetTasks = ids => request({ url: '/autotest/task/reset', method: 'post', data: { ids } })
export const copyTask = taskId => request({ url: `/autotest/task/${taskId}/copy`, method: 'post' })
export const executeTask = (taskId, data) => request({ url: `/autotest/task/${taskId}/execute`, method: 'post', data })
export const updateTaskStatus = (taskId, taskStatus) =>
  request({ url: `/autotest/task/${taskId}/status`, method: 'post', data: { taskStatus } })
export const listTaskRecords = taskId => request({ url: '/autotest/task/records', method: 'get', params: { taskId } })
export const listExecSets = query => request({ url: '/autotest/task/exec-set/list', method: 'get', params: query })

export const getMonitorOverview = params => request({ url: '/autotest/task/monitor/overview', method: 'get', params })
export const getMonitorEfficiency = recordId => request({ url: '/autotest/task/monitor/efficiency', method: 'get', params: { recordId } })
export const getMonitorResultDistribution = recordId => request({ url: '/autotest/task/monitor/result-distribution', method: 'get', params: { recordId } })
export const getMonitorAgentResources = params => request({ url: '/autotest/task/monitor/agent-resources', method: 'get', params })
export const getMonitorSetDistribution = recordId => request({ url: '/autotest/task/monitor/set-distribution', method: 'get', params: { recordId } })
export const getMonitorAlarms = recordId => request({ url: '/autotest/task/monitor/alarms', method: 'get', params: { recordId } })
export const getMonitorCaseResults = params => request({ url: '/autotest/task/monitor/case-results', method: 'get', params })
export const getMonitorLogs = recordId => request({ url: '/autotest/task/monitor/logs', method: 'get', params: { recordId } })

export const getExecutionDetail = recordId => request({ url: '/autotest/task/execution/detail', method: 'get', params: { recordId } })
export const getExecutionCaseList = query => request({ url: '/autotest/task/execution/caseList', method: 'get', params: query })
export const getExecutionCaseSteps = params => request({ url: '/autotest/task/execution/caseSteps', method: 'get', params })
export const getExecutionStepLog = stepId => request({ url: '/autotest/task/execution/stepLog', method: 'get', params: { stepId } })
export const getExecutionConfig = recordId => request({ url: '/autotest/task/execution/config', method: 'get', params: { recordId } })
export const rerunExecution = recordId => request({ url: '/autotest/task/execution/rerun', method: 'post', data: { recordId } })
export const updateExecutionStatus = (recordId, taskStatus) =>
  request({ url: '/autotest/task/execution/status', method: 'post', data: { recordId, taskStatus } })
export const listHistoryStats = query => request({ url: '/autotest/task/history/list', method: 'get', params: query })
export const deleteHistoryRecords = recordIds => request({ url: '/autotest/task/history/delete', method: 'delete', data: { recordIds } })

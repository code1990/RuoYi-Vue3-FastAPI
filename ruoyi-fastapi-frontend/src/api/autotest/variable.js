import request from '@/utils/request'

export const listVariableTree = (projectId, name) =>
  request({ url: '/autotest/variable/tree', method: 'get', params: { ...(projectId ? { projectId } : {}), ...(name ? { name } : {}) } })
export const addVariableTree = data => request({ url: '/autotest/variable/tree', method: 'post', data })
export const updateVariableTree = data => request({ url: '/autotest/variable/tree', method: 'put', data })
export const delVariableTree = nodeId => request({ url: '/autotest/variable/tree/' + nodeId, method: 'delete' })
export const listVariables = query => request({ url: '/autotest/variable/list', method: 'get', params: query })
export const getVariable = varId => request({ url: '/autotest/variable/' + varId, method: 'get' })
export const addVariable = data => request({ url: '/autotest/variable', method: 'post', data })
export const updateVariable = data => request({ url: '/autotest/variable', method: 'put', data })
export const delVariables = ids => request({ url: '/autotest/variable/' + ids, method: 'delete' })

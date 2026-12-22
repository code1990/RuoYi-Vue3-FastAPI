import request from '@/utils/request'

export const listCaseTree = (projectId, name) =>
  request({ url: '/autotest/case/tree', method: 'get', params: { ...(projectId ? { projectId } : {}), ...(name ? { name } : {}) } })
export const addCaseTree = data => request({ url: '/autotest/case/tree', method: 'post', data })
export const updateCaseTree = data => request({ url: '/autotest/case/tree', method: 'put', data })
export const delCaseTree = nodeId => request({ url: '/autotest/case/tree/' + nodeId, method: 'delete' })

export const listCases = query => request({ url: '/autotest/case/list', method: 'get', params: query })
export const getCase = tcSid => request({ url: '/autotest/case/' + tcSid, method: 'get' })
export const addCase = data => request({ url: '/autotest/case', method: 'post', data })
export const updateCase = data => request({ url: '/autotest/case', method: 'put', data })
export const delCases = ids => request({ url: '/autotest/case/' + ids, method: 'delete' })
export const copyCase = tcSid => request({ url: `/autotest/case/${tcSid}/copy`, method: 'post' })
export const setCaseTags = data => request({ url: '/autotest/case/tags', method: 'post', data })
export const runCaseOrSet = data => request({ url: '/autotest/case/run', method: 'post', data })
export const listRunHistory = query => request({ url: '/autotest/case/run-history', method: 'get', params: query })

export const listTestSets = query => request({ url: '/autotest/testset/list', method: 'get', params: query })
export const getTestSet = setId => request({ url: '/autotest/testset/' + setId, method: 'get' })
export const addTestSet = data => request({ url: '/autotest/testset', method: 'post', data })
export const updateTestSet = data => request({ url: '/autotest/testset', method: 'put', data })
export const delTestSets = ids => request({ url: '/autotest/testset/' + ids, method: 'delete' })

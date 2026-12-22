import request from '@/utils/request'

export const listAutoTestFunctionTree = projectId =>
  request({ url: '/autotest/function/tree', method: 'get', params: projectId ? { projectId } : undefined })
export const listAutoTestFunctions = query => request({ url: '/autotest/function/list', method: 'get', params: query })
export const getAutoTestFunction = id => request({ url: '/autotest/function/' + id, method: 'get' })
export const addAutoTestFunction = data => request({ url: '/autotest/function', method: 'post', data })
export const updateAutoTestFunction = data => request({ url: '/autotest/function', method: 'put', data })
export const delAutoTestFunction = ids => request({ url: '/autotest/function/' + ids, method: 'delete' })
export const copyAutoTestFunction = id => request({ url: `/autotest/function/${id}/copy`, method: 'post' })
export const setAutoTestFunctionTags = data => request({ url: '/autotest/function/tags', method: 'post', data })
export const debugAutoTestFunction = data => request({ url: '/autotest/function/debug', method: 'post', data })
export const aiGenerateAutoTestFunction = data => request({ url: '/autotest/function/ai-generate', method: 'post', data })
export const generateAutoTestSmoke = () => request({ url: '/autotest/function/generate-smoke', method: 'post' })

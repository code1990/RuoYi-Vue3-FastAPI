import request from '@/utils/request'

export const listProjects = query => request({ url: '/autotest/project/list', method: 'get', params: query })
export const getProject = pSid => request({ url: '/autotest/project/' + pSid, method: 'get' })
export const addProject = data => request({ url: '/autotest/project', method: 'post', data })
export const updateProject = data => request({ url: '/autotest/project', method: 'put', data })
export const delProjects = ids => request({ url: '/autotest/project/' + ids, method: 'delete' })
export const listDevProjects = keyword => request({ url: '/autotest/project/devProjects', method: 'get', params: { keyword } })
export const listProjectUsers = () => request({ url: '/autotest/project/users', method: 'get' })

const hqChartUrl = '/hqchart/umychart.web.js'
let hqChartPromise = null

export function loadHqChart() {
  if (!hqChartPromise) {
    hqChartPromise = import.meta.env.DEV
      ? fetch(hqChartUrl)
          .then(response => {
            if (!response.ok) throw new Error('hqchart load failed: ' + response.status)
            return response.text()
          })
          .then(text => {
            const url = URL.createObjectURL(new Blob([text], { type: 'text/javascript' }))
            return import(/* @vite-ignore */ url).then(module => module.default)
          })
      : import(/* @vite-ignore */ hqChartUrl).then(module => module.default)
    hqChartPromise = hqChartPromise.catch(error => {
      hqChartPromise = null
      throw error
    })
  }
  return hqChartPromise
}

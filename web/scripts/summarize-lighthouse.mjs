import { readFileSync, writeFileSync } from 'node:fs'

const rows = ['ssr', 'csr'].map(mode => {
  const report = JSON.parse(readFileSync(`../docs/lighthouse-${mode}.json`, 'utf8'))
  return {
    mode, lighthouseVersion: report.lighthouseVersion, fetchTime: report.fetchTime,
    url: report.finalDisplayedUrl, formFactor: report.configSettings.formFactor,
    firstContentfulPaintMs: report.audits['first-contentful-paint'].numericValue,
    largestContentfulPaintMs: report.audits['largest-contentful-paint'].numericValue,
    totalBlockingTimeMs: report.audits['total-blocking-time'].numericValue,
    seo: report.categories.seo.score,
    runtimeError: report.runtimeError ?? null,
  }
})
writeFileSync('../docs/lighthouse-summary.json', JSON.stringify(rows, null, 2) + '\n')
console.log(rows)

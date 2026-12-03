const assert = require('node:assert/strict')
const fs = require('node:fs')
const vm = require('node:vm')

const source = fs.readFileSync('frontend/app.js', 'utf8')
const start = source.indexOf('function schedulePatientsSeen(')
const end = source.indexOf('\nfunction copyTextToClipboard(', start)
const heading = { textContent: '' }
const card = { textContent: '', innerHTML: '', classList: { remove() {} }, querySelector: () => heading }
let lookup = { result: [{ codes: { admin_district: 'E09000022' } }] }
const data = { date: '2026-06-30', councils: { E09000022: { name: 'Lambeth', adult: { seen: 103383, population: 265560 } } } }
const context = vm.createContext({
    patientsSeenEl: card, patientsSeenRequest: 1, patientsSeenTimer: null,
    setTimeout, clearTimeout, console, Date, encodeURIComponent,
    fetch: async () => ({ ok: true, json: async () => lookup }),
    fetchProcessed: async () => ({ json: async () => data }),
})
vm.runInContext(source.slice(start, end), context)

;(async () => {
    await context.showPatientsSeen(51.46, -0.12, 'E09000022', 1)
    assert.equal(heading.textContent, 'NHS dental attendance in Lambeth')
    assert.match(card.innerHTML, /38\.9%/)
    assert.doesNotMatch(card.innerHTML, /nearest postcode/)
    await context.showPatientsSeen(51.46, -0.12, null, 1)
    assert.match(card.innerHTML, /nearest postcode/)
    lookup = { result: null }
    await context.showPatientsSeen(51.46, -0.12, null, 1)
    assert.match(card.textContent, /unavailable/)
    card.textContent = 'newer result'
    await context.showPatientsSeen(51.46, -0.12, 'E09000022', 0)
    assert.equal(card.textContent, 'newer result')
})().catch((error) => { console.error(error); process.exitCode = 1 })

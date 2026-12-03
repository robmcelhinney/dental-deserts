const assert = require('node:assert/strict')
const fs = require('node:fs')
const vm = require('node:vm')

const source = fs.readFileSync('frontend/app.js', 'utf8')
const section = (start, end) => source.slice(source.indexOf(start), source.indexOf(end, source.indexOf(start)))
const heading = { textContent: '' }
const card = { textContent: '', innerHTML: '', classList: { remove() {} }, querySelector: () => heading }
let fetches = 0
const context = vm.createContext({
    patientsSeenEl: card, patientsSeenRequest: 1, patientsSeenDataPromise: null,
    console, Date,
    fetchProcessed: async (path) => {
        fetches++
        return { json: async () => JSON.parse(fs.readFileSync(`data/processed/${path}`, 'utf8')) }
    },
})
vm.runInContext(section('function pointInRing(', 'function centroidOfRing('), context)
vm.runInContext(section('function featureBoundsFromGeometry(', 'function boundsIntersect('), context)
vm.runInContext(section('function schedulePatientsSeen(', 'function copyTextToClipboard('), context)

;(async () => {
    await context.showPatientsSeen(51.46, -0.12, null, 1)
    assert.equal(heading.textContent, 'NHS dental attendance in Lambeth')
    assert.match(card.innerHTML, /38\.9%/)
    await context.showPatientsSeen(51.5, -0.13, null, 1)
    assert.equal(heading.textContent, 'NHS dental attendance in Westminster')
    await context.showPatientsSeen(55.95, -3.19, null, 1)
    assert.match(card.textContent, /unavailable/)
    assert.equal(fetches, 2, 'boundary and attendance files should each be loaded once')
    card.textContent = 'newer result'
    await context.showPatientsSeen(51.46, -0.12, null, 0)
    assert.equal(card.textContent, 'newer result')
})().catch((error) => { console.error(error); process.exitCode = 1 })

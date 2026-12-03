const assert = require('node:assert/strict')
const fs = require('node:fs')
const vm = require('node:vm')

const source = fs.readFileSync('frontend/app.js', 'utf8')
const section = (start, end) => source.slice(source.indexOf(start), source.indexOf(end, source.indexOf(start)))
const heading = { textContent: '' }
const card = { textContent: '', innerHTML: '', classList: { remove() {} }, querySelector: () => heading }
let fetches = 0
const context = vm.createContext({
    patientsSeenEl: card, patientsSeenRequest: 1, patientsSeenDataPromise: null, councilBoundariesPromise: null,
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
    await context.showPatientsSeen(51.46, -0.12, 'E09000022', 1)
    assert.equal(fetches, 1, 'postcode lookup should not load boundaries')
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
    let finish
    let applied = false
    const search = vm.createContext({
        searchRequest: 0, patientsSeenRequest: 0, searchMode: 'radius',
        patientsSeenEl: { classList: { add() {} } }, statusEl: {},
        markUserInteracted() {}, postcodeInput: { value: 'SW2 1RW' },
        normalizeQuery: (value) => value, normalizePostcode: (value) => value,
        isLikelyUkPostcode: () => true,
        geocodePostcode: () => new Promise((resolve) => { finish = resolve }),
        runSearchFromPoint: () => { applied = true },
    })
    vm.runInContext(section('async function runSearch()', 'function schedulePatientsSeen('), search)
    const pending = search.runSearch()
    search.searchMode = 'viewport'
    search.searchRequest++
    finish({ lat: 51.46, lon: -0.12 })
    await pending
    assert.equal(applied, false, 'a stale search must not change the map')
})().catch((error) => { console.error(error); process.exitCode = 1 })

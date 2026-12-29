/* No server API, credentials, or third-party runtime dependencies. */
let initialization;
let index, base;
const chunks = new Map(), pendingChunks = new Map(), sorted = new Map();
const fieldKinds = {reactant: 'reactants', product: 'products', surface: 'surfaces', facet: 'facets'};
const speciesLookup = {};
async function jsonFile(url, compressed = false) {
    const response = await fetch(url);
    if (!response.ok) throw new Error(`Data download failed (HTTP ${response.status}). Please try again.`);
    if (!compressed) return response.json();
    if (typeof DecompressionStream === 'undefined') throw new Error('Please use a current Chrome, Firefox, Edge or Safari browser.');
    return new Response(response.body.pipeThrough(new DecompressionStream('gzip'))).json();
}
function ready() {
    if (!initialization) initialization = (async () => {
        const manifest = await jsonFile(new URL('../manifest.json', self.location.href));
        base = new URL('../' + manifest.base, self.location.href);
        index = await jsonFile(new URL('index.json.gz', base), true);
        for (const kind of ['reactants', 'products']) {
            const lookup = new Map();
            for (const [name, positions] of index.suggestions[kind]) {
                const key = name.toLowerCase();
                if (!lookup.has(key)) lookup.set(key, new Set());
                for (const p of positions) lookup.get(key).add(p);
            }
            speciesLookup[kind] = lookup;
        }
    })().catch(error => { initialization = null; throw error; });
    return initialization;
}
function matching(params, ignore) {
    const tests = [];
    for (const field of Object.keys(fieldKinds)) {
        if (field === ignore || !params[field]?.trim()) continue;
        let value = params[field].trim().toLowerCase();
        if (field === 'reactant' || field === 'product') {
            value = value.replace(/\*/g, 'star');
            const positions = speciesLookup[fieldKinds[field]].get(value);
            if (!positions) return [];
            tests.push(p => positions.has(p));
        } else {
            const code = index.dictionaries[field].indexOf(value);
            if (code === -1) return [];
            tests.push(p => index.columns[field][p] === code);
        }
    }
    const positions = [];
    for (let p = 0; p < index.total; p++) if (tests.every(test => test(p))) positions.push(p);
    return positions;
}
function ordered(params) {
    const matches = matching(params);
    if (!params.sort_by) return matches;
    const key = params.sort_by, direction = params.sort_order === 'desc' ? -1 : 1;
    const column = index.columns[key];
    if (!column) throw new Error('Unknown sort field');
    const cacheKey = key + direction;
    if (!sorted.has(cacheKey)) {
        const positions = Array.from({length: index.total}, (_, p) => p);
        const missing = value => value === null || (Boolean(index.dictionaries[key]) && value === -1);
        positions.sort((a, b) => {
            const x = column[a], y = column[b];
            return (Number(missing(x)) - Number(missing(y))) ||
                (missing(x) ? a - b : direction * ((x > y) - (x < y)) || a - b);
        });
        if (sorted.size >= 3) sorted.delete(sorted.keys().next().value);
        sorted.set(cacheKey, positions);
    }
    const allowed = new Set(matches);
    return sorted.get(cacheKey).filter(p => allowed.has(p));
}
async function chunk(number) {
    if (chunks.has(number)) {
        const value = chunks.get(number);
        chunks.delete(number); chunks.set(number, value);
        return value;
    }
    if (!pendingChunks.has(number)) {
        pendingChunks.set(number, jsonFile(new URL(`${number}.json.gz`, base), true).then(rows => {
            if (chunks.size >= 64) chunks.delete(chunks.keys().next().value);
            chunks.set(number, rows);
            return rows;
        }).finally(() => pendingChunks.delete(number)));
    }
    return pendingChunks.get(number);
}
async function records(positions) {
    const numbers = [...new Set(positions.map(p => Math.floor(p / index.chunkSize)))];
    const loaded = new Map();
    let cursor = 0;
    await Promise.all(Array.from({length: Math.min(6, numbers.length)}, async () => {
        while (cursor < numbers.length) {
            const n = numbers[cursor++];
            loaded.set(n, await chunk(n));
        }
    }));
    return positions.map(p => loaded.get(Math.floor(p / index.chunkSize))[p % index.chunkSize]);
}
const exportFields = {
    id:'id', equation:'Equation', reaction_energy:'reactionEnergy', activation_energy:'activationEnergy',
    surface_composition:'surfaceComposition', facet:'facet', sites:'sites', coverages:'coverages',
    reactants:'reactants', products:'products', dft_code:'dftCode', dft_functional:'dftFunctional',
    username:'username', pub_id:'pubId', textsearch:'textsearch',
    data_origin:'dataOrigin', source_record_id:'sourceRecordId', derivation:'derivation', correction_note:'correctionNote'
};
const csvCell = value => {
    const text = value == null ? '' : String(value);
    return /[",\r\n]/.test(text) ? '"' + text.replace(/"/g, '""') + '"' : text;
};
self.onmessage = async ({data: {id, path, params}}) => {
    try {
        await ready();
        if (path.startsWith('/api/suggestions/')) {
            const kind = path.split('/').pop();
            const field = Object.keys(fieldKinds).find(key => fieldKinds[key] === kind);
            if (!field) throw new Error('Unknown suggestion field');
            const allowed = new Set(matching(params, field));
            let q = (params.q || '').trim().toLowerCase();
            if (field === 'reactant' || field === 'product') q = q.replace(/\*/g, 'star');
            const value = index.suggestions[kind].filter(([name, positions]) =>
                name.toLowerCase().includes(q) && positions.some(p => allowed.has(p))).slice(0, 50).map(([name]) => name);
            self.postMessage({id, value});
        } else if (path === '/api/search') {
            const positions = ordered(params), perPage = Number(params.per_page || 50);
            const totalPages = Math.ceil(positions.length / perPage);
            const page = Math.min(Math.max(1, Number(params.page || 1)), Math.max(1, totalPages));
            const reactions = await records(positions.slice((page - 1) * perPage, page * perPage));
            self.postMessage({id, value: {reactions, total: positions.length, total_pages: totalPages, page, per_page: perPage}});
        } else if (path === '/api/export/csv') {
            const positions = ordered(params), lines = new Array(positions.length);
            // Visit each source chunk once even when export order scatters rows.
            const groups = new Map();
            positions.forEach((p, order) => {
                const number = Math.floor(p / index.chunkSize);
                if (!groups.has(number)) groups.set(number, []);
                groups.get(number).push([p % index.chunkSize, order]);
            });
            const jobs = [...groups], parts = [Object.keys(exportFields).join(',') + '\r\n'];
            let cursor = 0, completed = 0;
            await Promise.all(Array.from({length: Math.min(6, jobs.length)}, async () => {
                while (cursor < jobs.length) {
                    const [number, entries] = jobs[cursor++], rows = await chunk(number);
                    for (const [offset, order] of entries) {
                        lines[order] = Object.values(exportFields).map(field => csvCell(rows[offset][field])).join(',') + '\r\n';
                    }
                    completed += entries.length;
                    self.postMessage({id, progress: Math.round(completed / positions.length * 100)});
                }
            }));
            for (let start = 0; start < lines.length; start += 1024) parts.push(lines.slice(start, start + 1024).join(''));
            const names = Object.keys(fieldKinds).filter(key => params[key]).map(key => `${key}_${params[key].slice(0, 20)}`);
            const filename = (names.join('_').normalize('NFKD').replace(/[^\w.-]/g, '') || 'reactions_export') + '.csv';
            self.postMessage({id, blob: new Blob(parts, {type: 'text/csv;charset=utf-8'}), filename});
        } else throw new Error('Unknown query');
    } catch (error) {
        self.postMessage({id, error: error.message});
    }
};

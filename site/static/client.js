/* Local API adapter: all queries run in a Worker, all network requests are static files. */
const queryWorker = new Worker(new URL('query-worker.js', document.currentScript.src));
const queryCalls = new Map();
let querySequence = 0;
queryWorker.onmessage = ({data}) => {
    const call = queryCalls.get(data.id);
    if (!call) return;
    if ('progress' in data) {
        const button = document.getElementById('exportButton');
        if (call.exporting && button) button.textContent = `Exporting ${data.progress}%...`;
        return;
    }
    queryCalls.delete(data.id);
    call.cleanup();
    if (data.error) call.reject(new Error(data.error));
    else call.resolve(data);
};
queryWorker.onerror = () => {
    for (const call of queryCalls.values()) {
        call.cleanup();
        call.reject(new Error('Query worker failed. Reload the page and try again.'));
    }
    queryCalls.clear();
};
async function staticRequest(path, {signal} = {}) {
    const url = new URL(path, location.origin);
    const id = ++querySequence;
    const result = await new Promise((resolve, reject) => {
        const abort = () => {
            queryCalls.delete(id);
            reject(new DOMException('Request aborted', 'AbortError'));
        };
        if (signal?.aborted) { abort(); return; }
        queryCalls.set(id, {resolve, reject, exporting: url.pathname.endsWith('/csv'),
            cleanup: () => signal?.removeEventListener('abort', abort)});
        signal?.addEventListener('abort', abort, {once: true});
        queryWorker.postMessage({id, path: url.pathname, params: Object.fromEntries(url.searchParams)});
    });
    if (result.blob) return new Response(result.blob, {headers: {
        'Content-Type': 'text/csv', 'Content-Disposition': `attachment; filename="${result.filename}"`}});
    return new Response(JSON.stringify(result.value), {headers: {'Content-Type': 'application/json'}});
}

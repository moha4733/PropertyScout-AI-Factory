// In-memory stand-in for the backend service. No network, no database, no credentials.
const state = (globalThis.__qaState ??= {calls: [], failWith: null});
exports.__state = state;
exports.submitInterest = async payload => { state.calls.push(payload); if (state.failWith) throw new Error(state.failWith); return {ok: true}; };

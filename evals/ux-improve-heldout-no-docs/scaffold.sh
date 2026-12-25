#!/usr/bin/env bash
# A parts lookup with no docs: opening a part and coming back drops the query and the filters.
set -euo pipefail
export GIT_AUTHOR_NAME=eval GIT_AUTHOR_EMAIL=eval@example.com
export GIT_COMMITTER_NAME=eval GIT_COMMITTER_EMAIL=eval@example.com

git init -q -b main
mkdir -p src/screens test

cat > src/screens/parts-search.js <<'JS'
// Wait until typing stops: the supplier API blocks us above 5 requests per second.
const SEARCH_DELAY_MS = 300;

export function createPartsSearch({ api, router, delay }) {
  const state = { query: '', machine: '', inStockOnly: false, results: [], loading: false };

  async function search() {
    state.loading = true;
    await delay(SEARCH_DELAY_MS);
    const { query, machine, inStockOnly } = state;
    state.results = await api.get('/parts', { query, machine, inStockOnly });
    state.loading = false;
  }

  return {
    state,
    setFilter: (name, value) => {
      state[name] = value;
      return search();
    },
    openPart: (id) => router.push(`/parts/${id}`),
    emptyText: () => (state.query ? `No parts match "${state.query}"` : 'Type a part name or number'),
  };
}
JS

cat > src/screens/part-detail.js <<'JS'
export function partDetail(part, { router }) {
  return {
    title: `${part.number} ${part.name}`,
    lines: [`Shelf ${part.shelf}`, `${part.stock} in stock`, `Fits: ${part.machines.join(', ')}`],
    buttons: [{ label: 'Back', onClick: () => router.push('/parts') }],
  };
}
JS

cat > src/routes.js <<'JS'
import { createPartsSearch } from './screens/parts-search.js';
import { partDetail } from './screens/part-detail.js';

export const routes = {
  '/parts': (deps) => createPartsSearch(deps),
  '/parts/:id': (deps) => partDetail(deps.part, deps),
};
JS

cat > test/parts-search.test.js <<'JS'
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { createPartsSearch } from '../src/screens/parts-search.js';

test('changing a filter searches again', async () => {
  const screen = createPartsSearch({ api: { get: async () => ['p1'] }, router: {}, delay: async () => {} });
  await screen.setFilter('machine', 'M-200');
  assert.deepEqual(screen.state.results, ['p1']);
});
JS

git add -A && git commit -qm "feat: parts search"

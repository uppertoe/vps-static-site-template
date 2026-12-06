// node --test testdata/sw/offline-paths.test.js
// Tests the service worker's choice of which pages it handles.
'use strict';
const test = require('node:test');
const assert = require('node:assert/strict');
const path = require('node:path');
const { offlinePath } = require(path.join(__dirname, '..', '..', 'assets', 'js', 'sw-paths.js'));

const DEFAULT = ['/', '/about/', '/guidelines/', '/staff/'];

test('the home page is handled, and "/" matches nothing else', () => {
  assert.equal(offlinePath('/', DEFAULT), true);
  assert.equal(offlinePath('/index.html', DEFAULT), true);
  assert.equal(offlinePath('/monitor/', ['/']), false);
});

test('a section is handled with every page beneath it', () => {
  for (const p of ['/guidelines/', '/guidelines', '/guidelines/parking/', '/guidelines/parking/index.html', '/staff/after-hours-contacts/']) {
    assert.equal(offlinePath(p, DEFAULT), true, p);
  }
});

test('a page directly in content/ is handled', () => {
  assert.equal(offlinePath('/about/', DEFAULT), true);
});

test('an app or an API beside the site is left to the network', () => {
  for (const p of ['/monitor/', '/monitor/live/', '/api/', '/api/v1/status', '/admin/', '/sw.js']) {
    assert.equal(offlinePath(p, DEFAULT), false, p);
  }
});

test('a prefix matches whole folders only', () => {
  assert.equal(offlinePath('/guidelines-old/', DEFAULT), false);
  assert.equal(offlinePath('/staffroom/', DEFAULT), false);
  assert.equal(offlinePath('/abouts/', DEFAULT), false);
});

test('a narrower list leaves the other sections to the network', () => {
  const only = ['/guidelines/parking/'];
  assert.equal(offlinePath('/guidelines/parking/', only), true);
  assert.equal(offlinePath('/guidelines/', only), false);
  assert.equal(offlinePath('/staff/', only), false);
  assert.equal(offlinePath('/', only), false);
});

test('an empty list, or an empty entry, handles nothing', () => {
  assert.equal(offlinePath('/', []), false);
  assert.equal(offlinePath('/monitor/', ['']), false);
});

// With SW_JS set to a built sw.js, and SW_HANDLED and SW_UNHANDLED to
// space-separated paths, checks the list the build wrote into the worker.
test('the built worker handles the expected pages', { skip: !process.env.SW_JS }, () => {
  const fs = require('node:fs');
  const src = fs.readFileSync(process.env.SW_JS, 'utf8');
  const m = src.match(/^const PATHS = (.*);$/m);
  assert.ok(m, 'the built worker declares PATHS');
  const built = JSON.parse(m[1]);
  for (const p of (process.env.SW_HANDLED || '').split(/\s+/).filter(Boolean)) {
    assert.equal(offlinePath(p, built), true, `${p} should be handled; PATHS is ${m[1]}`);
  }
  for (const p of (process.env.SW_UNHANDLED || '').split(/\s+/).filter(Boolean)) {
    assert.equal(offlinePath(p, built), false, `${p} should be left to the network; PATHS is ${m[1]}`);
  }
});

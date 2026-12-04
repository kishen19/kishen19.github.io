import assert from 'node:assert/strict';
import { initPublicationViews } from '../assets/js/publications.mjs';

function eventTarget(fields = {}) {
  const listeners = new Map();
  return {
    ...fields,
    addEventListener(name, listener) { listeners.set(name, listener); },
    dispatch(name, event) { listeners.get(name)(event); },
  };
}

function fixture(hash = '') {
  const location = new URL(`https://example.com/index.html${hash}`);
  const browser = eventTarget({ location });
  const document = eventTarget({ defaultView: browser });
  const paper = (id, order) => ({
    id, dataset: order ? { selectedOrder: String(order) } : {}, hidden: false,
    scrolls: 0, scrollIntoView() { this.scrolls += 1; },
  });
  const allPapers = [paper('recent-paper'), paper('clustering', 2), paper('retrieval', 1)];
  const list = { children: allPapers, replaceChildren(...children) { this.children = children; } };
  const button = () => eventTarget({ setAttribute(name, value) { this[name] = value; } });
  const selected = button(), all = button();
  const controls = {
    hidden: true,
    querySelector: selector => ({ '[data-publication-view="selected"]': selected, '[data-publication-view="all"]': all })[selector],
  };
  const section = {
    ownerDocument: document,
    querySelector: selector => ({ '.publication-list': list, '.publication-views': controls })[selector],
  };
  initPublicationViews(section);
  return {
    allPapers, list, controls, browser, selected, all,
    visibleIds: () => list.children.filter(paper => !paper.hidden).map(paper => paper.id),
    follow(href, options = {}) {
      const link = Object.assign(new URL(href, location), { target: '', hasAttribute: () => false });
      document.dispatch('click', { button: 0, target: { closest: () => link }, ...options });
    },
  };
}

const recent = 'recent-paper';
const allOrder = [recent, 'clustering', 'retrieval'];
const selectedOrder = ['retrieval', 'clustering'];

const normal = fixture();
assert.equal(normal.controls.hidden, false);
assert.equal(normal.selected['aria-pressed'], 'true');
assert.equal(normal.all['aria-pressed'], 'false');
assert.deepEqual(normal.visibleIds(), selectedOrder);
normal.all.dispatch('click');
assert.equal(normal.selected['aria-pressed'], 'false');
assert.equal(normal.all['aria-pressed'], 'true');
assert.deepEqual(normal.visibleIds(), allOrder);
assert.equal(normal.list.children[0], normal.allPapers[0]);
normal.selected.dispatch('click');
assert.deepEqual(normal.visibleIds(), selectedOrder);

const linked = fixture(`#${recent}`);
assert.deepEqual(linked.visibleIds(), allOrder);
assert.equal(linked.allPapers[0].scrolls, 1);
linked.selected.dispatch('click');
linked.follow(`#${recent}`, { metaKey: true });
assert.deepEqual(linked.visibleIds(), selectedOrder);
linked.follow(`https://example.com/another#${recent}`);
assert.deepEqual(linked.visibleIds(), selectedOrder);
linked.follow(`#${recent}`);
assert.deepEqual(linked.visibleIds(), allOrder, 'Clicking the current fragment must reveal a hidden target.');

normal.browser.location.hash = '#recent%2Dpaper';
normal.browser.dispatch('hashchange');
assert.deepEqual(normal.visibleIds(), allOrder);
assert.equal(normal.allPapers[0].scrolls, 1, 'History navigation must scroll to the newly revealed target.');

const selectedLink = fixture('#clustering');
assert.deepEqual(selectedLink.visibleIds(), selectedOrder);
assert.equal(selectedLink.allPapers[1].scrolls, 1);
assert.deepEqual(fixture('#%').visibleIds(), selectedOrder);

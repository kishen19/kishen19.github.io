// Enhance the complete static bibliography with an ordered selection of papers.
export function initPublicationViews(section) {
  const controls = section.querySelector('.publication-views');
  const list = section.querySelector('.publication-list');
  const selectedButton = controls?.querySelector('[data-publication-view="selected"]');
  const allButton = controls?.querySelector('[data-publication-view="all"]');
  if (!list || !selectedButton || !allButton) return;

  const allPapers = [...list.children];
  const selectedPapers = allPapers.filter(paper => paper.dataset.selectedOrder)
    .sort((a, b) => Number(a.dataset.selectedOrder) - Number(b.dataset.selectedOrder));
  if (!selectedPapers.length) return;

  const otherPapers = allPapers.filter(paper => !paper.dataset.selectedOrder);
  const papersById = new Map(allPapers.map(paper => [paper.id, paper]));
  const document = section.ownerDocument;
  const browser = document.defaultView;
  let currentView;

  function show(view) {
    if (currentView === view) return;
    currentView = view;
    const selected = view === 'selected';
    selectedButton.setAttribute('aria-pressed', String(selected));
    allButton.setAttribute('aria-pressed', String(!selected));
    for (const paper of otherPapers) paper.hidden = selected;
    list.replaceChildren(...(selected ? [...selectedPapers, ...otherPapers] : allPapers));
  }

  function paperForHash(hash) {
    const id = hash.slice(1);
    if (papersById.has(id)) return papersById.get(id);
    try {
      return papersById.get(decodeURIComponent(id));
    } catch {
      return undefined;
    }
  }

  selectedButton.addEventListener('click', () => show('selected'));
  allButton.addEventListener('click', () => show('all'));

  // Reveal an anchor before native navigation, including repeat clicks that do not change the hash.
  document.addEventListener('click', event => {
    if (event.defaultPrevented || event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    const link = event.target?.closest?.('a[href]');
    if (!link?.hash || link.hasAttribute('download') || (link.target && link.target !== '_self')) return;
    const { origin, pathname, search } = browser.location;
    if (link.origin !== origin || link.pathname !== pathname || link.search !== search) return;
    if (paperForHash(link.hash)?.hidden) show('all');
  });

  browser.addEventListener('hashchange', () => {
    const paper = paperForHash(browser.location.hash);
    if (!paper?.hidden) return;
    show('all');
    paper.scrollIntoView();
  });

  const initialPaper = paperForHash(browser.location.hash);
  show(initialPaper && !initialPaper.dataset.selectedOrder ? 'all' : 'selected');
  controls.hidden = false;
  initialPaper?.scrollIntoView();
}

if (typeof document !== 'undefined') {
  const section = document.getElementById('publications');
  if (section) initPublicationViews(section);
}

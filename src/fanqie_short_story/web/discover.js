(() => {
  const dialog = document.getElementById('discover-dialog');
  const category = document.getElementById('discover-category');
  const retry = document.getElementById('discover-retry');
  const status = document.getElementById('discover-status');
  const list = document.getElementById('discover-list');
  const bridge = window.AndroidExporter;
  const token = document.querySelector('meta[name="local-token"]').content;
  const cached = new Map();
  let androidResult;

  window.closeDiscoverView = () => {
    if (!dialog.open) return false;
    dialog.close();
    return true;
  };

  window.onAndroidDiscoverResult = result => androidResult?.(result);
  window.onAndroidDiscoverActionError = message => showStatus(message);

  function showStatus(message = '') {
    status.textContent = message;
    status.hidden = !message;
  }

  async function requestStories(value) {
    if (bridge) {
      return new Promise((resolve, reject) => {
        androidResult = result => {
          androidResult = null;
          resolve(result);
        };
        try {
          bridge.discoverStories(value);
        } catch (error) {
          androidResult = null;
          reject(error);
        }
      });
    }
    const response = await fetch('/api/discover', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', 'X-Local-Token': token },
      body: JSON.stringify({ category: value }),
    });
    const result = await response.json();
    if (!response.ok && !result.error) throw new Error('暂时读不到推荐列表');
    return result;
  }

  function renderStories(items) {
    showStatus(items.length ? '' : '这个题材暂时没有推荐。');
    for (const story of items) {
      if (!/^[0-9]{1,24}$/.test(story.id) || story.id === '0') continue;
      const page = 'https://fanqienovel.com/page/' + story.id;
      const row = document.createElement('li');
      const detail = document.createElement('div');
      const title = document.createElement('strong');
      title.textContent = story.title;
      const meta = document.createElement('small');
      meta.textContent = [story.author, story.category].filter(Boolean).join(' · ');
      detail.append(title, meta);
      const open = document.createElement('a');
      open.textContent = '打开原页 ↗';
      open.href = page;
      open.target = '_blank';
      open.rel = 'noopener noreferrer';
      open.setAttribute('aria-label', '打开原页：' + story.title);
      open.addEventListener('click', event => {
        if (!bridge && (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey)) return;
        event.preventDefault();
        if (bridge) bridge.openStoryPage(story.id);
        else window.open(page, '_blank', 'popup,width=980,height=800,noopener,noreferrer');
      });
      const share = document.createElement('button');
      share.type = 'button';
      share.textContent = bridge ? '分享作品地址' : '复制作品地址';
      share.setAttribute('aria-label', share.textContent + '：' + story.title);
      share.addEventListener('click', async () => {
        if (bridge) {
          bridge.shareStoryPage(story.id);
          return;
        }
        try {
          await navigator.clipboard.writeText(page);
          showStatus('已复制作品地址。');
        } catch {
          showStatus('可打开原页并复制地址栏。');
        }
      });
      const actions = document.createElement('div');
      actions.className = 'discover-actions';
      actions.append(open, share);
      row.append(detail, actions);
      list.append(row);
    }
  }

  async function loadStories() {
    if (category.disabled) return;
    const value = category.value;
    list.replaceChildren();
    retry.hidden = true;
    if (cached.has(value)) {
      renderStories(cached.get(value));
      return;
    }
    category.disabled = true;
    list.setAttribute('aria-busy', 'true');
    showStatus('正在加载短篇…');
    try {
      const result = await requestStories(value);
      if (!Array.isArray(result.items)) throw new Error(result.error || '暂时读不到推荐列表');
      cached.set(value, result.items);
      renderStories(result.items);
    } catch (error) {
      showStatus(error instanceof Error ? error.message : '暂时读不到推荐列表');
      retry.hidden = false;
    } finally {
      category.disabled = false;
      list.removeAttribute('aria-busy');
    }
  }

  document.getElementById('discover-toggle').addEventListener('click', () => {
    dialog.showModal();
    loadStories();
  });
  document.getElementById('discover-close').addEventListener('click', window.closeDiscoverView);
  category.addEventListener('change', loadStories);
  retry.addEventListener('click', loadStories);
})();

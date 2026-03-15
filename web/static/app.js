const form = document.getElementById('research-form');
const topicInput = document.getElementById('topic');
const timeline = document.getElementById('timeline');
const queriesEl = document.getElementById('queries');
const summaryEl = document.getElementById('summary');
const sourcesEl = document.getElementById('sources');
const reportBox = document.getElementById('report-box');
const statusBadge = document.getElementById('status-badge');
const wordCount = document.getElementById('word-count');
const runBtn = document.getElementById('run-btn');
const clearBtn = document.getElementById('clear-btn');
const downloadBtn = document.getElementById('download-btn');

let latestTopic = '';
let latestReport = '';
let eventSource = null;

function setStatus(state, label) {
  statusBadge.className = `badge ${state}`;
  statusBadge.textContent = label;
}

function addTimeline(text, strong = '') {
  const li = document.createElement('li');
  li.innerHTML = strong ? `<strong>${strong}</strong> ${text}` : text;
  timeline.prepend(li);
}

function renderQueries(queries) {
  queriesEl.innerHTML = '';
  queries.forEach((query) => {
    const li = document.createElement('li');
    li.textContent = query;
    queriesEl.appendChild(li);
  });
}

function renderSummary(synthesis) {
  summaryEl.classList.remove('empty-state');
  summaryEl.innerHTML = '';

  const intro = document.createElement('div');
  intro.className = 'card';
  intro.innerHTML = `<h3>Introduction</h3><p>${synthesis.introduction || 'No introduction generated.'}</p>`;
  summaryEl.appendChild(intro);

  (synthesis.sections || []).forEach((section) => {
    const card = document.createElement('div');
    card.className = 'card';
    card.innerHTML = `<h3>${section.heading || 'Section'}</h3><p>${section.content || ''}</p>`;
    summaryEl.appendChild(card);
  });

  const conclusion = document.createElement('div');
  conclusion.className = 'card';
  conclusion.innerHTML = `<h3>Conclusion</h3><p>${synthesis.conclusion || 'No conclusion generated.'}</p>`;
  summaryEl.appendChild(conclusion);
}

function renderSources(pages) {
  sourcesEl.classList.remove('empty-state');
  sourcesEl.innerHTML = '';
  pages.forEach((page) => {
    const card = document.createElement('div');
    card.className = 'card';
    const errorBlock = page.error ? `<p><strong>Issue:</strong> ${page.error}</p>` : '';
    card.innerHTML = `
      <h3>${page.title || 'Untitled source'}</h3>
      <p><a href="${page.url}" target="_blank" rel="noopener noreferrer">${page.url}</a></p>
      <p>${(page.text || '').slice(0, 220) || 'No preview available.'}</p>
      ${errorBlock}
    `;
    sourcesEl.appendChild(card);
  });
}

function renderReport(report) {
  latestReport = report || '';
  reportBox.textContent = latestReport || 'No report yet.';
  const words = latestReport.trim() ? latestReport.trim().split(/\s+/).length : 0;
  wordCount.textContent = words ? `${words} words` : '';
  downloadBtn.disabled = !latestReport;
}

function resetUI() {
  if (eventSource) {
    eventSource.close();
    eventSource = null;
  }
  timeline.innerHTML = '';
  queriesEl.innerHTML = '';
  summaryEl.className = 'stack empty-state';
  summaryEl.textContent = 'Run a topic to see introduction, sections, and conclusion.';
  sourcesEl.className = 'stack empty-state';
  sourcesEl.textContent = 'Sources will appear here after the search starts.';
  reportBox.textContent = 'No report yet.';
  wordCount.textContent = '';
  latestReport = '';
  downloadBtn.disabled = true;
  setStatus('idle', 'Idle');
}

form.addEventListener('submit', (event) => {
  event.preventDefault();
  const topic = topicInput.value.trim();
  if (topic.length < 3) return;

  latestTopic = topic;
  resetUI();
  setStatus('running', 'Running');
  runBtn.disabled = true;
  addTimeline(`Started research for "${topic}".`, 'Start:');

  eventSource = new EventSource(`/api/research/stream?topic=${encodeURIComponent(topic)}`);

  eventSource.addEventListener('status', (event) => {
    const data = JSON.parse(event.data);
    addTimeline(data.message || 'Processing...');
  });

  eventSource.addEventListener('queries_generated', (event) => {
    const data = JSON.parse(event.data);
    renderQueries(data.queries || []);
    addTimeline(`Generated ${data.queries?.length || 0} search queries.`, 'Queries:');
  });

  eventSource.addEventListener('searching', (event) => {
    const data = JSON.parse(event.data);
    addTimeline(data.query || data.message, 'Search:');
  });

  eventSource.addEventListener('search_complete', (event) => {
    const data = JSON.parse(event.data);
    addTimeline(`Found ${data.count || 0} results for ${data.query}.`, 'Search done:');
  });

  eventSource.addEventListener('results_selected', (event) => {
    const data = JSON.parse(event.data);
    addTimeline(`Selected ${data.count || 0} sources for reading.`, 'Selection:');
  });

  eventSource.addEventListener('fetching', (event) => {
    const data = JSON.parse(event.data);
    addTimeline(data.title || data.url || 'Reading source...', 'Read:');
  });

  eventSource.addEventListener('warning', (event) => {
    const data = JSON.parse(event.data);
    addTimeline(data.message || 'Warning received.', 'Warning:');
  });

  eventSource.addEventListener('synthesis_complete', (event) => {
    const data = JSON.parse(event.data);
    renderSummary(data);
    addTimeline('Synthesis generated successfully.', 'Synthesis:');
  });

  eventSource.addEventListener('final_result', (event) => {
    const data = JSON.parse(event.data);
    renderQueries(data.queries || []);
    renderSummary(data.synthesis || {});
    renderSources(data.pages || []);
    renderReport(data.report || '');
    setStatus('done', 'Ready');
    addTimeline('Final report rendered in the interface.', 'Done:');
  });

  eventSource.addEventListener('error', (event) => {
    try {
      const data = JSON.parse(event.data);
      addTimeline(data.message || 'Research failed.', 'Error:');
    } catch {
      addTimeline('Research failed.', 'Error:');
    }
    setStatus('error', 'Error');
    runBtn.disabled = false;
  });

  eventSource.addEventListener('end', () => {
    if (eventSource) {
      eventSource.close();
      eventSource = null;
    }
    runBtn.disabled = false;
  });
});

clearBtn.addEventListener('click', () => {
  topicInput.value = '';
  latestTopic = '';
  resetUI();
});

downloadBtn.addEventListener('click', async () => {
  if (!latestTopic) return;
  const response = await fetch('/api/export-markdown', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ topic: latestTopic }),
  });
  const data = await response.json();
  if (data.download_url) {
    window.location.href = data.download_url;
  }
});

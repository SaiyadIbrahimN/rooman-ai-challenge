/**
 * OmniCite AI — Interactive Research Agent Frontend Controller
 */

document.addEventListener('DOMContentLoaded', () => {
  // Elements
  const tabBtns = document.querySelectorAll('.nav-tab');
  const tabViews = document.querySelectorAll('.tab-view');
  const searchForm = document.getElementById('search-form');
  const queryInput = document.getElementById('query-input');
  const topKInput = document.getElementById('top-k-input');
  const topKVal = document.getElementById('top-k-val');
  const providerSelect = document.getElementById('provider-select');
  const answerContainer = document.getElementById('answer-container');
  const statusTag = document.getElementById('status-tag');
  const metricsBar = document.getElementById('metrics-bar');
  const inspectorContent = document.getElementById('inspector-content');
  const sourcesCitedBar = document.getElementById('sources-cited-bar');
  const sourcesCitedTags = document.getElementById('sources-cited-tags');
  const navDocCount = document.getElementById('nav-doc-count');

  const valFaithfulness = document.getElementById('val-faithfulness');
  const valCoverage = document.getElementById('val-coverage');
  const valLatency = document.getElementById('val-latency');
  const valCitations = document.getElementById('val-citations');

  const presetChips = document.querySelectorAll('.chip');
  const fileUploadInput = document.getElementById('file-upload-input');
  const uploadStatus = document.getElementById('upload-status');
  const docsTableBody = document.getElementById('docs-table-body');
  const btnRunBenchmark = document.getElementById('btn-run-benchmark');
  const benchmarkTableBody = document.getElementById('benchmark-table-body');

  // Slider event
  if (topKInput) {
    topKInput.addEventListener('input', (e) => {
      topKVal.textContent = e.target.value;
    });
  }

  // Preset Chips
  presetChips.forEach(chip => {
    chip.addEventListener('click', () => {
      const q = chip.getAttribute('data-query');
      queryInput.value = q;
      searchForm.dispatchEvent(new Event('submit'));
    });
  });

  // Tab Switching
  tabBtns.forEach(btn => {
    btn.addEventListener('click', () => {
      tabBtns.forEach(b => b.classList.remove('active'));
      tabViews.forEach(v => v.classList.remove('active'));

      btn.classList.add('active');
      const targetId = btn.getAttribute('data-tab');
      document.getElementById(targetId).classList.add('active');

      if (targetId === 'corpus-tab') {
        loadDocuments();
      } else if (targetId === 'benchmark-tab') {
        loadBenchmark();
      }
    });
  });

  // Search Form Submission
  if (searchForm) {
    searchForm.addEventListener('submit', async (e) => {
      e.preventDefault();
      const query = queryInput.value.trim();
      if (!query) return;

      const provider = providerSelect.value;
      const topK = parseInt(topKInput.value);

      // Set Loading UI
      statusTag.className = 'status-tag tag-working';
      statusTag.textContent = 'Synthesizing...';
      answerContainer.innerHTML = `
        <div class="empty-placeholder">
          <div class="placeholder-icon">⚡</div>
          <h4>Analyzing Corpus & Synthesizing Evidence...</h4>
          <p>Running hybrid BM25 + dense retrieval and validating claim-level citations.</p>
        </div>
      `;
      metricsBar.classList.add('hidden');
      sourcesCitedBar.classList.add('hidden');
      inspectorContent.innerHTML = '<div class="inspector-empty"><p>Retrieving passages...</p></div>';

      try {
        const res = await fetch('/api/query', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ query, provider, top_k: topK })
        });

        if (!res.ok) {
          throw new Error(`Server returned ${res.status}`);
        }

        const data = await res.json();
        renderResponse(data);
      } catch (err) {
        statusTag.className = 'status-tag tag-refusal';
        statusTag.textContent = 'Error';
        answerContainer.innerHTML = `
          <div class="empty-placeholder">
            <div class="placeholder-icon">⚠️</div>
            <h4>Synthesis Request Failed</h4>
            <p>${err.message}</p>
          </div>
        `;
      }
    });
  }

  // Render Query Response
  function renderResponse(data) {
    if (data.is_refusal) {
      statusTag.className = 'status-tag tag-refusal';
      statusTag.textContent = 'Out-of-Scope / Refusal';
    } else {
      statusTag.className = 'status-tag tag-success';
      statusTag.textContent = 'Synthesized & Verified';
    }

    // Update Metrics
    valFaithfulness.textContent = `${(data.faithfulness_score * 100).toFixed(0)}%`;
    valCoverage.textContent = `${(data.citation_coverage * 100).toFixed(0)}%`;
    valLatency.textContent = `${data.execution_time_sec.toFixed(2)}s`;
    valCitations.textContent = `${data.total_citations}`;
    metricsBar.classList.remove('hidden');

    // Parse and render formatted answer with interactive citation badges
    const rawAnswer = data.answer;
    const formattedHtml = formatAnswerMarkdown(rawAnswer);
    answerContainer.innerHTML = formattedHtml;

    // Attach click events to citation badges
    document.querySelectorAll('.cite-badge').forEach(badge => {
      badge.addEventListener('click', (e) => {
        e.preventDefault();
        const tag = badge.getAttribute('data-tag');
        highlightSourcePassage(tag);
      });
    });

    // Render Retrieved Source Passages in Inspector
    renderInspectorPassages(data.retrieved_sources);

    // Render Sources Cited Bar
    if (data.retrieved_sources && data.retrieved_sources.length > 0 && !data.is_refusal) {
      sourcesCitedBar.classList.remove('hidden');
      const uniqueTags = [...new Set(data.retrieved_sources.map(s => s.citation_tag))];
      sourcesCitedTags.innerHTML = uniqueTags.map(tag => `
        <button class="cite-badge" data-tag="${tag}">${tag}</button>
      `).join('');
      sourcesCitedTags.querySelectorAll('.cite-badge').forEach(b => {
        b.addEventListener('click', () => highlightSourcePassage(b.getAttribute('data-tag')));
      });
    }
  }

  // Markdown Formatter with Citation Badge Replacement
  function formatAnswerMarkdown(text) {
    let html = text
      .replace(/^### (.*$)/gim, '<h3>$1</h3>')
      .replace(/^## (.*$)/gim, '<h2>$1</h2>')
      .replace(/^\*\*Notice: (.*)\*\*/gim, '<strong style="color: var(--accent-amber);">$1</strong>')
      .replace(/^- (.*$)/gim, '<li>$1</li>')
      .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
      .replace(/\*(.*?)\*/g, '<em>$1</em>');

    // Wrap list items
    html = html.replace(/(<li>.*<\/li>)/gms, '<ul>$1</ul>');

    // Convert bracketed citations [Doc: filename, §X] into interactive clickable badges
    const citationRegex = /\[Doc:\s*([a-zA-Z0-9_.-]+),\s*§\s*(\d+)\]/gi;
    html = html.replace(citationRegex, (match) => {
      return `<button class="cite-badge" data-tag="${match}">${match}</button>`;
    });

    // Convert newlines to paragraphs
    html = html.split('\n\n').map(p => {
      p = p.trim();
      if (!p.startsWith('<h') && !p.startsWith('<ul') && !p.startsWith('<li')) {
        return `<p>${p}</p>`;
      }
      return p;
    }).join('');

    return html;
  }

  // Render Source Passages in Right Drawer
  function renderInspectorPassages(sources) {
    if (!sources || sources.length === 0) {
      inspectorContent.innerHTML = '<div class="inspector-empty"><p>No passages retrieved for this query.</p></div>';
      return;
    }

    inspectorContent.innerHTML = sources.map((s, idx) => `
      <div class="source-card" id="source-card-${escapeId(s.citation_tag)}">
        <div class="source-card-header">
          <span class="source-tag-name">${s.citation_tag}</span>
          <span class="source-score-badge">Score: ${s.score.toFixed(3)}</span>
        </div>
        <div class="source-card-body">${escapeHtml(s.snippet)}</div>
        <div class="source-card-footer">
          <span>Rank: #${idx + 1}</span>
          <span>BM25: ${s.breakdown.bm25_score.toFixed(2)}</span>
          <span>Dense: ${s.breakdown.dense_score.toFixed(2)}</span>
        </div>
      </div>
    `).join('');
  }

  // Highlight and Scroll to Source Passage
  function highlightSourcePassage(citationTag) {
    document.querySelectorAll('.source-card').forEach(c => c.classList.remove('active-target'));
    const targetId = `source-card-${escapeId(citationTag)}`;
    const targetCard = document.getElementById(targetId);
    if (targetCard) {
      targetCard.classList.add('active-target');
      targetCard.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
    }
  }

  // Load Corpus Documents
  async function loadDocuments() {
    try {
      const res = await fetch('/api/documents');
      const data = await res.json();
      navDocCount.textContent = data.total_documents;

      docsTableBody.innerHTML = data.documents.map(doc => `
        <tr>
          <td><strong>${escapeHtml(doc.title)}</strong></td>
          <td><code style="color: var(--accent-cyan); font-family: var(--font-mono);">${escapeHtml(doc.doc_id)}</code></td>
          <td><span class="tag-badge">${doc.file_type.toUpperCase()}</span></td>
          <td>${(doc.size_bytes / 1024).toFixed(1)} KB</td>
          <td><strong style="color: var(--text-primary);">${doc.chunk_count} chunks</strong></td>
          <td><span class="badge-pass">INDEXED</span></td>
        </tr>
      `).join('');
    } catch (e) {
      docsTableBody.innerHTML = `<tr><td colspan="6" style="color: var(--accent-rose);">Failed to load documents: ${e.message}</td></tr>`;
    }
  }

  // File Upload
  if (fileUploadInput) {
    fileUploadInput.addEventListener('change', async () => {
      const file = fileUploadInput.files[0];
      if (!file) return;

      uploadStatus.textContent = `Uploading & indexing ${file.name}...`;
      const formData = new FormData();
      formData.append('file', file);

      try {
        const res = await fetch('/api/upload', {
          method: 'POST',
          body: formData
        });
        const result = await res.json();
        if (res.ok) {
          uploadStatus.textContent = `✓ ${result.message}`;
          loadDocuments();
        } else {
          uploadStatus.textContent = `✗ ${result.detail || 'Upload failed'}`;
        }
      } catch (err) {
        uploadStatus.textContent = `✗ Upload error: ${err.message}`;
      }
    });
  }

  // Load Benchmark
  async function loadBenchmark(refresh = false) {
    try {
      const url = refresh ? '/api/benchmark?refresh=true' : '/api/benchmark';
      const res = await fetch(url);
      const data = await res.json();

      document.getElementById('bench-faithfulness').textContent = `${data.avg_citation_faithfulness_pct}%`;
      document.getElementById('bench-coverage').textContent = `${data.avg_citation_coverage_pct}%`;
      document.getElementById('bench-refusal').textContent = `${data.refusal_accuracy_pct}%`;
      document.getElementById('bench-latency').textContent = `${data.avg_latency_seconds}s`;

      benchmarkTableBody.innerHTML = data.results.map(r => `
        <tr>
          <td><code style="color: var(--accent-cyan); font-family: var(--font-mono); font-weight: 700;">${r.id}</code></td>
          <td>${escapeHtml(r.category)}</td>
          <td>${escapeHtml(r.question)}</td>
          <td><code style="color: var(--text-muted); font-size: 0.75rem;">${escapeHtml(r.target_doc || 'None')}</code></td>
          <td><strong style="color: var(--accent-teal); font-family: var(--font-mono);">${(r.faithfulness_score * 100).toFixed(0)}%</strong></td>
          <td><span style="font-family: var(--font-mono);">${(r.citation_coverage * 100).toFixed(0)}%</span></td>
          <td><span class="${r.status === 'PASS' ? 'badge-pass' : 'badge-warn'}">${r.status}</span></td>
        </tr>
      `).join('');
    } catch (e) {
      benchmarkTableBody.innerHTML = `<tr><td colspan="7" style="color: var(--accent-rose);">Failed to load benchmark: ${e.message}</td></tr>`;
    }
  }

  if (btnRunBenchmark) {
    btnRunBenchmark.addEventListener('click', () => {
      btnRunBenchmark.innerHTML = '<span>⏳ Running Live Benchmark...</span>';
      loadBenchmark(true).finally(() => {
        btnRunBenchmark.innerHTML = '<span>🔄 Run Live Benchmark Evaluation</span>';
      });
    });
  }

  // Initial Load
  loadDocuments();

  // Helper utils
  function escapeId(str) {
    return str.replace(/[^a-zA-Z0-9_-]/g, '_');
  }

  function escapeHtml(text) {
    if (!text) return '';
    return text
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#039;');
  }
});

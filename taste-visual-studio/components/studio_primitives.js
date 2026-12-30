/* Taste Visual Studio — Zero-Dependency Reusable Interactive Primitives (window.TVS) */
(function (global) {
  'use strict';

  const TVS = {};

  /**
   * Detect ?export=still (or #still), mark document, and unfold still-visible disclosures.
   */
  TVS.initStillMode = function () {
    const params = new URLSearchParams(global.location.search || '');
    const isStill = params.get('export') === 'still' || global.location.hash === '#still';
    if (isStill) {
      document.documentElement.classList.add('tvs-still');
      document.querySelectorAll('[data-still-open="true"]').forEach(function (el) {
        el.hidden = false;
        el.removeAttribute('hidden');
      });
    }
    return isStill;
  };

  /**
   * Bind light/dark or mac/gb dual-mode switches to [data-theme] container.
   */
  TVS.bindModeToggle = function (rootSelector) {
    const root = rootSelector ? document.querySelector(rootSelector) : document.body;
    if (!root) return;
    const buttons = document.querySelectorAll('[data-set-mode]');
    function sync(mode) {
      root.setAttribute('data-mode', mode);
      buttons.forEach(function (btn) {
        const active = btn.getAttribute('data-set-mode') === mode;
        btn.setAttribute('aria-pressed', active ? 'true' : 'false');
        btn.setAttribute('aria-selected', active ? 'true' : 'false');
      });
    }
    buttons.forEach(function (btn) {
      btn.addEventListener('click', function () {
        sync(btn.getAttribute('data-set-mode'));
      });
    });
    const urlMode = new URLSearchParams(global.location.search || '').get('mode');
    const initial = urlMode || root.getAttribute('data-mode');
    if (initial) sync(initial);
  };

  /**
   * Bind a smooth pointer-capture + keyboard-accessible scrubber that never drops drags.
   */
  TVS.bindScrubber = function (el, opts) {
    if (!el) return null;
    const min = Number(opts.min ?? 0);
    const max = Number(opts.max ?? 100);
    const step = Number(opts.step ?? 1);
    let current = Number(opts.value ?? min);
    const onChange = typeof opts.onChange === 'function' ? opts.onChange : function () {};

    el.setAttribute('role', 'slider');
    el.setAttribute('tabindex', '0');
    el.setAttribute('aria-valuemin', String(min));
    el.setAttribute('aria-valuemax', String(max));

    const fill = el.querySelector('.tvs-scrubber-fill');
    const thumb = el.querySelector('.tvs-scrubber-thumb');

    function clampAndSnap(val) {
      const snapped = Math.round((val - min) / step) * step + min;
      return Math.max(min, Math.min(max, Number(snapped.toFixed(6))));
    }

    function render(val, notify) {
      current = clampAndSnap(val);
      const pct = max > min ? ((current - min) / (max - min)) * 100 : 0;
      if (fill) fill.style.width = pct + '%';
      if (thumb) thumb.style.left = pct + '%';
      el.setAttribute('aria-valuenow', String(current));
      if (notify) onChange(current);
    }

    let dragging = false;
    let rect = null;

    function updateFromX(clientX) {
      if (!rect) return;
      const ratio = Math.max(0, Math.min(1, (clientX - rect.left) / Math.max(1, rect.width)));
      const next = clampAndSnap(min + ratio * (max - min));
      if (next !== current) render(next, true);
    }

    el.addEventListener('pointerdown', function (e) {
      e.preventDefault();
      rect = el.getBoundingClientRect();
      dragging = true;
      updateFromX(e.clientX);
    });

    global.addEventListener('pointermove', function (e) {
      if (dragging) updateFromX(e.clientX);
    });

    global.addEventListener('pointerup', function () { dragging = false; });
    global.addEventListener('pointercancel', function () { dragging = false; });

    el.addEventListener('keydown', function (e) {
      if (e.key === 'ArrowRight' || e.key === 'ArrowUp') {
        e.preventDefault();
        render(current + step, true);
      } else if (e.key === 'ArrowLeft' || e.key === 'ArrowDown') {
        e.preventDefault();
        render(current - step, true);
      }
    });

    render(current, false);
    return { setValue: function (v) { render(v, false); }, getValue: function () { return current; } };
  };

  /**
   * Bind inline academic concept terms to a quiet right-hand marginalia note slot.
   */
  TVS.bindMarginalia = function (notesMap, titleEl, bodyEl) {
    const triggers = document.querySelectorAll('[data-marginalia]');
    function activate(key) {
      const item = notesMap[key];
      if (!item) return;
      if (titleEl) titleEl.textContent = item.title || '';
      if (bodyEl) {
        bodyEl.textContent = item.body || '';
        bodyEl.classList.remove('tvs-marginalia-body');
        void bodyEl.offsetWidth;
        bodyEl.classList.add('tvs-marginalia-body');
      }
      triggers.forEach(function (t) {
        const active = t.getAttribute('data-marginalia') === key;
        t.setAttribute('aria-pressed', active ? 'true' : 'false');
      });
    }
    triggers.forEach(function (t) {
      t.addEventListener('click', function () {
        activate(t.getAttribute('data-marginalia'));
      });
    });
    return { activate: activate };
  };

  /**
   * Bind interactive Booktabs academic table row selection.
   */
  TVS.bindBooktabs = function (tableEl, onSelect) {
    if (!tableEl) return;
    const rows = Array.from(tableEl.querySelectorAll('tbody tr[data-row-key]'));
    function selectRow(key) {
      rows.forEach(function (tr) {
        const sel = tr.getAttribute('data-row-key') === key;
        tr.setAttribute('data-selected', sel ? 'true' : 'false');
      });
      if (typeof onSelect === 'function') onSelect(key);
    }
    rows.forEach(function (tr) {
      tr.style.cursor = 'pointer';
      tr.addEventListener('click', function () {
        selectRow(tr.getAttribute('data-row-key'));
      });
    });
    return { selectRow: selectRow };
  };

  /**
   * Bind a simple disclosure / Proof Sketch drawer.
   */
  TVS.bindDrawer = function (btnEl, panelEl, openLabel, closedLabel) {
    if (!btnEl || !panelEl) return;
    function sync(isOpen) {
      panelEl.hidden = !isOpen;
      btnEl.setAttribute('aria-expanded', isOpen ? 'true' : 'false');
      btnEl.textContent = isOpen ? openLabel : closedLabel;
    }
    btnEl.addEventListener('click', function () {
      sync(panelEl.hidden);
    });
    sync(!panelEl.hidden);
  };

  /**
   * Render layered Ink-Wash mountain contours encoding smoothness vs. jaggedness (0..1).
   */
  TVS.renderInkMountain = function (svgEl, opts) {
    if (!svgEl) return;
    const jagged = Math.max(0, Math.min(1, Number(opts.jaggedness ?? 0.2)));
    const label = opts.label || '';
    const w = 560;
    const h = 120;

    function buildRidge(baseY, amp, freq, phase, isClosed) {
      const n = 28;
      const pts = [];
      for (let i = 0; i <= n; i++) {
        const x = (i / n) * w;
        const smoothY = baseY - Math.sin((i / n) * Math.PI * freq + phase) * (amp * 0.45);
        const saw = ((i % 2 === 0 ? -1 : 1) * (amp * 0.95) * (0.65 + 0.35 * Math.sin(i * 1.7 + phase)));
        const y = smoothY + jagged * saw;
        pts.push((i === 0 ? 'M' : 'L') + x.toFixed(1) + ',' + Math.max(16, Math.min(h - 8, y)).toFixed(1));
      }
      if (isClosed) pts.push('L' + w + ',' + h + ' L0,' + h + ' Z');
      return pts.join(' ');
    }

    const farD = buildRidge(68, 22, 2.2, 0.4, true);
    const nearD = buildRidge(84, 18, 1.8, 1.3, true);
    const strokeD = buildRidge(70, 21, 2.2, 0.4, false);
    const endY = Math.round(70 - jagged * 16);

    svgEl.setAttribute('viewBox', '0 0 ' + w + ' ' + h);
    svgEl.innerHTML =
      '<defs>' +
      '<linearGradient id="tvsInkFar" x1="0" y1="0" x2="0" y2="1">' +
      '<stop offset="0%" stop-color="#6F6C65" stop-opacity="0.30"/>' +
      '<stop offset="100%" stop-color="#F4F0E6" stop-opacity="0.02"/>' +
      '</linearGradient>' +
      '<linearGradient id="tvsInkNear" x1="0" y1="0" x2="0" y2="1">' +
      '<stop offset="0%" stop-color="#3E3C38" stop-opacity="0.48"/>' +
      '<stop offset="100%" stop-color="#3E3C38" stop-opacity="0.06"/>' +
      '</linearGradient>' +
      '</defs>' +
      '<circle cx="490" cy="28" r="14" fill="#B24C3D" opacity="' + (0.18 - jagged * 0.08).toFixed(2) + '"/>' +
      '<path class="tvs-ink-ridge" d="' + farD + '" fill="url(#tvsInkFar)"/>' +
      '<path class="tvs-ink-ridge" d="' + nearD + '" fill="url(#tvsInkNear)"/>' +
      '<path class="tvs-ink-ridge" d="' + strokeD + '" fill="none" stroke="#2B2A28" stroke-width="1.35" stroke-opacity="0.65"/>' +
      '<circle cx="' + (w - 8) + '" cy="' + endY + '" r="3.4" fill="#B24C3D"/>' +
      (label ? '<text x="14" y="20" font-size="10.5" fill="#7D7971" font-family="ui-monospace, monospace">' + label + '</text>' : '');
  };

  /**
   * Render discrete 8-bit pixel meter cells for retro_pixel_os.
   */
  TVS.renderPixelBlocks = function (containerEl, segments, totalCells) {
    if (!containerEl) return;
    const total = totalCells || 20;
    const cells = [];
    segments.forEach(function (seg) {
      for (let i = 0; i < seg.count; i++) {
        if (cells.length < total) cells.push(seg.color);
      }
    });
    while (cells.length < total) cells.push('');
    containerEl.innerHTML = cells.map(function (c) {
      return '<span class="tvs-px-cell"' + (c ? ' style="background:' + c + ';"' : '') + '></span>';
    }).join('');
  };

  /**
   * Render interactive Profiling Waterfall bars for bento_precision.
   */
  TVS.renderWaterfall = function (containerEl, spans, budgetMs, probeEl, unit) {
    if (!containerEl) return;
    const u = unit || 'ms';
    let cursor = 0;
    const rows = spans.map(function (sp, idx) {
      const start = sp.start !== undefined ? sp.start : cursor;
      cursor = start + sp.ms;
      const leftPct = Math.min(96, (start / budgetMs) * 100);
      const widthPct = Math.max(4, Math.min(100 - leftPct, (sp.ms / budgetMs) * 100));
      return { sp: sp, idx: idx, start: start, leftPct: leftPct, widthPct: widthPct };
    });

    containerEl.innerHTML = rows.map(function (r) {
      return (
        '<div data-wf-idx="' + r.idx + '" style="margin-bottom:10px; cursor:pointer;">' +
        '<div style="display:flex; justify-content:space-between; font-size:12px; margin-bottom:4px;">' +
        '<span style="color:var(--tvs-muted);">' + r.sp.label + '</span>' +
        '<span class="tvs-tnum" style="font-family:var(--tvs-font-mono); color:' + (r.sp.textColor || 'var(--tvs-ink)') + ';">' + r.sp.ms + ' ' + u + '</span>' +
        '</div>' +
        '<div style="height:20px; border-radius:6px; background:var(--tvs-bar-track); overflow:hidden;">' +
        '<div class="tvs-wf-bar" style="height:100%; border-radius:6px; margin-left:' + r.leftPct.toFixed(1) + '%; width:' + r.widthPct.toFixed(1) + '%; background:' + r.sp.color + '; display:flex; align-items:center; padding:0 8px; font-size:10px; font-weight:700; white-space:nowrap; color:' + (r.sp.barText || '#ffffff') + ';">' +
        (r.sp.tag || '') +
        '</div></div></div>'
      );
    }).join('');

    if (probeEl) {
      const totalVal = rows.reduce(function (acc, item) { return acc + item.sp.ms; }, 0);
      const metricWord = (u === 'ms' || u === 's') ? '耗时' : '占比统计';
      const show = function (idx) {
        const r = rows[idx];
        if (!r) return;
        const pct = Math.round((r.sp.ms / Math.max(1, totalVal)) * 100);
        probeEl.textContent = r.sp.label + ' · ' + metricWord + ' ' + r.sp.ms + ' ' + u + '（占 ' + pct + '%）' + (r.sp.note ? ' — ' + r.sp.note : '');
      };
      containerEl.querySelectorAll('[data-wf-idx]').forEach(function (el) {
        const idx = Number(el.getAttribute('data-wf-idx'));
        el.addEventListener('mouseenter', function () { show(idx); });
        el.addEventListener('click', function () { show(idx); });
      });
      // Pin probe to largest bottleneck span initially (ideal for ?export=still too)
      const bottleneck = rows.reduce(function (a, b) { return b.sp.ms > a.sp.ms ? b : a; }, rows[0]);
      if (bottleneck) show(bottleneck.idx);
    }
  };

  global.TVS = TVS;
})(window);

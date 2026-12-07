"""Editorial CSS design system rendered directly by Python (zero JS, zero external frameworks)."""

from __future__ import annotations

BASE_CSS = """
:root {
  --bg-canvas: #F7F8FA;
  --bg-surface: #FFFFFF;
  --bg-subtle: #F1F3F7;
  --bg-editor-light: #FAFBFD;
  --border-hairline: #E2E6EE;
  --border-strong: #CBD3E1;
  --text-primary: #111827;
  --text-secondary: #4B5565;
  --text-muted: #6B7280;
  --accent: #2B4CF2;
  --accent-hover: #1E3DD9;
  --accent-tint: #EEF2FF;
  --success: #15803D;
  --success-bg: #F0FDF4;
  --success-border: #BBF7D0;
  --warning: #B45309;
  --warning-bg: #FFFBEB;
  --warning-border: #FDE68A;
  --danger: #DC2626;
  --danger-bg: #FEF2F2;
  --danger-border: #FECACA;
  --code-bg-dark: #0F141D;
  --code-gutter-dark: #151B27;
  --code-text-dark: #E6EDF7;
  --code-muted-dark: #64748B;
  --code-kw-dark: #93C5FD;
  --code-str-dark: #FCD34D;
  --code-num-dark: #FDBA74;
  --code-type-dark: #C4B5FD;
  --code-com-dark: #6EE7B7;
  --code-added-bg-dark: rgba(16, 185, 129, 0.11);
  --code-removed-bg-dark: rgba(239, 68, 68, 0.12);
  --code-bg-light: #FAFBFC;
  --code-gutter-light: #F1F4F8;
  --code-text-light: #1E293B;
  --code-muted-light: #94A3B8;
  --code-kw-light: #1D4ED8;
  --code-str-light: #B45309;
  --code-num-light: #C2410C;
  --code-type-light: #6D28D9;
  --code-com-light: #047857;
  --code-added-bg-light: rgba(16, 185, 129, 0.10);
  --code-removed-bg-light: rgba(220, 38, 38, 0.08);
  --radius-sm: 6px;
  --radius-md: 10px;
  --radius-lg: 12px;
  --font-display: "Plus Jakarta Sans", -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
  --font-body: "DM Sans", -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
  --font-mono: "JetBrains Mono", ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
}

*, *::before, *::after {
  box-sizing: border-box;
}

html, body {
  margin: 0;
  padding: 0;
  background-color: var(--bg-canvas);
  color: var(--text-primary);
  font-family: var(--font-body);
  font-size: 15px;
  line-height: 1.55;
  -webkit-font-smoothing: antialiased;
  overflow-x: hidden;
}

a {
  color: inherit;
  text-decoration: none;
}

button, input, select, textarea {
  font-family: inherit;
}

:focus-visible {
  outline: 2px solid var(--accent);
  outline-offset: 2px;
}

/* ---------------------------------------------------------
   Top Bar (Strict 3-Zone Contract)
--------------------------------------------------------- */
.topbar {
  position: sticky;
  top: 0;
  z-index: 30;
  background: var(--bg-surface);
  border-bottom: 1px solid var(--border-hairline);
}

.topbar-inner {
  max-width: 1380px;
  margin: 0 auto;
  height: 60px;
  padding: 0 28px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 32px;
}

.brand-link {
  display: inline-flex;
  align-items: center;
  gap: 10px;
  font-family: var(--font-display);
  font-size: 16px;
  font-weight: 700;
  letter-spacing: -0.02em;
  color: var(--text-primary);
  white-space: nowrap;
  flex-shrink: 0;
}

.brand-mark {
  width: 26px;
  height: 26px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  border-radius: 7px;
  background: var(--text-primary);
  color: #FFFFFF;
  flex-shrink: 0;
}

.topnav {
  display: flex;
  align-items: center;
  gap: 28px;
  height: 100%;
}

.topnav-link {
  position: relative;
  display: inline-flex;
  align-items: center;
  height: 100%;
  font-size: 14px;
  font-weight: 500;
  color: var(--text-secondary);
  white-space: nowrap;
  flex-shrink: 0;
  transition: color 150ms cubic-bezier(0.16, 1, 0.3, 1);
}

.topnav-link:hover {
  color: var(--text-primary);
}

.topnav-link.is-active {
  color: var(--text-primary);
  font-weight: 600;
}

.topnav-link.is-active::after {
  content: "";
  position: absolute;
  left: 0;
  right: 0;
  bottom: -1px;
  height: 2px;
  background: var(--accent);
}

.topbar-action {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

/* ---------------------------------------------------------
   Main Page Shell & Workspace Header
--------------------------------------------------------- */
.page-shell {
  max-width: 1380px;
  margin: 0 auto;
  padding: 28px 28px 48px;
}

.workspace-header {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 24px;
  margin-bottom: 20px;
  flex-wrap: wrap;
}

.workspace-title {
  margin: 0 0 6px;
  font-family: var(--font-display);
  font-size: clamp(1.5rem, 2.2vw, 1.85rem);
  font-weight: 700;
  letter-spacing: -0.025em;
  line-height: 1.2;
  color: var(--text-primary);
  text-wrap: balance;
}

.workspace-subtitle {
  margin: 0;
  font-size: 14.5px;
  color: var(--text-secondary);
  max-width: 64ch;
}

.controls-bar {
  display: flex;
  align-items: center;
  gap: 16px;
  flex-wrap: wrap;
}

.control-group {
  display: flex;
  align-items: center;
  gap: 10px;
}

.control-label {
  font-size: 12.5px;
  font-weight: 500;
  color: var(--text-muted);
  white-space: nowrap;
}

.segmented {
  display: inline-flex;
  align-items: center;
  gap: 2px;
  padding: 3px;
  background: var(--bg-subtle);
  border: 1px solid var(--border-hairline);
  border-radius: var(--radius-md);
}

.seg-btn {
  appearance: none;
  border: none;
  background: transparent;
  color: var(--text-secondary);
  font-size: 13px;
  font-weight: 500;
  padding: 6px 12px;
  min-height: 34px;
  border-radius: 7px;
  cursor: pointer;
  white-space: nowrap;
  flex-shrink: 0;
  transition: background-color 150ms cubic-bezier(0.16, 1, 0.3, 1), color 150ms cubic-bezier(0.16, 1, 0.3, 1);
}

.seg-btn:hover {
  color: var(--text-primary);
}

.seg-btn.is-active {
  background: var(--bg-surface);
  color: var(--text-primary);
  font-weight: 600;
  box-shadow: 0 1px 2px rgba(15, 23, 42, 0.06);
}

/* ---------------------------------------------------------
   Buttons
--------------------------------------------------------- */
.btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  min-height: 40px;
  padding: 8px 16px;
  border-radius: var(--radius-sm);
  font-size: 13.5px;
  font-weight: 600;
  line-height: 1;
  cursor: pointer;
  white-space: nowrap;
  flex-shrink: 0;
  border: 1px solid transparent;
  transition: background-color 150ms cubic-bezier(0.16, 1, 0.3, 1),
              border-color 150ms cubic-bezier(0.16, 1, 0.3, 1),
              color 150ms cubic-bezier(0.16, 1, 0.3, 1),
              transform 120ms cubic-bezier(0.16, 1, 0.3, 1);
}

.btn:active {
  transform: translateY(1px);
}

.btn-primary {
  background: var(--accent);
  color: #FFFFFF;
}

.btn-primary:hover {
  background: var(--accent-hover);
}

.btn-secondary {
  background: var(--bg-surface);
  color: var(--text-primary);
  border-color: var(--border-strong);
}

.btn-secondary:hover {
  background: var(--bg-subtle);
}

.btn-quiet {
  background: transparent;
  color: var(--text-secondary);
  min-height: 34px;
  padding: 6px 10px;
  font-weight: 500;
  font-size: 13px;
}

.btn-quiet:hover {
  background: var(--bg-subtle);
  color: var(--text-primary);
}

.btn-danger-outline {
  background: var(--bg-surface);
  color: var(--danger);
  border-color: var(--danger-border);
}

.btn-danger-outline:hover {
  background: var(--danger-bg);
}

/* ---------------------------------------------------------
   Workbench Two-Column Layout (Single Elevation)
--------------------------------------------------------- */
.workbench-grid {
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
  gap: 24px;
  align-items: stretch;
}

.panel {
  display: flex;
  flex-direction: column;
  background: var(--bg-surface);
  border: 1px solid var(--border-hairline);
  border-radius: var(--radius-lg);
  overflow: hidden;
  min-width: 0;
}

.panel-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  padding: 16px 20px;
  border-bottom: 1px solid var(--border-hairline);
  min-height: 58px;
}

.panel-title-wrap {
  display: flex;
  flex-direction: column;
  gap: 2px;
  min-width: 0;
}

.panel-title {
  margin: 0;
  font-family: var(--font-display);
  font-size: 15px;
  font-weight: 600;
  color: var(--text-primary);
}

.panel-meta {
  font-size: 12.5px;
  color: var(--text-muted);
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.panel-actions {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-shrink: 0;
}

.panel-body {
  display: flex;
  flex-direction: column;
  flex: 1;
  padding: 18px 20px;
  gap: 14px;
  min-width: 0;
}

.panel-footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  padding: 14px 20px;
  border-top: 1px solid var(--border-hairline);
  background: #FCFDFE;
  flex-wrap: wrap;
}

/* ---------------------------------------------------------
   Upload Strip & Source Editor
--------------------------------------------------------- */
.upload-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 10px 14px;
  background: var(--bg-canvas);
  border: 1px dashed var(--border-strong);
  border-radius: var(--radius-sm);
  flex-wrap: wrap;
}

.upload-input-wrap {
  display: flex;
  align-items: center;
  gap: 10px;
  min-width: 0;
  flex: 1;
}

.upload-label {
  font-size: 13px;
  font-weight: 500;
  color: var(--text-secondary);
  white-space: nowrap;
}

.file-input {
  font-size: 12.5px;
  color: var(--text-secondary);
  max-width: 100%;
  min-width: 0;
}

.file-input::file-selector-button {
  font-family: var(--font-body);
  font-size: 12.5px;
  font-weight: 500;
  color: var(--text-primary);
  background: var(--bg-surface);
  border: 1px solid var(--border-strong);
  border-radius: 5px;
  padding: 5px 10px;
  margin-right: 10px;
  cursor: pointer;
}

.file-input::file-selector-button:hover {
  background: var(--bg-subtle);
}

.editor-field {
  display: flex;
  flex-direction: column;
  flex: 1;
  gap: 8px;
}

.sr-only {
  position: absolute;
  width: 1px;
  height: 1px;
  padding: 0;
  margin: -1px;
  overflow: hidden;
  clip: rect(0, 0, 0, 0);
  white-space: nowrap;
  border: 0;
}

.code-textarea {
  width: 100%;
  min-height: 410px;
  flex: 1;
  resize: vertical;
  padding: 16px 18px;
  border: 1px solid var(--border-hairline);
  border-radius: var(--radius-md);
  background: var(--bg-editor-light);
  color: var(--text-primary);
  font-family: var(--font-mono);
  font-size: 13px;
  line-height: 1.65;
  tab-size: 4;
  transition: border-color 150ms ease, background-color 150ms ease;
}

.code-textarea::placeholder {
  color: #9CA3AF;
}

.code-textarea:focus {
  outline: none;
  border-color: var(--accent);
  background: var(--bg-surface);
  box-shadow: 0 0 0 3px rgba(43, 76, 242, 0.12);
}

.editor-meta-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  flex-wrap: wrap;
}

.select-group {
  display: flex;
  align-items: center;
  gap: 10px;
}

.select-label {
  font-size: 13px;
  font-weight: 500;
  color: var(--text-secondary);
}

.lang-select {
  min-height: 40px;
  padding: 6px 32px 6px 12px;
  font-size: 13.5px;
  font-weight: 500;
  color: var(--text-primary);
  background-color: var(--bg-surface);
  border: 1px solid var(--border-strong);
  border-radius: var(--radius-sm);
  cursor: pointer;
}

.capacity-wrap {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 5px;
  min-width: 170px;
}

.char-counter {
  font-family: var(--font-mono);
  font-size: 12px;
  font-variant-numeric: tabular-nums;
  color: var(--text-muted);
}

.char-counter.is-warn {
  color: var(--warning);
  font-weight: 600;
}

.char-counter.is-over {
  color: var(--danger);
  font-weight: 600;
}

.capacity-track {
  width: 160px;
  height: 3px;
  background: var(--border-hairline);
  border-radius: 999px;
  overflow: hidden;
}

.capacity-fill {
  height: 100%;
  background: var(--accent);
}

.capacity-fill.is-warn {
  background: var(--warning);
}

.capacity-fill.is-over {
  background: var(--danger);
}

.detected-note {
  font-size: 12.5px;
  color: var(--text-secondary);
}

/* ---------------------------------------------------------
   Inline Banners & Alerts (No thick border-l-4 stripes)
--------------------------------------------------------- */
.alert {
  display: flex;
  flex-direction: column;
  gap: 10px;
  padding: 14px 16px;
  border-radius: var(--radius-md);
  border: 1px solid var(--border-hairline);
  font-size: 13.5px;
}

.alert-error {
  background: var(--danger-bg);
  border-color: var(--danger-border);
  color: #7F1D1D;
}

.alert-success {
  background: var(--success-bg);
  border-color: var(--success-border);
  color: #14532D;
}

.alert-info {
  background: var(--accent-tint);
  border-color: #C7D2FE;
  color: #1E3A8A;
}

.alert-title {
  font-weight: 600;
  font-size: 13.5px;
}

.alert-actions {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}

/* ---------------------------------------------------------
   Output Code Viewer (Dark & Light Themes, Tabular Line Numbers)
--------------------------------------------------------- */
.code-viewer {
  flex: 1;
  border-radius: var(--radius-md);
  overflow: auto;
  max-height: 520px;
  min-height: 410px;
  border: 1px solid #1E293B;
  background: var(--code-bg-dark);
  color: var(--code-text-dark);
  font-family: var(--font-mono);
  font-size: 12.75px;
  line-height: 1.65;
}

.code-viewer.theme-light {
  background: var(--code-bg-light);
  color: var(--code-text-light);
  border-color: var(--border-hairline);
}

.code-table {
  width: 100%;
  border-collapse: collapse;
  table-layout: auto;
}

.code-row td {
  padding: 1px 14px 1px 0;
  vertical-align: top;
}

.code-row:first-child td {
  padding-top: 12px;
}

.code-row:last-child td {
  padding-bottom: 12px;
}

.code-line-num {
  width: 48px;
  min-width: 48px;
  padding: 1px 12px 1px 14px !important;
  text-align: right;
  user-select: none;
  font-variant-numeric: tabular-nums;
  color: var(--code-muted-dark);
  background: var(--code-gutter-dark);
  border-right: 1px solid rgba(255, 255, 255, 0.06);
}

.theme-light .code-line-num {
  color: var(--code-muted-light);
  background: var(--code-gutter-light);
  border-right-color: var(--border-hairline);
}

.code-diff-sign {
  width: 24px;
  min-width: 24px;
  padding: 1px 4px !important;
  text-align: center;
  user-select: none;
  font-weight: 600;
  color: var(--code-muted-dark);
}

.code-line-content {
  padding-left: 14px !important;
  white-space: pre-wrap;
  overflow-wrap: anywhere;
}

.code-row.is-added {
  background: var(--code-added-bg-dark);
}

.code-row.is-added .code-diff-sign {
  color: var(--code-com-dark);
}

.theme-light .code-row.is-added {
  background: var(--code-added-bg-light);
}

.theme-light .code-row.is-added .code-diff-sign {
  color: var(--code-com-light);
}

.code-row.is-removed {
  background: var(--code-removed-bg-dark);
}

.theme-light .code-row.is-removed {
  background: var(--code-removed-bg-light);
}

/* Syntax Token Colors */
.tok-kw { color: var(--code-kw-dark); font-weight: 500; }
.tok-str { color: var(--code-str-dark); }
.tok-num { color: var(--code-num-dark); }
.tok-type { color: var(--code-type-dark); }
.tok-com { color: var(--code-com-dark); font-style: italic; }

.theme-light .tok-kw { color: var(--code-kw-light); }
.theme-light .tok-str { color: var(--code-str-light); }
.theme-light .tok-num { color: var(--code-num-light); }
.theme-light .tok-type { color: var(--code-type-light); }
.theme-light .tok-com { color: var(--code-com-light); }

.raw-output {
  width: 100%;
  min-height: 410px;
  flex: 1;
  resize: vertical;
  padding: 16px 18px;
  border-radius: var(--radius-md);
  border: 1px solid var(--border-hairline);
  background: var(--bg-editor-light);
  color: var(--text-primary);
  font-family: var(--font-mono);
  font-size: 12.75px;
  line-height: 1.65;
}

/* ---------------------------------------------------------
   Empty State
--------------------------------------------------------- */
.empty-state {
  flex: 1;
  min-height: 410px;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  text-align: center;
  padding: 40px 28px;
  border: 1px dashed var(--border-strong);
  border-radius: var(--radius-md);
  background: var(--bg-canvas);
  gap: 14px;
}

.empty-state.is-compact {
  min-height: 220px;
  padding: 28px 24px;
}

.empty-icon {
  width: 48px;
  height: 48px;
  border-radius: 12px;
  background: var(--bg-surface);
  border: 1px solid var(--border-hairline);
  display: inline-flex;
  align-items: center;
  justify-content: center;
  color: var(--text-secondary);
}

.empty-title {
  margin: 0;
  font-family: var(--font-display);
  font-size: 16px;
  font-weight: 600;
  color: var(--text-primary);
}

.empty-copy {
  margin: 0;
  font-size: 13.5px;
  color: var(--text-secondary);
  max-width: 40ch;
}

.empty-actions {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-top: 4px;
  flex-wrap: wrap;
  justify-content: center;
}

/* ---------------------------------------------------------
   Examples Gallery, History Table, Setup Guide
--------------------------------------------------------- */
.examples-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 20px;
}

.example-card {
  display: flex;
  flex-direction: column;
  background: var(--bg-surface);
  border: 1px solid var(--border-hairline);
  border-radius: var(--radius-lg);
  padding: 20px;
  gap: 14px;
}

.example-card-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16px;
}

.example-title {
  margin: 0 0 4px;
  font-family: var(--font-display);
  font-size: 16px;
  font-weight: 600;
  color: var(--text-primary);
}

.example-meta {
  font-size: 12.5px;
  color: var(--text-muted);
  font-variant-numeric: tabular-nums;
}

.example-desc {
  margin: 0;
  font-size: 13.5px;
  color: var(--text-secondary);
}

.example-preview {
  margin: 0;
  padding: 14px 16px;
  border-radius: var(--radius-sm);
  background: var(--code-bg-dark);
  color: var(--code-text-dark);
  font-family: var(--font-mono);
  font-size: 12px;
  line-height: 1.55;
  overflow-x: auto;
  max-height: 175px;
}

.data-table-wrap {
  background: var(--bg-surface);
  border: 1px solid var(--border-hairline);
  border-radius: var(--radius-lg);
  overflow-x: auto;
}

.data-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 13.5px;
}

.data-table th {
  text-align: left;
  padding: 12px 18px;
  font-size: 12px;
  font-weight: 600;
  color: var(--text-muted);
  border-bottom: 1px solid var(--border-hairline);
  background: #FCFDFE;
  white-space: nowrap;
}

.data-table td {
  padding: 14px 18px;
  border-bottom: 1px solid var(--border-hairline);
  color: var(--text-primary);
  vertical-align: middle;
}

.data-table tr:last-child td {
  border-bottom: none;
}

.data-table tr:hover td {
  background: #FAFBFD;
}

.num-col {
  text-align: right !important;
  font-family: var(--font-mono);
  font-variant-numeric: tabular-nums;
}

.setup-grid {
  display: grid;
  grid-template-columns: minmax(0, 1.2fr) minmax(0, 0.8fr);
  gap: 24px;
  align-items: start;
}

.kv-list {
  display: grid;
  grid-template-columns: 180px minmax(0, 1fr);
  row-gap: 12px;
  column-gap: 16px;
  margin: 0;
  font-size: 13.5px;
}

.kv-list dt {
  color: var(--text-muted);
  font-weight: 500;
}

.kv-list dd {
  margin: 0;
  font-family: var(--font-mono);
  font-size: 13px;
  color: var(--text-primary);
  word-break: break-all;
}

.cmd-block {
  margin: 8px 0 0;
  padding: 12px 14px;
  border-radius: var(--radius-sm);
  background: var(--code-bg-dark);
  color: var(--code-text-dark);
  font-family: var(--font-mono);
  font-size: 12.5px;
  line-height: 1.6;
  overflow-x: auto;
}

.step-list {
  margin: 0;
  padding: 0;
  list-style: none;
  display: flex;
  flex-direction: column;
  gap: 18px;
}

.step-item h3 {
  margin: 0 0 4px;
  font-family: var(--font-display);
  font-size: 14.5px;
  font-weight: 600;
  color: var(--text-primary);
}

.step-item p {
  margin: 0;
  font-size: 13.5px;
  color: var(--text-secondary);
}

.footer-meta {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 12.5px;
  color: var(--text-secondary);
  font-variant-numeric: tabular-nums;
  flex-wrap: wrap;
}

.footer-meta .positive {
  color: var(--success);
  font-weight: 600;
}

.page-footer {
  max-width: 1380px;
  margin: 0 auto;
  padding: 0 28px 32px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  font-size: 12.5px;
  color: var(--text-muted);
  border-top: 1px solid var(--border-hairline);
  padding-top: 18px;
  flex-wrap: wrap;
}

/* ---------------------------------------------------------
   Responsive Breakpoints
--------------------------------------------------------- */
@media (max-width: 1020px) {
  .workbench-grid,
  .examples-grid,
  .setup-grid {
    grid-template-columns: minmax(0, 1fr);
  }
}

@media (max-width: 720px) {
  .topbar-inner {
    height: auto;
    min-height: 54px;
    padding: 10px 16px;
    gap: 12px;
    flex-wrap: wrap;
  }

  .topnav {
    order: 3;
    width: 100%;
    height: auto;
    gap: 16px;
    overflow-x: auto;
    padding-top: 6px;
    border-top: 1px solid var(--border-hairline);
  }

  .topnav-link {
    padding: 6px 0;
    font-size: 13.5px;
  }

  .page-shell {
    padding: 18px 16px 36px;
  }

  .panel-header,
  .panel-body,
  .panel-footer {
    padding-left: 16px;
    padding-right: 16px;
  }

  .code-textarea,
  .code-viewer,
  .empty-state,
  .raw-output {
    min-height: 300px;
  }

  .upload-bar {
    flex-direction: column;
    align-items: stretch;
  }

  .upload-input-wrap {
    flex-direction: column;
    align-items: flex-start;
    gap: 6px;
  }

  .upload-bar .btn {
    width: 100%;
  }

  .capacity-wrap {
    align-items: flex-start;
  }

  .kv-list {
    grid-template-columns: minmax(0, 1fr);
    row-gap: 4px;
  }

  .kv-list dd {
    margin-bottom: 10px;
  }

  .page-footer {
    padding: 16px;
  }
}

@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after {
    transition: none !important;
  }
}
"""

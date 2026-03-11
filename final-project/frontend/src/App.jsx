import { useState, useRef, useCallback } from 'react'
import './App.css'

const API_BASE = import.meta.env.VITE_API_URL || ''

// ── Icons (inline SVG) ────────────────────────────────────────
const IconUpload = () => (
  <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round">
    <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/>
    <polyline points="17 8 12 3 7 8"/>
    <line x1="12" y1="3" x2="12" y2="15"/>
  </svg>
)
const IconMail = () => (
  <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round">
    <path d="M4 4h16c1.1 0 2 .9 2 2v12c0 1.1-.9 2-2 2H4c-1.1 0-2-.9-2-2V6c0-1.1.9-2 2-2z"/>
    <polyline points="22,6 12,13 2,6"/>
  </svg>
)
const IconCheck = () => (
  <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
    <polyline points="20 6 9 17 4 12"/>
  </svg>
)
const IconAlert = () => (
  <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round">
    <circle cx="12" cy="12" r="10"/>
    <line x1="12" y1="8" x2="12" y2="12"/>
    <line x1="12" y1="16" x2="12.01" y2="16"/>
  </svg>
)
const IconFile = () => (
  <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round">
    <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/>
    <polyline points="14 2 14 8 20 8"/>
  </svg>
)
const IconX = () => (
  <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
    <line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/>
  </svg>
)
const IconArrow = () => (
  <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
    <line x1="5" y1="12" x2="19" y2="12"/>
    <polyline points="12 5 19 12 12 19"/>
  </svg>
)

// ── Spinner ───────────────────────────────────────────────────
const Spinner = () => (
  <span className="spinner" aria-hidden="true"/>
)

// ── Main App ──────────────────────────────────────────────────
export default function App() {
  const [file, setFile] = useState(null)
  const [dragging, setDragging] = useState(false)
  const [email, setEmail] = useState('')
  const [apiKey, setApiKey] = useState('')
  const [status, setStatus] = useState('idle') // idle | loading | success | error
  const [result, setResult] = useState(null)
  const [errorMsg, setErrorMsg] = useState('')
  const fileInputRef = useRef(null)

  // ── Drag handlers
  const onDragOver = useCallback(e => { e.preventDefault(); setDragging(true) }, [])
  const onDragLeave = useCallback(() => setDragging(false), [])
  const onDrop = useCallback(e => {
    e.preventDefault()
    setDragging(false)
    const dropped = e.dataTransfer.files[0]
    if (dropped) validateAndSetFile(dropped)
  }, [])

  const validateAndSetFile = (f) => {
    const ext = f.name.split('.').pop().toLowerCase()
    if (!['csv', 'xlsx', 'xls'].includes(ext)) {
      setErrorMsg('Only .csv, .xlsx, and .xls files are supported.')
      setStatus('error')
      return
    }
    if (f.size > 10 * 1024 * 1024) {
      setErrorMsg('File must be under 10 MB.')
      setStatus('error')
      return
    }
    setFile(f)
    setStatus('idle')
    setErrorMsg('')
  }

  const handleFileChange = e => {
    if (e.target.files[0]) validateAndSetFile(e.target.files[0])
  }

  const reset = () => {
    setFile(null); setStatus('idle'); setResult(null); setErrorMsg('')
    if (fileInputRef.current) fileInputRef.current.value = ''
  }

  const handleSubmit = async () => {
    if (!file || !email) return
    setStatus('loading')
    setErrorMsg('')

    const form = new FormData()
    form.append('file', file)
    form.append('recipient_email', email)

    const headers = {}
    if (apiKey) headers['X-API-Key'] = apiKey

    try {
      const res = await fetch(`${API_BASE}/api/v1/analyze`, {
        method: 'POST',
        headers,
        body: form,
      })
      const data = await res.json()
      if (!res.ok) {
        throw new Error(data.detail || `Server error ${res.status}`)
      }
      setResult(data)
      setStatus('success')
    } catch (err) {
      setErrorMsg(err.message || 'An unexpected error occurred.')
      setStatus('error')
    }
  }

  const isValid = file && email && status !== 'loading'

  return (
    <div className="app">
      {/* ── Background grid ── */}
      <div className="bg-grid" aria-hidden="true"/>

      {/* ── Header ── */}
      <header className="header">
        <div className="header-inner">
          <span className="logo">
            <span className="logo-mark">R</span>
            <span className="logo-text">abbitt<span className="logo-ai"> AI</span></span>
          </span>
          <nav className="nav">
            <a href={`${API_BASE}/docs`} target="_blank" rel="noreferrer" className="nav-link">
              API Docs ↗
            </a>
          </nav>
        </div>
      </header>

      {/* ── Hero ── */}
      <main className="main">
        <div className="hero">
          <p className="hero-label">Sales Intelligence</p>
          <h1 className="hero-title">
            Upload. Analyse.<br/>
            <span className="hero-accent">Deliver.</span>
          </h1>
          <p className="hero-sub">
            Drop your Q1 sales CSV and we'll generate an executive-ready brief,
            delivered straight to your inbox via AI.
          </p>
        </div>

        {/* ── Card ── */}
        <div className={`card ${status === 'success' ? 'card--success' : ''}`}>
          {status === 'success' && result ? (
            <SuccessView result={result} onReset={reset}/>
          ) : (
            <UploadForm
              file={file}
              dragging={dragging}
              email={email}
              apiKey={apiKey}
              status={status}
              errorMsg={errorMsg}
              fileInputRef={fileInputRef}
              isValid={isValid}
              onDragOver={onDragOver}
              onDragLeave={onDragLeave}
              onDrop={onDrop}
              onFileChange={handleFileChange}
              onEmailChange={e => setEmail(e.target.value)}
              onApiKeyChange={e => setApiKey(e.target.value)}
              onSubmit={handleSubmit}
              onRemoveFile={reset}
              onBrowse={() => fileInputRef.current?.click()}
            />
          )}
        </div>

        {/* ── Feature pills ── */}
        {status !== 'success' && (
          <div className="features">
            {[
              ['🔒', 'Rate-limited & secured'],
              ['🤖', 'Gemini / Groq powered'],
              ['📧', 'Instant email delivery'],
              ['📊', 'CSV & Excel support'],
            ].map(([icon, label]) => (
              <span className="feature-pill" key={label}>
                {icon} {label}
              </span>
            ))}
          </div>
        )}
      </main>

      <footer className="footer">
        <span>© 2026 Rabbitt AI · Sales Insight Automator</span>
        <a href={`${API_BASE}/docs`} target="_blank" rel="noreferrer">Swagger Docs</a>
        <a href={`${API_BASE}/redoc`} target="_blank" rel="noreferrer">ReDoc</a>
      </footer>
    </div>
  )
}

// ── Upload Form ───────────────────────────────────────────────
function UploadForm({
  file, dragging, email, apiKey, status, errorMsg,
  fileInputRef, isValid,
  onDragOver, onDragLeave, onDrop, onFileChange,
  onEmailChange, onApiKeyChange, onSubmit, onRemoveFile, onBrowse,
}) {
  return (
    <div className="form">
      <div className="form-section">
        <label className="form-label">Sales Data File</label>

        <div
          className={`dropzone ${dragging ? 'dropzone--active' : ''} ${file ? 'dropzone--filled' : ''}`}
          onDragOver={onDragOver}
          onDragLeave={onDragLeave}
          onDrop={onDrop}
          onClick={!file ? onBrowse : undefined}
          role="button"
          tabIndex={0}
          onKeyDown={e => e.key === 'Enter' && !file && onBrowse()}
        >
          <input
            ref={fileInputRef}
            type="file"
            accept=".csv,.xlsx,.xls"
            className="file-input"
            onChange={onFileChange}
          />
          {file ? (
            <div className="file-chosen">
              <IconFile/>
              <div className="file-info">
                <span className="file-name">{file.name}</span>
                <span className="file-size">{(file.size / 1024).toFixed(1)} KB</span>
              </div>
              <button className="file-remove" onClick={e => { e.stopPropagation(); onRemoveFile() }} aria-label="Remove file">
                <IconX/>
              </button>
            </div>
          ) : (
            <div className="dropzone-prompt">
              <div className="dropzone-icon"><IconUpload/></div>
              <p className="dropzone-title">Drop your file here</p>
              <p className="dropzone-hint">or <span className="dropzone-browse">browse</span> · CSV, XLSX up to 10 MB</p>
            </div>
          )}
        </div>
      </div>

      <div className="form-row">
        <div className="form-section">
          <label className="form-label" htmlFor="email">
            <IconMail/> Recipient Email
          </label>
          <input
            id="email"
            className="form-input"
            type="email"
            placeholder="exec@company.com"
            value={email}
            onChange={onEmailChange}
            autoComplete="email"
          />
        </div>

        <div className="form-section">
          <label className="form-label" htmlFor="apikey">API Key <span className="form-optional">(optional in dev)</span></label>
          <input
            id="apikey"
            className="form-input"
            type="password"
            placeholder="sk-••••••••"
            value={apiKey}
            onChange={onApiKeyChange}
            autoComplete="off"
          />
        </div>
      </div>

      {status === 'error' && errorMsg && (
        <div className="alert alert--error" role="alert">
          <IconAlert/> {errorMsg}
        </div>
      )}

      <button
        className={`submit-btn ${status === 'loading' ? 'submit-btn--loading' : ''}`}
        onClick={onSubmit}
        disabled={!isValid}
      >
        {status === 'loading' ? (
          <><Spinner/> Generating brief…</>
        ) : (
          <>Generate &amp; Send Brief <IconArrow/></>
        )}
      </button>
    </div>
  )
}

// ── Success View ──────────────────────────────────────────────
function SuccessView({ result, onReset }) {
  return (
    <div className="success-view">
      <div className="success-icon"><IconCheck/></div>
      <h2 className="success-title">Brief Delivered!</h2>
      <p className="success-sub">
        Your AI-generated executive summary has been sent to{' '}
        <strong>{result.recipient}</strong>.
      </p>

      <div className="success-meta">
        <div className="meta-item">
          <span className="meta-label">File</span>
          <span className="meta-value">{result.filename}</span>
        </div>
        <div className="meta-item">
          <span className="meta-label">Records processed</span>
          <span className="meta-value">{result.rows.toLocaleString()}</span>
        </div>
      </div>

      {result.preview_summary && (
        <div className="preview-box">
          <p className="preview-label">Summary Preview</p>
          <p className="preview-text">{result.preview_summary}</p>
        </div>
      )}

      <button className="reset-btn" onClick={onReset}>
        Analyse another file
      </button>
    </div>
  )
}

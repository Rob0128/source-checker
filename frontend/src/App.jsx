import { useState } from 'react'
import './App.css'

function App() {
  const [url, setUrl] = useState('')
  const [file, setFile] = useState(null)
  const [result, setResult] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const analyze = async () => {
    setLoading(true)
    setError('')
    setResult(null)

    const formData = new FormData()
    if (file) {
      formData.append('file', file)
    } else if (url) {
      formData.append('url', url)
    } else {
      setError('Please provide a URL or upload a PDF')
      setLoading(false)
      return
    }

    try {
      const resp = await fetch('/api/analyze', { method: 'POST', body: formData })
      const data = await resp.json()
      if (data.error) {
        setError(data.error)
      } else {
        setResult(data)
      }
    } catch (e) {
      setError('Failed to connect to server')
    }
    setLoading(false)
  }

  return (
    <div className="app">
      <header>
        <h1>🔍 Source Checker</h1>
        <p>Analyze the credibility of any research paper's sources</p>
      </header>

      <div className="input-section">
        <div className="input-group">
          <label>Paper URL</label>
          <input
            type="text"
            placeholder="https://arxiv.org/abs/... or any paper URL"
            value={url}
            onChange={e => { setUrl(e.target.value); setFile(null) }}
          />
        </div>
        <div className="divider">OR</div>
        <div className="input-group">
          <label>Upload PDF</label>
          <input
            type="file"
            accept=".pdf"
            onChange={e => { setFile(e.target.files[0]); setUrl('') }}
          />
        </div>
        <button onClick={analyze} disabled={loading}>
          {loading ? 'Analyzing...' : 'Analyze Paper'}
        </button>
      </div>

      {error && <div className="error">{error}</div>}

      {result && (
        <div className="results">
          <div className="overall-score">
            <div className={`score-circle ${getScoreClass(result.overall_score)}`}>
              <span className="score-number">{result.overall_score}</span>
              <span className="score-label">/ 100</span>
            </div>
            <h2>Overall Credibility Score</h2>
          </div>

          {result.flags?.length > 0 && (
            <div className="flags">
              {result.flags.map((f, i) => <div key={i} className="flag">{f}</div>)}
            </div>
          )}

          {result.ai_analysis && (
            <div className="ai-analysis">
              <h3>🤖 AI Analysis</h3>
              <div className="analysis-content">
                {result.ai_analysis.split('\n').map((line, i) => (
                  <p key={i}>{line}</p>
                ))}
              </div>
            </div>
          )}

          <div className="stats-grid">
            <StatCard label="Total References" value={result.stats.total_references} />
            <StatCard label="Avg Source Year" value={result.stats.avg_year} />
            <StatCard label="Avg Citations" value={result.stats.avg_citations} />
            <StatCard label="Avg Credibility" value={result.stats.avg_credibility ? `${result.stats.avg_credibility}/100` : 'N/A'} />
            <StatCard label="Journals Found" value={result.stats.journals_found} />
            <StatCard label="Verified Sources" value={`${result.stats.verified_count}/${result.stats.total_references}`} />
          </div>

          {result.score_components && (
            <div className="components">
              <h3>Score Breakdown</h3>
              {Object.entries(result.score_components).map(([key, val]) => (
                <div key={key} className="component-bar">
                  <span className="comp-label">{formatLabel(key)}</span>
                  <div className="bar-bg">
                    <div className="bar-fill" style={{ width: `${val}%` }} />
                  </div>
                  <span className="comp-val">{Math.round(val)}</span>
                </div>
              ))}
            </div>
          )}

          <div className="references">
            <h3>References ({result.references.length})</h3>
            {result.references.map((ref, i) => (
              <RefCard key={i} ref_data={ref} />
            ))}
          </div>
        </div>
      )}
    </div>
  )
}

function StatCard({ label, value }) {
  return (
    <div className="stat-card">
      <div className="stat-value">{value ?? 'N/A'}</div>
      <div className="stat-label">{label}</div>
    </div>
  )
}

function RefCard({ ref_data }) {
  const r = ref_data
  return (
    <div className="ref-card">
      <div className="ref-header">
        <span className="ref-id">{r.id}</span>
        {r.credibility_score != null && (
          <span className={`ref-score ${getScoreClass(r.credibility_score)}`}>
            {Math.round(r.credibility_score)}/100
          </span>
        )}
      </div>
      <div className="ref-title">{r.title || 'Unknown title'}</div>
      {r.authors && <div className="ref-authors">{r.authors}</div>}
      <div className="ref-meta">
        {r.year && <span>📅 {r.year}</span>}
        {r.journal && <span>📰 {r.journal}</span>}
        {r.citation_count != null && <span>📊 {r.citation_count} citations</span>}
        {r.is_open_access && <span>🔓 Open Access</span>}
        {r.source_avg_year && <span>📚 Avg ref year: {r.source_avg_year}</span>}
      </div>
      {r.abstract && <div className="ref-abstract">{r.abstract}</div>}
      {r.url && <a href={r.url} target="_blank" rel="noreferrer" className="ref-link">View paper →</a>}
      {r.retracted && <div className="ref-retracted">⚠️ RETRACTED</div>}
    </div>
  )
}

function getScoreClass(score) {
  if (score >= 70) return 'score-good'
  if (score >= 40) return 'score-mid'
  return 'score-low'
}

function formatLabel(key) {
  return key.replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase())
}

export default App

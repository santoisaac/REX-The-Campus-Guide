import { useEffect, useRef, useState } from 'react'
import { askRex } from '../api.js'
import Markdown from './Markdown.jsx'

const EXAMPLES = [
  'What courses does Karunya offer and how do I apply?',
  'Where is the library at Karunya?',
  'Compare placements at RVCE and PES University',
  'What is the phone number of Christ University?',
]

// How many earlier messages to send for follow-up questions.
const HISTORY_SIZE = 6

export default function AskRex() {
  const [messages, setMessages] = useState([])
  const [question, setQuestion] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const logRef = useRef(null)

  useEffect(() => {
    const log = logRef.current
    if (log) log.scrollTop = log.scrollHeight
  }, [messages, loading])

  async function ask(q) {
    const text = q.trim()
    if (!text || loading) return
    const history = messages
      .slice(-HISTORY_SIZE)
      .map(m => ({ role: m.role, content: m.content }))
    setMessages(ms => [...ms, { role: 'user', content: text }])
    setQuestion('')
    setLoading(true)
    setError('')
    try {
      const res = await askRex(text, history)
      setMessages(ms => [...ms, {
        role: 'assistant',
        content: res.answer,
        source: res.source,
        sources: res.sources ?? [],
        notice: res.notice,
        campusId: res.places?.[0]?.campus_id,
      }])
    } catch (err) {
      setError(err.message)
      setMessages(ms => ms.slice(0, -1))
      setQuestion(text)
    } finally {
      setLoading(false)
    }
  }

  return (
    <section className="ask">
      <div className="ask-head">
        <h2>Ask REX</h2>
        {messages.length > 0 && (
          <button type="button" className="chip" onClick={() => setMessages([])} disabled={loading}>
            New chat
          </button>
        )}
      </div>
      <p className="muted ask-intro">
        Ask about courses, admissions, fees, placements, contacts or places on campus. REX searches the web
        and cites its sources.
      </p>

      {messages.length > 0 && (
        <div className="chat-log" ref={logRef} aria-live="polite">
          {messages.map((m, i) => (
            <div key={i} className={`msg msg-${m.role}`}>
              {m.role === 'user' ? (
                <p>{m.content}</p>
              ) : (
                <>
                  <Markdown text={m.content} />
                  {m.campusId && (
                    <a className="answer-link" href={`#/campus/${m.campusId}`}>Open campus map →</a>
                  )}
                  {m.sources.length > 0 && (
                    <div className="sources">
                      <span>Sources:</span>
                      {m.sources.slice(0, 6).map((s, j) => (
                        <a key={s.url} href={s.url} target="_blank" rel="noreferrer" title={s.title}>
                          {j + 1}. {s.title}
                        </a>
                      ))}
                    </div>
                  )}
                  {m.notice && <p className="msg-notice">{m.notice}</p>}
                  {m.source === 'web' && (
                    <p className="msg-notice">AI answer from web search: check important details like fees and dates with the college.</p>
                  )}
                </>
              )}
            </div>
          ))}
          {loading && <div className="msg msg-assistant msg-loading">Searching the web…</div>}
        </div>
      )}

      <form
        className="search-row"
        onSubmit={e => {
          e.preventDefault()
          ask(question)
        }}
      >
        <input
          type="text"
          placeholder={messages.length ? 'Ask a follow-up…' : 'Ask about a college…'}
          value={question}
          onChange={e => setQuestion(e.target.value)}
          maxLength={500}
          aria-label="Question for REX"
        />
        <button type="submit" className="btn btn-primary" disabled={loading || !question.trim()}>
          {loading ? 'Thinking…' : 'Ask'}
        </button>
      </form>

      {messages.length === 0 && (
        <div className="chips">
          {EXAMPLES.map(ex => (
            <button key={ex} type="button" className="chip" onClick={() => ask(ex)}>{ex}</button>
          ))}
        </div>
      )}

      {error && <p className="error">{error}</p>}
    </section>
  )
}

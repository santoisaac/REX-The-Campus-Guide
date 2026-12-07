import { useState } from 'react'
import { askRex } from '../api.js'

const EXAMPLES = ['What is the phone number of PES University?', 'Where is RVCE?', 'List all colleges']

export default function AskRex() {
  const [question, setQuestion] = useState('')
  const [answer, setAnswer] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  async function ask(q) {
    const text = q.trim()
    if (!text) return
    setQuestion(text)
    setLoading(true)
    setError('')
    try {
      setAnswer(await askRex(text))
    } catch (err) {
      setError(err.message)
      setAnswer(null)
    } finally {
      setLoading(false)
    }
  }

  return (
    <section className="ask">
      <h2>Ask REX</h2>
      <form
        className="search-row"
        onSubmit={e => {
          e.preventDefault()
          ask(question)
        }}
      >
        <input
          type="text"
          placeholder="Ask about a college…"
          value={question}
          onChange={e => setQuestion(e.target.value)}
          aria-label="Question for REX"
        />
        <button type="submit" className="btn btn-primary" disabled={loading}>
          {loading ? 'Thinking…' : 'Ask'}
        </button>
      </form>

      <div className="chips">
        {EXAMPLES.map(ex => (
          <button key={ex} type="button" className="chip" onClick={() => ask(ex)}>{ex}</button>
        ))}
      </div>

      {error && <p className="error">{error}</p>}
      {answer && (
        <div className="answer">
          <p>{answer.answer}</p>
          {answer.places?.length > 0 && (
            <a className="answer-link" href={`#/campus/${answer.places[0].campus_id}`}>Open campus map →</a>
          )}
          <span className="answer-source">
            {answer.source === 'gemini' ? 'Answered by Gemini' : 'Answered from the college list'}
          </span>
        </div>
      )}
    </section>
  )
}

// Minimal, safe Markdown for chat answers: paragraphs, bullet/numbered lists,
// headings, **bold**, *italic* and [links](https://…). Builds React elements,
// never raw HTML, so model output can't inject markup.

const INLINE = /(\*\*[^*]+\*\*|\[[^\]]+\]\(https?:\/\/[^)\s]+\)|\*[^*\s][^*]*\*|https?:\/\/[^\s)]+)/g

function inline(text, keyPrefix) {
  return text.split(INLINE).filter(Boolean).map((part, i) => {
    const key = `${keyPrefix}-${i}`
    if (part.startsWith('**') && part.endsWith('**')) return <strong key={key}>{part.slice(2, -2)}</strong>
    const link = part.match(/^\[([^\]]+)\]\((https?:\/\/[^)\s]+)\)$/)
    if (link) return <a key={key} href={link[2]} target="_blank" rel="noreferrer">{link[1]}</a>
    if (/^https?:\/\//.test(part)) return <a key={key} href={part} target="_blank" rel="noreferrer">{part}</a>
    if (part.length > 2 && part.startsWith('*') && part.endsWith('*')) return <em key={key}>{part.slice(1, -1)}</em>
    return part
  })
}

export default function Markdown({ text }) {
  const blocks = []
  let list = null

  const flushList = () => {
    if (list) blocks.push(list)
    list = null
  }

  text.split('\n').forEach((raw, i) => {
    const line = raw.trimEnd()
    const bullet = line.match(/^\s*[-*•]\s+(.*)$/)
    const numbered = line.match(/^\s*\d+[.)]\s+(.*)$/)
    if (bullet || numbered) {
      const type = bullet ? 'ul' : 'ol'
      if (!list || list.type !== type) {
        flushList()
        list = { type, items: [] }
      }
      list.items.push(inline((bullet ?? numbered)[1], `li${i}`))
      return
    }
    flushList()
    if (!line.trim()) return
    const heading = line.match(/^#{1,6}\s+(.*)$/)
    blocks.push({ type: heading ? 'h' : 'p', content: inline(heading ? heading[1] : line, `p${i}`) })
  })
  flushList()

  return (
    <div className="markdown">
      {blocks.map((b, i) => {
        if (b.type === 'ul' || b.type === 'ol') {
          const List = b.type
          return <List key={i}>{b.items.map((item, j) => <li key={j}>{item}</li>)}</List>
        }
        if (b.type === 'h') return <p key={i}><strong>{b.content}</strong></p>
        return <p key={i}>{b.content}</p>
      })}
    </div>
  )
}

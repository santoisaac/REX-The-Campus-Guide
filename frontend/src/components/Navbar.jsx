export default function Navbar({ count }) {
  return (
    <header className="navbar">
      <div className="brand">
        <span className="brand-logo" aria-hidden="true">🐶</span>
        <div>
          <div className="brand-name">REX</div>
          <div className="brand-tag">The Campus Guide</div>
        </div>
      </div>
      {count != null && (
        <span className="navbar-meta">{count} {count === 1 ? 'college' : 'colleges'}</span>
      )}
    </header>
  )
}

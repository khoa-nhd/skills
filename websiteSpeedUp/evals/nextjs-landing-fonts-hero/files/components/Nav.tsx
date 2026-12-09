export default function Nav() {
  return (
    <header className="nav">
      <a href="/" className="nav__logo">BrightDesk</a>
      <nav>
        <a href="/features">Features</a>
        <a href="/pricing">Pricing</a>
        <a href="/customers">Customers</a>
        <a href="/blog">Blog</a>
        <a href="/login">Log in</a>
      </nav>
    </header>
  );
}

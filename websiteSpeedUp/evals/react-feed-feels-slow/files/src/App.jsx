import { useState } from 'react';
import Feed from './Feed.jsx';

const TABS = [
  { id: 'home', label: 'Home' },
  { id: 'explore', label: 'Explore' },
  { id: 'saved', label: 'Saved' },
];

export default function App() {
  const [tab, setTab] = useState('home');

  return (
    <div className="app">
      <header className="topbar">
        <h1>PixelFeed</h1>
        <nav className="tabs" role="tablist">
          {TABS.map((t) => (
            <button
              key={t.id}
              role="tab"
              aria-selected={tab === t.id}
              className={tab === t.id ? 'tab tab--active' : 'tab'}
              onClick={() => setTab(t.id)}
            >
              {t.label}
            </button>
          ))}
        </nav>
      </header>
      <main>
        {tab === 'home' && <Feed />}
        {tab === 'explore' && <p className="empty">Explore is coming soon.</p>}
        {tab === 'saved' && <p className="empty">Nothing saved yet.</p>}
      </main>
    </div>
  );
}

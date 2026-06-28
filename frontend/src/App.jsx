import React, { useState, useEffect } from 'react';
import { Search, Globe, Clock, DownloadCloud, Wifi, WifiOff } from 'lucide-react';
import './index.css';

const API_BASE = 'http://localhost:8000';

function App() {
  const [sites, setSites] = useState([]);
  const [url, setUrl] = useState('');
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [isOfflineMode, setIsOfflineMode] = useState(false);

  const fetchSites = async () => {
    try {
      const res = await fetch(`${API_BASE}/api/sites`);
      if (res.ok) {
        const data = await res.json();
        setSites(data);
      }
    } catch (err) {
      console.error("Failed to fetch sites:", err);
    }
  };

  const fetchProxyStatus = async () => {
    try {
      const res = await fetch(`${API_BASE}/api/proxy/status`);
      if (res.ok) {
        const data = await res.json();
        setIsOfflineMode(data.offline_mode);
      }
    } catch (err) {
      console.error("Failed to fetch proxy status:", err);
    }
  };

  useEffect(() => {
    fetchSites();
    fetchProxyStatus();
    // Poll every 5 seconds
    const interval = setInterval(() => {
      fetchSites();
      fetchProxyStatus();
    }, 5000);
    return () => clearInterval(interval);
  }, []);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!url) return;
    
    setIsSubmitting(true);
    try {
      await fetch(`${API_BASE}/api/crawl`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ url })
      });
      setUrl('');
      setTimeout(fetchSites, 1000);
    } catch (err) {
      console.error("Failed to submit crawl:", err);
    } finally {
      setIsSubmitting(false);
    }
  };

  const toggleOfflineMode = async () => {
    try {
      const res = await fetch(`${API_BASE}/api/proxy/toggle`, { method: 'POST' });
      if (res.ok) {
        const data = await res.json();
        setIsOfflineMode(data.offline_mode);
      }
    } catch (err) {
      console.error("Failed to toggle proxy:", err);
    }
  };

  const formatDate = (dateString) => {
    const d = new Date(dateString);
    return d.toLocaleDateString() + ' ' + d.toLocaleTimeString([], {hour: '2-digit', minute:'2-digit'});
  };

  return (
    <div className="app-container">
      <header className="app-header" style={{ position: 'relative' }}>
        <div style={{ position: 'absolute', right: 0, top: 0, display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
          <span style={{ fontSize: '0.875rem', color: isOfflineMode ? '#ef4444' : '#10b981' }}>
            {isOfflineMode ? 'Offline (Replay)' : 'Online (Record)'}
          </span>
          <button 
            onClick={toggleOfflineMode}
            style={{ 
              background: 'transparent', border: 'none', cursor: 'pointer', 
              color: isOfflineMode ? '#ef4444' : '#10b981'
            }}
          >
            {isOfflineMode ? <WifiOff size={24} /> : <Wifi size={24} />}
          </button>
        </div>

        <h1 className="app-title">NoNet</h1>
        <p className="app-subtitle">Your personal offline web cache</p>
      </header>

      <form className="input-section" onSubmit={handleSubmit}>
        <input 
          type="url" 
          className="url-input glass-panel" 
          placeholder="Paste URL to cache (e.g. https://wikipedia.org)"
          value={url}
          onChange={(e) => setUrl(e.target.value)}
          required
        />
        <button type="submit" className="submit-btn" disabled={isSubmitting}>
          {isSubmitting ? <div className="spinner"></div> : <DownloadCloud size={20} />}
          <span>Cache Now</span>
        </button>
      </form>

      <main className="sites-grid">
        {sites.map((site) => (
          <a 
            key={site.id} 
            href={`${API_BASE}${site.local_path}`} 
            target="_blank" 
            rel="noopener noreferrer"
            className="site-card glass-panel"
          >
            <div className="site-title">{site.title}</div>
            <div className="site-url">
              <Globe size={14} style={{display: 'inline', marginRight: '4px', verticalAlign: 'middle'}}/>
              {site.url}
            </div>
            
            <div className="site-meta">
              <span>
                <Clock size={12} style={{display: 'inline', marginRight: '4px', verticalAlign: 'middle'}}/>
                {formatDate(site.crawled_at)}
              </span>
              <span>Offline Ready</span>
            </div>
          </a>
        ))}
        
        {sites.length === 0 && (
          <div style={{gridColumn: '1 / -1', textAlign: 'center', color: 'var(--text-secondary)', padding: '3rem'}}>
            <Globe size={48} style={{opacity: 0.2, margin: '0 auto 1rem auto', display: 'block'}} />
            <p>No sites cached yet. Paste a URL above to get started!</p>
          </div>
        )}
      </main>
    </div>
  );
}

export default App;

import React, { useState } from 'react';
import axios from 'axios';
import {
  Search, Square, BrainCircuit, Network, Users, List,
  Activity, ShieldAlert, Zap, FileText, ChevronRight,
  Link as LinkIcon, Sparkles, Eye
} from 'lucide-react';
import { HashLoader } from 'react-spinners';
import NetworkGraph from './components/NetworkGraph';
import ClusterCard from './components/ClusterCard';
import EvidencePanel from './components/EvidencePanel';
import './index.css';

const API_URL = 'http://localhost:8000/api';

function App() {
  // Input state
  const [usernamesInput, setUsernamesInput] = useState('');
  const [apiKey, setApiKey] = useState('');
  const [provider, setProvider] = useState('gemini');
  const [maxSites, setMaxSites] = useState('');

  const PROVIDERS = {
    gemini: { label: 'Google Gemini', placeholder: 'AIzaSy...', hint: 'Free tier available — uses gemini-2.0-flash-lite' },
    openrouter: { label: 'OpenRouter', placeholder: 'sk-or-...', hint: 'Free models available (Llama, Mistral)' },
    groq: { label: 'Groq', placeholder: 'gsk_...', hint: 'Fast inference — free tier with generous limits' },
    openai: { label: 'OpenAI', placeholder: 'sk-...', hint: 'Uses gpt-4o-mini' },
  };

  // UI state
  const [loading, setLoading] = useState(false);
  const [loadingMessage, setLoadingMessage] = useState('');
  const [results, setResults] = useState(null);
  const [error, setError] = useState('');
  const [activeTab, setActiveTab] = useState('graph');
  const [selectedPair, setSelectedPair] = useState(null);

  const parseUsernames = (input) => {
    return input
      .split(/[,\n]+/)
      .map(u => u.trim())
      .filter(u => u.length > 0);
  };

  const handleSearch = async (e) => {
    e.preventDefault();
    const usernames = parseUsernames(usernamesInput);
    if (usernames.length === 0) return;

    setLoading(true);
    setLoadingMessage('Deploying Sherlock & Maigret agents...');
    setError('');
    setResults(null);
    setSelectedPair(null);

    try {
      const response = await axios.post(`${API_URL}/analyze`, {
        usernames,
        api_key: apiKey,
        provider,
        max_sites: maxSites ? parseInt(maxSites) : null,
      });

      setResults(response.data);
      setActiveTab('graph');
    } catch (err) {
      setError(err.response?.data?.detail || 'An error occurred during analysis.');
    } finally {
      setLoading(false);
      setLoadingMessage('');
    }
  };

  const handleDemo = async () => {
    setLoading(true);
    setLoadingMessage('Loading demo data...');
    setError('');
    setResults(null);
    setSelectedPair(null);

    try {
      const response = await axios.get(`${API_URL}/demo`);
      setResults(response.data);
      setActiveTab('graph');
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to load demo data.');
    } finally {
      setLoading(false);
      setLoadingMessage('');
    }
  };

  const handleStop = async () => {
    setLoading(false);
    setError('Analysis stopped manually.');
  };

  // Derived data
  const profilesByUsername = results?.profiles_by_username || {};
  const algorithmicAnalysis = results?.algorithmic_analysis || {};
  const llmAnalysis = results?.llm_analysis || {};
  const pairs = algorithmicAnalysis.pairs || [];
  const clusters = llmAnalysis.clusters?.length > 0
    ? llmAnalysis.clusters
    : algorithmicAnalysis.clusters || [];
  const totalProfiles = Object.values(profilesByUsername)
    .reduce((sum, profiles) => sum + profiles.length, 0);

  return (
    <div className="app-container">
      {/* Header */}
      <header className="header glass-panel">
        <div className="header-content">
          <div className="header-icon-row">
            <BrainCircuit size={36} className="header-icon" />
            <div>
              <h1>CognitOS <span className="accent-text">Identity Nexus</span></h1>
              <p className="header-subtitle">Multi-Identity OSINT Correlation Engine</p>
            </div>
          </div>
          <div className="header-badges">
            <span className="tech-badge"><Sparkles size={14} /> LLM-Enhanced</span>
            <span className="tech-badge"><Network size={14} /> Cross-Identity</span>
          </div>
        </div>
      </header>

      <main className="main-layout">
        {/* Sidebar */}
        <aside className="sidebar glass-panel">
          <h2><Activity size={18} /> Investigation Parameters</h2>

          <form onSubmit={handleSearch} className="sidebar-form">
            <div className="form-group">
              <label>Target Usernames</label>
              <textarea
                placeholder={"johndoe123\njdoe_dev\nxgamer_wolf99"}
                value={usernamesInput}
                onChange={(e) => setUsernamesInput(e.target.value)}
                rows={4}
                disabled={loading}
                className="username-textarea"
              />
              <span className="form-hint">One per line, or comma-separated (max 5)</span>
            </div>

            <div className="form-group">
              <label>LLM Provider <span className="optional">(for AI analysis)</span></label>
              <select
                value={provider}
                onChange={(e) => setProvider(e.target.value)}
                disabled={loading}
                className="provider-select"
              >
                {Object.entries(PROVIDERS).map(([key, cfg]) => (
                  <option key={key} value={key}>{cfg.label}</option>
                ))}
              </select>
              <span className="form-hint">{PROVIDERS[provider]?.hint}</span>
            </div>

            <div className="form-group">
              <label>{PROVIDERS[provider]?.label} API Key <span className="optional">(optional)</span></label>
              <input
                type="password"
                placeholder={PROVIDERS[provider]?.placeholder}
                value={apiKey}
                onChange={(e) => setApiKey(e.target.value)}
                disabled={loading}
              />
            </div>

            <div className="form-group">
              <label>Max Sites per Username <span className="optional">(optional)</span></label>
              <input
                type="number"
                placeholder="50"
                value={maxSites}
                onChange={(e) => setMaxSites(e.target.value)}
                disabled={loading}
              />
            </div>

            <div className="button-group">
              {loading ? (
                <button type="button" className="btn btn-stop" onClick={handleStop}>
                  <Square size={18} /> Stop
                </button>
              ) : (
                <button
                  type="submit"
                  className="btn btn-primary"
                  disabled={parseUsernames(usernamesInput).length === 0}
                >
                  <Search size={18} /> Launch Investigation
                </button>
              )}
            </div>
          </form>

          <div className="sidebar-divider"></div>

          <button
            className="btn btn-demo"
            onClick={handleDemo}
            disabled={loading}
          >
            <Zap size={18} /> Instant Demo
          </button>
          <span className="form-hint" style={{ textAlign: 'center' }}>
            Pre-computed results — no tools needed
          </span>
        </aside>

        {/* Main Content */}
        <section className="content-area">
          {/* Error */}
          {error && (
            <div className="alert alert-error glass-panel">
              <ShieldAlert size={22} />
              <span>{error}</span>
            </div>
          )}

          {/* Loading */}
          {loading && (
            <div className="loading-state glass-panel">
              <HashLoader color="#818cf8" size={56} />
              <div className="loading-text">{loadingMessage}</div>
              <div className="loading-sub">This may take 1-3 minutes per username...</div>
            </div>
          )}

          {/* Empty state */}
          {!loading && !results && !error && (
            <div className="empty-state glass-panel">
              <div className="empty-icon-container">
                <Network size={72} strokeWidth={1} className="empty-icon" />
              </div>
              <h2>Cross-Identity Correlation Engine</h2>
              <p>Enter multiple usernames to discover hidden connections between online identities.</p>
              <div className="feature-cards">
                <div className="feature-card">
                  <Search size={24} />
                  <h4>OSINT Scanning</h4>
                  <p>Sherlock & Maigret scan hundreds of platforms simultaneously</p>
                </div>
                <div className="feature-card">
                  <BrainCircuit size={24} />
                  <h4>AI Correlation</h4>
                  <p>Algorithmic + LLM analysis to find identity links</p>
                </div>
                <div className="feature-card">
                  <Network size={24} />
                  <h4>Visual Graph</h4>
                  <p>Interactive network visualization of identity connections</p>
                </div>
              </div>
            </div>
          )}

          {/* Results */}
          {results && (
            <>
              {/* Stats Bar */}
              <div className="stats-bar glass-panel">
                <div className="stat-item">
                  <span className="stat-value">{Object.keys(profilesByUsername).length}</span>
                  <span className="stat-label">Usernames</span>
                </div>
                <div className="stat-item">
                  <span className="stat-value">{totalProfiles}</span>
                  <span className="stat-label">Profiles Found</span>
                </div>
                <div className="stat-item">
                  <span className="stat-value">{clusters.length}</span>
                  <span className="stat-label">Identity Clusters</span>
                </div>
                <div className="stat-item">
                  <span className="stat-value">{pairs.length}</span>
                  <span className="stat-label">Pair Analyses</span>
                </div>
              </div>

              {/* LLM Narrative */}
              {llmAnalysis.narrative && (
                <div className="narrative-card glass-panel">
                  <div className="narrative-header">
                    <BrainCircuit size={22} />
                    <h3>Intelligence Summary</h3>
                    {llmAnalysis.llm_available && (
                      <span className="llm-badge"><Sparkles size={12} /> {llmAnalysis.provider || 'AI-Enhanced'}</span>
                    )}
                  </div>
                  <div className="narrative-text">
                    {llmAnalysis.narrative.split('\n').map((paragraph, i) => (
                      paragraph.trim() ? <p key={i}>{paragraph}</p> : null
                    ))}
                  </div>
                </div>
              )}

              {/* Subject Dossiers */}
              {llmAnalysis.subject_dossiers && Object.keys(llmAnalysis.subject_dossiers).length > 0 && (
                <div className="dossiers-section">
                  <h3 className="dossiers-title"><FileText size={18} /> Subject Dossiers</h3>
                  <div className="dossiers-grid">
                    {Object.entries(llmAnalysis.subject_dossiers).map(([username, dossier]) => (
                      <div key={username} className="dossier-card glass-panel">
                        <div className="dossier-header">
                          <span className="dossier-username">{username}</span>
                          <span className="dossier-platform-count">{dossier.platforms_count || '?'} platforms</span>
                        </div>
                        {dossier.known_names?.length > 0 && (
                          <div className="dossier-field">
                            <span className="dossier-label">Known Names</span>
                            <span className="dossier-value">{dossier.known_names.join(', ')}</span>
                          </div>
                        )}
                        {dossier.location && (
                          <div className="dossier-field">
                            <span className="dossier-label">Location</span>
                            <span className="dossier-value">{dossier.location}</span>
                          </div>
                        )}
                        {dossier.bio_summary && (
                          <div className="dossier-field">
                            <span className="dossier-label">Bio Summary</span>
                            <span className="dossier-value">{dossier.bio_summary}</span>
                          </div>
                        )}
                        {dossier.account_age && (
                          <div className="dossier-field">
                            <span className="dossier-label">Account Age</span>
                            <span className="dossier-value">{dossier.account_age}</span>
                          </div>
                        )}
                        {dossier.interests?.length > 0 && (
                          <div className="dossier-field">
                            <span className="dossier-label">Interests</span>
                            <div className="dossier-tags">
                              {dossier.interests.map(i => <span key={i} className="dossier-tag">{i}</span>)}
                            </div>
                          </div>
                        )}
                        {dossier.professional_indicators && (
                          <div className="dossier-field">
                            <span className="dossier-label">Professional Indicators</span>
                            <span className="dossier-value">{dossier.professional_indicators}</span>
                          </div>
                        )}
                        {dossier.notable_metadata && (
                          <div className="dossier-field">
                            <span className="dossier-label">Notable Metadata</span>
                            <span className="dossier-value notable">{dossier.notable_metadata}</span>
                          </div>
                        )}
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Tab Navigation */}
              <div className="tab-nav">
                <button
                  className={`tab-btn ${activeTab === 'graph' ? 'active' : ''}`}
                  onClick={() => setActiveTab('graph')}
                >
                  <Network size={16} /> Network Graph
                </button>
                <button
                  className={`tab-btn ${activeTab === 'clusters' ? 'active' : ''}`}
                  onClick={() => setActiveTab('clusters')}
                >
                  <Users size={16} /> Identity Clusters
                </button>
                <button
                  className={`tab-btn ${activeTab === 'profiles' ? 'active' : ''}`}
                  onClick={() => setActiveTab('profiles')}
                >
                  <List size={16} /> All Profiles
                </button>
              </div>

              {/* Tab Content */}
              <div className="tab-content glass-panel">
                {/* Graph Tab */}
                {activeTab === 'graph' && (
                  <div className="graph-tab">
                    <NetworkGraph
                      pairs={pairs}
                      clusters={clusters}
                      profilesByUsername={profilesByUsername}
                      onSelectPair={(pair) => setSelectedPair(pair)}
                      onSelectCluster={() => setActiveTab('clusters')}
                    />
                    <p className="graph-hint">
                      <Eye size={14} /> Click nodes or edges for details • Drag nodes to rearrange
                    </p>
                  </div>
                )}

                {/* Clusters Tab */}
                {activeTab === 'clusters' && (
                  <div className="clusters-tab">
                    {clusters.length > 0 ? (
                      <div className="clusters-grid">
                        {clusters.map((cluster, i) => (
                          <ClusterCard
                            key={i}
                            cluster={cluster}
                            index={i}
                            profilesByUsername={profilesByUsername}
                            onSelect={() => {}}
                          />
                        ))}
                      </div>
                    ) : (
                      <div className="empty-tab">
                        <Users size={48} opacity={0.3} />
                        <p>No identity clusters found.</p>
                      </div>
                    )}

                    {/* Pairwise Analysis Table */}
                    {pairs.length > 0 && (
                      <div className="pairs-section">
                        <h3><FileText size={18} /> Pairwise Correlation Scores</h3>
                        <div className="pairs-table">
                          <div className="pair-row pair-header">
                            <span>Username A</span>
                            <span>Username B</span>
                            <span>Confidence</span>
                            <span>Details</span>
                          </div>
                          {pairs.map((pair, i) => (
                            <div
                              key={i}
                              className={`pair-row pair-data pair-${pair.composite_score >= 0.6 ? 'high' : pair.composite_score >= 0.35 ? 'med' : 'low'}`}
                              onClick={() => setSelectedPair(pair)}
                            >
                              <span className="pair-username">{pair.username_a}</span>
                              <span className="pair-username">{pair.username_b}</span>
                              <span className={`pair-score score-${pair.composite_score >= 0.6 ? 'high' : pair.composite_score >= 0.35 ? 'med' : 'low'}`}>
                                {(pair.composite_score * 100).toFixed(0)}%
                              </span>
                              <button className="pair-detail-btn">
                                <ChevronRight size={16} />
                              </button>
                            </div>
                          ))}
                        </div>
                      </div>
                    )}
                  </div>
                )}

                {/* Profiles Tab */}
                {activeTab === 'profiles' && (
                  <div className="profiles-tab">
                    {Object.entries(profilesByUsername).map(([username, profiles]) => (
                      <div key={username} className="username-section">
                        <h3 className="username-heading">
                          <span className="username-dot"></span>
                          {username}
                          <span className="profile-count-badge">{profiles.length} profiles</span>
                        </h3>
                        <div className="profiles-grid">
                          {profiles.map((profile, idx) => (
                            <a
                              href={profile.url}
                              target="_blank"
                              rel="noopener noreferrer"
                              className="profile-card"
                              key={idx}
                            >
                              <div className="profile-card-header">
                                <div className="platform-icon">
                                  <LinkIcon size={16} />
                                </div>
                                <div>
                                  <h4 className="platform-name">{profile.platform}</h4>
                                  <span className="profile-source">via {profile.source}</span>
                                </div>
                              </div>
                              <div className="profile-url">{profile.url}</div>
                            </a>
                          ))}
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </>
          )}
        </section>
      </main>

      {/* Evidence Panel Overlay */}
      {selectedPair && (
        <EvidencePanel
          pair={selectedPair}
          llmPair={results?.llm_analysis?.enhanced_pairs?.find(ep =>
            (ep.username_a === selectedPair?.username_a && ep.username_b === selectedPair?.username_b) ||
            (ep.username_a === selectedPair?.username_b && ep.username_b === selectedPair?.username_a)
          )}
          onClose={() => setSelectedPair(null)}
        />
      )}
    </div>
  );
}

export default App;

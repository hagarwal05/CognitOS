import React from 'react';
import { X, BarChart3, Fingerprint, Globe, Users, FileText } from 'lucide-react';

/**
 * Evidence Panel — slide-out detail panel showing correlation evidence
 * for a selected username pair.
 */

const EvidencePanel = ({ pair, onClose }) => {
  if (!pair) return null;

  const signals = pair.signals || {};
  const usernameSim = signals.username_similarity || {};
  const platformOverlap = signals.platform_overlap || {};
  const behavioral = signals.behavioral_fingerprint || {};
  const metadata = signals.metadata_crossref || {};

  const renderSignalBar = (label, score, icon) => (
    <div className="signal-row">
      <div className="signal-label">
        {icon}
        <span>{label}</span>
      </div>
      <div className="signal-bar-container">
        <div 
          className={`signal-bar signal-bar-${score >= 0.6 ? 'high' : score >= 0.35 ? 'med' : 'low'}`}
          style={{ width: `${Math.max(score * 100, 4)}%` }}
        ></div>
      </div>
      <span className="signal-score">{(score * 100).toFixed(0)}%</span>
    </div>
  );

  return (
    <div className="evidence-overlay" onClick={onClose}>
      <div className="evidence-panel glass-panel" onClick={e => e.stopPropagation()}>
        <div className="evidence-header">
          <h3>
            <Fingerprint size={20} />
            Correlation Evidence
          </h3>
          <button className="close-btn" onClick={onClose}>
            <X size={20} />
          </button>
        </div>

        <div className="evidence-pair-title">
          <span className="pair-username">{pair.username_a}</span>
          <span className="pair-connector">↔</span>
          <span className="pair-username">{pair.username_b}</span>
        </div>

        <div className={`composite-score composite-${pair.composite_score >= 0.6 ? 'high' : pair.composite_score >= 0.35 ? 'med' : 'low'}`}>
          <span className="composite-label">Composite Score</span>
          <span className="composite-value">{(pair.composite_score * 100).toFixed(0)}%</span>
        </div>

        <div className="signals-section">
          <h4>Signal Breakdown</h4>
          {renderSignalBar('Username Similarity', usernameSim.score || 0, <FileText size={16} />)}
          {renderSignalBar('Platform Overlap', platformOverlap.score || 0, <Globe size={16} />)}
          {renderSignalBar('Behavioral Fingerprint', behavioral.score || 0, <BarChart3 size={16} />)}
          {renderSignalBar('Metadata Cross-Reference', metadata.score || 0, <Users size={16} />)}
        </div>

        {/* Username Analysis Details */}
        {(usernameSim.shared_tokens?.length > 0 || usernameSim.lcs) && (
          <div className="evidence-detail-section">
            <h4><FileText size={16} /> Username Analysis</h4>
            {usernameSim.shared_tokens?.length > 0 && (
              <div className="detail-item">
                <span className="detail-label">Shared Tokens:</span>
                <div className="detail-tags">
                  {usernameSim.shared_tokens.map(t => (
                    <span key={t} className="detail-tag">{t}</span>
                  ))}
                </div>
              </div>
            )}
            {usernameSim.lcs && usernameSim.lcs.length >= 3 && (
              <div className="detail-item">
                <span className="detail-label">Longest Common Substring:</span>
                <code className="detail-code">{usernameSim.lcs}</code>
              </div>
            )}
          </div>
        )}

        {/* Platform Overlap Details */}
        {platformOverlap.shared_platforms?.length > 0 && (
          <div className="evidence-detail-section">
            <h4><Globe size={16} /> Shared Platforms ({platformOverlap.shared_platforms.length})</h4>
            <div className="detail-tags">
              {platformOverlap.shared_platforms.map(p => (
                <span key={p} className="detail-tag platform">{p}</span>
              ))}
            </div>
            {platformOverlap.niche_shared?.length > 0 && (
              <div className="detail-item" style={{ marginTop: '0.5rem' }}>
                <span className="detail-label niche">Niche platforms (higher weight):</span>
                <div className="detail-tags">
                  {platformOverlap.niche_shared.map(p => (
                    <span key={p} className="detail-tag niche">{p}</span>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}

        {/* Behavioral Fingerprint Details */}
        {behavioral.shared_categories?.length > 0 && (
          <div className="evidence-detail-section">
            <h4><BarChart3 size={16} /> Behavioral Categories</h4>
            <div className="detail-tags">
              {behavioral.shared_categories.map(c => (
                <span key={c} className="detail-tag category">{c}</span>
              ))}
            </div>
          </div>
        )}

        {/* All Evidence */}
        {pair.evidence?.length > 0 && (
          <div className="evidence-detail-section">
            <h4>Evidence Summary</h4>
            <ul className="evidence-list">
              {pair.evidence.map((e, i) => (
                <li key={i}>{e}</li>
              ))}
            </ul>
          </div>
        )}
      </div>
    </div>
  );
};

export default EvidencePanel;

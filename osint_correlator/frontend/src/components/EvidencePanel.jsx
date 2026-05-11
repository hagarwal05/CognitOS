import React from 'react';
import { X, Fingerprint, AlertTriangle, CheckCircle, Link as LinkIcon } from 'lucide-react';

/**
 * Evidence Panel — slide-out detail panel showing profile-level
 * correlation evidence for a selected username pair.
 */

const EvidencePanel = ({ pair, onClose }) => {
  if (!pair) return null;

  const signals = pair.signals || {};
  const profileMatches = signals.profile_matches || {};
  const platformOverlap = signals.platform_overlap || {};
  const topMatches = profileMatches.top_matches || [];

  const scoreLevel = (s) => s >= 0.5 ? 'high' : s >= 0.25 ? 'med' : 'low';

  return (
    <div className="evidence-overlay" onClick={onClose}>
      <div className="evidence-panel glass-panel" onClick={e => e.stopPropagation()}>
        <div className="evidence-header">
          <h3>
            <Fingerprint size={20} />
            Profile-Level Evidence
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

        <div className={`composite-score composite-${scoreLevel(pair.composite_score)}`}>
          <span className="composite-label">Identity Match Score</span>
          <span className="composite-value">{(pair.composite_score * 100).toFixed(0)}%</span>
        </div>

        {/* Profile Match Summary */}
        <div className="match-summary">
          <div className="match-stat">
            <CheckCircle size={16} className="stat-icon-green" />
            <span>{profileMatches.num_strong || 0} strong profile matches</span>
          </div>
          <div className="match-stat">
            <LinkIcon size={16} className="stat-icon-blue" />
            <span>{profileMatches.num_total || 0} total cross-profile comparisons</span>
          </div>
          {platformOverlap.overlapping?.length > 0 && (
            <div className="match-stat">
              <AlertTriangle size={16} className="stat-icon-amber" />
              <span>{platformOverlap.overlapping.length} shared platforms (penalty applied)</span>
            </div>
          )}
        </div>

        {/* Top Profile-Level Matches */}
        {topMatches.length > 0 && (
          <div className="evidence-detail-section">
            <h4>Top Profile Matches</h4>
            <div className="profile-matches-list">
              {topMatches.map((match, i) => (
                <div key={i} className={`profile-match-card match-${scoreLevel(match.score)}`}>
                  <div className="match-header">
                    <span className="match-profiles">
                      {match.profile_a} <span className="match-arrow">↔</span> {match.profile_b}
                    </span>
                    <span className={`match-score score-${scoreLevel(match.score)}`}>
                      {(match.score * 100).toFixed(0)}%
                    </span>
                  </div>
                  {match.evidence?.length > 0 && (
                    <ul className="match-evidence">
                      {match.evidence.map((e, j) => (
                        <li key={j}>{e}</li>
                      ))}
                    </ul>
                  )}
                  {match.signals && Object.keys(match.signals).length > 0 && (
                    <div className="match-signals">
                      {Object.entries(match.signals).map(([key, val]) => (
                        <span key={key} className={`signal-pill ${val < 0 ? 'negative' : val >= 0.7 ? 'strong' : 'weak'}`}>
                          {key.replace(/_/g, ' ')}: {typeof val === 'number' ? (val < 0 ? val.toFixed(2) : (val * 100).toFixed(0) + '%') : val}
                        </span>
                      ))}
                    </div>
                  )}
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Platform Overlap Warning */}
        {platformOverlap.overlapping?.length > 0 && (
          <div className="evidence-detail-section">
            <h4><AlertTriangle size={16} /> Platform Overlap (Negative Signal)</h4>
            <p className="overlap-note">Both usernames have accounts on these platforms — this makes it less likely they're the same person:</p>
            <div className="detail-tags">
              {platformOverlap.overlapping.map(p => (
                <span key={p} className="detail-tag warning">{p}</span>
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

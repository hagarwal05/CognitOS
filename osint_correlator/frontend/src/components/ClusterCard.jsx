import React from 'react';
import { Users, Shield, AlertTriangle, CheckCircle, Link as LinkIcon } from 'lucide-react';

/**
 * Identity Cluster Card — shows a group of usernames that likely
 * belong to the same person, with confidence gauge and evidence.
 */

const ClusterCard = ({ cluster, index, profilesByUsername, onSelect }) => {
  const confidence = cluster.confidence || 0;
  const members = cluster.members || [];
  const evidence = cluster.evidence || [];
  const label = cluster.label || `Identity Cluster ${index + 1}`;
  const reasoning = cluster.reasoning || '';

  const getConfidenceLevel = (score) => {
    if (score >= 0.7) return { class: 'high', label: 'High Confidence', icon: <CheckCircle size={16} /> };
    if (score >= 0.4) return { class: 'med', label: 'Medium Confidence', icon: <AlertTriangle size={16} /> };
    return { class: 'low', label: 'Low Confidence', icon: <Shield size={16} /> };
  };

  const level = getConfidenceLevel(confidence);

  // Count total profiles across all members
  const totalProfiles = members.reduce((sum, m) => {
    return sum + ((profilesByUsername && profilesByUsername[m]) || []).length;
  }, 0);

  // Find shared platforms across members
  const getSharedPlatforms = () => {
    if (members.length < 2 || !profilesByUsername) return [];
    const platformSets = members.map(m => 
      new Set((profilesByUsername[m] || []).map(p => p.platform.toLowerCase()))
    );
    const shared = [...platformSets[0]].filter(p => 
      platformSets.every(set => set.has(p))
    );
    return shared.slice(0, 8);
  };

  const sharedPlatforms = getSharedPlatforms();

  return (
    <div 
      className={`cluster-card glass-panel cluster-${level.class}`}
      onClick={() => onSelect && onSelect(cluster)}
    >
      <div className="cluster-header">
        <div className="cluster-title-row">
          <Users size={20} />
          <h3 className="cluster-label">{label}</h3>
        </div>
        <div className={`confidence-gauge confidence-${level.class}`}>
          <div className="gauge-fill" style={{ width: `${confidence * 100}%` }}></div>
          <span className="gauge-text">
            {level.icon} {(confidence * 100).toFixed(0)}%
          </span>
        </div>
      </div>

      {reasoning && (
        <p className="cluster-reasoning">{reasoning}</p>
      )}

      <div className="cluster-members">
        {members.map((username, i) => {
          const profileCount = (profilesByUsername && profilesByUsername[username] || []).length;
          return (
            <div key={username} className="member-pill">
              <span className="member-dot" style={{ background: ['#818cf8', '#34d399', '#f472b6', '#fbbf24', '#38bdf8'][i % 5] }}></span>
              <span className="member-name">{username}</span>
              <span className="member-count">{profileCount}</span>
            </div>
          );
        })}
      </div>

      {/* Profile-Level Matches (from LLM) */}
      {cluster.matching_profiles?.length > 0 && (
        <div className="matching-profiles">
          <span className="shared-label"><LinkIcon size={14} /> Profile Matches:</span>
          <div className="match-list">
            {cluster.matching_profiles.map((mp, i) => (
              <div key={i} className="match-item">→ {mp}</div>
            ))}
          </div>
        </div>
      )}

      {/* Signal Assessment from LLM */}
      {cluster.signal_assessment && (
        <div className="signal-assessment">
          {cluster.signal_assessment.strong_signals?.length > 0 && (
            <div className="signal-group">
              <span className="signal-group-label signal-strong"><CheckCircle size={12} /> Strong Signals</span>
              {cluster.signal_assessment.strong_signals.map((s, i) => (
                <div key={i} className="signal-item signal-item-strong">✓ {s}</div>
              ))}
            </div>
          )}
          {cluster.signal_assessment.moderate_signals?.length > 0 && (
            <div className="signal-group">
              <span className="signal-group-label signal-moderate">◐ Moderate Signals</span>
              {cluster.signal_assessment.moderate_signals.map((s, i) => (
                <div key={i} className="signal-item signal-item-moderate">○ {s}</div>
              ))}
            </div>
          )}
          {cluster.signal_assessment.weak_signals?.length > 0 && (
            <div className="signal-group">
              <span className="signal-group-label signal-weak">△ Weak Signals</span>
              {cluster.signal_assessment.weak_signals.map((s, i) => (
                <div key={i} className="signal-item signal-item-weak">△ {s}</div>
              ))}
            </div>
          )}
          {cluster.signal_assessment.negative_signals?.length > 0 && (
            <div className="signal-group">
              <span className="signal-group-label signal-negative"><AlertTriangle size={12} /> Negative Signals</span>
              {cluster.signal_assessment.negative_signals.map((s, i) => (
                <div key={i} className="signal-item signal-item-negative">⚠ {s}</div>
              ))}
            </div>
          )}
        </div>
      )}

      {sharedPlatforms.length > 0 && members.length >= 2 && (
        <div className="shared-platforms">
          <span className="shared-label warning-label"><AlertTriangle size={14} /> Shared Platforms (negative signal):</span>
          <div className="platform-tags">
            {sharedPlatforms.map(p => (
              <span key={p} className="platform-tag warning">{p}</span>
            ))}
          </div>
        </div>
      )}

      {evidence.length > 0 && (
        <div className="cluster-evidence">
          <h4>Evidence</h4>
          <ul>
            {evidence.slice(0, 5).map((e, i) => (
              <li key={i}>{e}</li>
            ))}
          </ul>
        </div>
      )}

      <div className="cluster-stats">
        <span>{members.length} {members.length === 1 ? 'identity' : 'identities'}</span>
        <span>•</span>
        <span>{totalProfiles} total profiles</span>
      </div>
    </div>
  );
};

export default ClusterCard;

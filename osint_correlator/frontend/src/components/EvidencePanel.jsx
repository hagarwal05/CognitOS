import React, { useState } from 'react';
import {
  X, Fingerprint, AlertTriangle, CheckCircle, Link as LinkIcon,
  ChevronDown, ChevronRight, MapPin, User, Calendar, FileText,
  Image, Hash, Tag, ExternalLink, Shield, ShieldAlert, ShieldCheck,
  ShieldX, Eye
} from 'lucide-react';

/**
 * Evidence Panel — slide-out detail panel showing comprehensive
 * correlation evidence for a selected username pair.
 * Shows signal breakdowns, raw metadata comparisons, and LLM assessment.
 */

const SIGNAL_META = {
  fullname:       { label: 'Fullname Match', icon: User, category: 'strong', desc: 'Display name comparison across profiles' },
  avatar:         { label: 'Avatar Match', icon: Image, category: 'strong', desc: 'Identical profile picture detected' },
  gravatar_hash:  { label: 'Gravatar Email Hash', icon: Hash, category: 'critical', desc: 'Same email address registered via Gravatar' },
  bio_similarity: { label: 'Bio Similarity', icon: FileText, category: 'moderate', desc: 'Shared keywords in profile descriptions' },
  location:       { label: 'Location Match', icon: MapPin, category: 'moderate', desc: 'Geographic location comparison' },
  creation_date:  { label: 'Creation Date', icon: Calendar, category: 'weak', desc: 'Account registration date proximity' },
  cross_linked:   { label: 'Cross-Linked Username', icon: LinkIcon, category: 'critical', desc: 'Profile explicitly references the other username' },
  email_hash:     { label: 'Email Hash Match', icon: Hash, category: 'critical', desc: 'Identical email MD5 hash in profile metadata' },
  shared_tags:    { label: 'Shared Interest Tags', icon: Tag, category: 'weak', desc: 'Common platform-assigned category tags' },
  shared_linked_accounts: { label: 'Shared Linked Accounts', icon: ExternalLink, category: 'strong', desc: 'Both profiles link to the same third-party usernames' },
  same_platform_penalty:  { label: 'Same Platform Penalty', icon: AlertTriangle, category: 'negative', desc: 'Both usernames on same platform — negative signal' },
  same_platform_note:     { label: 'Platform Penalty Override', icon: ShieldCheck, category: 'override', desc: 'Strong identity signal overrides platform penalty' },
};

const categoryColors = {
  critical: { bg: 'rgba(168,85,247,0.12)', border: 'rgba(168,85,247,0.3)', text: '#c084fc', label: 'CRITICAL' },
  strong:   { bg: 'rgba(52,211,153,0.1)', border: 'rgba(52,211,153,0.25)', text: '#34d399', label: 'STRONG' },
  moderate: { bg: 'rgba(56,189,248,0.1)', border: 'rgba(56,189,248,0.25)', text: '#38bdf8', label: 'MODERATE' },
  weak:     { bg: 'rgba(251,191,36,0.1)', border: 'rgba(251,191,36,0.25)', text: '#fbbf24', label: 'WEAK' },
  negative: { bg: 'rgba(248,113,113,0.1)', border: 'rgba(248,113,113,0.25)', text: '#f87171', label: 'NEGATIVE' },
  override: { bg: 'rgba(52,211,153,0.08)', border: 'rgba(52,211,153,0.2)', text: '#34d399', label: 'OVERRIDE' },
};

/** Expandable card for a single profile-to-profile comparison */
const ProfileMatchCard = ({ match, index }) => {
  const [expanded, setExpanded] = useState(index === 0);
  const scoreLevel = (s) => s >= 0.5 ? 'high' : s >= 0.25 ? 'med' : 'low';
  const signals = match.signals || {};
  const rawData = match.raw_data || {};

  // Classify signals into categories
  const signalEntries = Object.entries(signals).filter(([k]) => typeof signals[k] !== 'string' || k === 'same_platform_note');

  return (
    <div className={`profile-match-card match-${scoreLevel(match.score)}`}>
      <div className="match-header" onClick={() => setExpanded(!expanded)} style={{ cursor: 'pointer' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', flex: 1, minWidth: 0 }}>
          {expanded ? <ChevronDown size={14} /> : <ChevronRight size={14} />}
          <span className="match-profiles">
            {match.profile_a} <span className="match-arrow">↔</span> {match.profile_b}
          </span>
        </div>
        <span className={`match-score score-${scoreLevel(match.score)}`}>
          {(match.score * 100).toFixed(0)}%
        </span>
      </div>

      {expanded && (
        <div className="match-expanded-content">
          {/* Signal pills summary */}
          <div className="match-signals">
            {signalEntries.map(([key, val]) => {
              const meta = SIGNAL_META[key] || { label: key, category: val < 0 ? 'negative' : 'weak' };
              const colors = categoryColors[meta.category] || categoryColors.weak;
              return (
                <span key={key} className="signal-pill-detailed" style={{
                  background: colors.bg, borderColor: colors.border, color: colors.text
                }}>
                  {meta.label}: {typeof val === 'number' ? (val < 0 ? val.toFixed(2) : (val * 100).toFixed(0) + '%') : val}
                </span>
              );
            })}
          </div>

          {/* Raw Data Comparisons */}
          {Object.keys(rawData).length > 0 && (
            <div className="raw-data-section">
              <h5 className="raw-data-title"><Eye size={14} /> Signal Details & Source Data</h5>

              {/* Fullname comparison */}
              {rawData.fullname && (
                <RawDataRow
                  icon={<User size={14} />}
                  label="Fullname"
                  score={signals.fullname}
                  profileA={match.profile_a}
                  profileB={match.profile_b}
                  valueA={rawData.fullname.a}
                  valueB={rawData.fullname.b}
                />
              )}

              {/* Bio comparison */}
              {rawData.bio && (
                <div className="raw-data-card">
                  <div className="raw-data-card-header">
                    <FileText size={14} />
                    <span>Bio / Description</span>
                    {signals.bio_similarity && (
                      <span className="raw-data-score">{(signals.bio_similarity * 100).toFixed(0)}% match</span>
                    )}
                  </div>
                  <div className="raw-data-comparison">
                    <div className="raw-data-side">
                      <span className="raw-data-label">{match.profile_a}</span>
                      <p className="raw-data-value bio-value">{rawData.bio.a}</p>
                    </div>
                    <div className="raw-data-side">
                      <span className="raw-data-label">{match.profile_b}</span>
                      <p className="raw-data-value bio-value">{rawData.bio.b}</p>
                    </div>
                  </div>
                  {rawData.bio.shared_keywords?.length > 0 && (
                    <div className="shared-keywords">
                      <span className="raw-data-label">Shared Keywords:</span>
                      <div className="keyword-tags">
                        {rawData.bio.shared_keywords.map(kw => (
                          <span key={kw} className="keyword-tag">{kw}</span>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              )}

              {/* Location comparison */}
              {rawData.location && (
                <RawDataRow
                  icon={<MapPin size={14} />}
                  label="Location"
                  score={signals.location}
                  profileA={match.profile_a}
                  profileB={match.profile_b}
                  valueA={rawData.location.a}
                  valueB={rawData.location.b}
                />
              )}

              {/* Avatar comparison */}
              {rawData.avatar && (
                <div className="raw-data-card">
                  <div className="raw-data-card-header">
                    <Image size={14} />
                    <span>Profile Avatar</span>
                    {signals.avatar && <span className="raw-data-score">100% match</span>}
                  </div>
                  <div className="raw-data-comparison avatar-comparison">
                    <div className="raw-data-side">
                      <span className="raw-data-label">{match.profile_a}</span>
                      <img src={rawData.avatar.a} alt="Avatar A" className="avatar-preview" onError={e => { e.target.style.display = 'none' }} />
                      <span className="raw-data-url">{rawData.avatar.a?.substring(0, 60)}...</span>
                    </div>
                    <div className="raw-data-side">
                      <span className="raw-data-label">{match.profile_b}</span>
                      <img src={rawData.avatar.b} alt="Avatar B" className="avatar-preview" onError={e => { e.target.style.display = 'none' }} />
                      <span className="raw-data-url">{rawData.avatar.b?.substring(0, 60)}...</span>
                    </div>
                  </div>
                </div>
              )}

              {/* Gravatar hash */}
              {rawData.gravatar_hash && (
                <div className="raw-data-card critical-card">
                  <div className="raw-data-card-header">
                    <Hash size={14} />
                    <span>Gravatar Email Hash</span>
                    <span className="raw-data-score critical-score">DEFINITIVE MATCH</span>
                  </div>
                  <div className="raw-data-mono">
                    <div><span className="raw-data-label">Hash A:</span> <code>{rawData.gravatar_hash.a}</code></div>
                    <div><span className="raw-data-label">Hash B:</span> <code>{rawData.gravatar_hash.b}</code></div>
                    <p className="raw-data-note">Same MD5 hash confirms identical email address registration.</p>
                  </div>
                </div>
              )}

              {/* Email hash */}
              {rawData.email_hash && (
                <div className="raw-data-card critical-card">
                  <div className="raw-data-card-header">
                    <Hash size={14} />
                    <span>Email Hash</span>
                    <span className="raw-data-score critical-score">DEFINITIVE MATCH</span>
                  </div>
                  <div className="raw-data-mono">
                    <div><span className="raw-data-label">Hash A:</span> <code>{rawData.email_hash.a}</code></div>
                    <div><span className="raw-data-label">Hash B:</span> <code>{rawData.email_hash.b}</code></div>
                  </div>
                </div>
              )}

              {/* Cross-linked */}
              {rawData.cross_linked && (
                <div className="raw-data-card critical-card">
                  <div className="raw-data-card-header">
                    <LinkIcon size={14} />
                    <span>Cross-Linked Username</span>
                    <span className="raw-data-score critical-score">DIRECT LINK</span>
                  </div>
                  <div className="raw-data-mono">
                    <div><span className="raw-data-label">Source:</span> {rawData.cross_linked.source}</div>
                    <div><span className="raw-data-label">Links to:</span> <strong>{rawData.cross_linked.links_to}</strong></div>
                    {rawData.cross_linked.all_links_a && (
                      <div><span className="raw-data-label">All linked usernames:</span> {rawData.cross_linked.all_links_a.join(', ')}</div>
                    )}
                    {rawData.cross_linked.all_links_b && (
                      <div><span className="raw-data-label">All linked usernames:</span> {rawData.cross_linked.all_links_b.join(', ')}</div>
                    )}
                  </div>
                </div>
              )}

              {/* Creation date */}
              {rawData.created_at && (
                <RawDataRow
                  icon={<Calendar size={14} />}
                  label="Account Creation"
                  score={signals.creation_date}
                  profileA={match.profile_a}
                  profileB={match.profile_b}
                  valueA={rawData.created_at.a}
                  valueB={rawData.created_at.b}
                />
              )}

              {/* Tags */}
              {rawData.tags && (
                <div className="raw-data-card">
                  <div className="raw-data-card-header">
                    <Tag size={14} />
                    <span>Interest Tags</span>
                    {signals.shared_tags && <span className="raw-data-score">{(signals.shared_tags * 100).toFixed(0)}% overlap</span>}
                  </div>
                  <div className="raw-data-comparison">
                    <div className="raw-data-side">
                      <span className="raw-data-label">{match.profile_a}</span>
                      <div className="keyword-tags">{rawData.tags.a?.map(t => <span key={t} className="keyword-tag">{t}</span>)}</div>
                    </div>
                    <div className="raw-data-side">
                      <span className="raw-data-label">{match.profile_b}</span>
                      <div className="keyword-tags">{rawData.tags.b?.map(t => <span key={t} className="keyword-tag">{t}</span>)}</div>
                    </div>
                  </div>
                  {rawData.tags.shared?.length > 0 && (
                    <div className="shared-keywords">
                      <span className="raw-data-label">Shared:</span>
                      <div className="keyword-tags">{rawData.tags.shared.map(t => <span key={t} className="keyword-tag highlight">{t}</span>)}</div>
                    </div>
                  )}
                </div>
              )}
            </div>
          )}

          {/* Evidence text list */}
          {match.evidence?.length > 0 && (
            <ul className="match-evidence">
              {match.evidence.map((e, j) => <li key={j}>{e}</li>)}
            </ul>
          )}
        </div>
      )}
    </div>
  );
};

/** Reusable side-by-side comparison row */
const RawDataRow = ({ icon, label, score, profileA, profileB, valueA, valueB }) => (
  <div className="raw-data-card">
    <div className="raw-data-card-header">
      {icon}
      <span>{label}</span>
      {score != null && <span className="raw-data-score">{(score * 100).toFixed(0)}% match</span>}
    </div>
    <div className="raw-data-comparison">
      <div className="raw-data-side">
        <span className="raw-data-label">{profileA}</span>
        <span className="raw-data-value">{valueA || '—'}</span>
      </div>
      <div className="raw-data-side">
        <span className="raw-data-label">{profileB}</span>
        <span className="raw-data-value">{valueB || '—'}</span>
      </div>
    </div>
  </div>
);

/** LLM assessment badge */
const AssessmentBadge = ({ assessment }) => {
  if (!assessment) return null;
  const isLikely = assessment.includes('SAME');
  const isDifferent = assessment.includes('DIFFERENT');
  return (
    <span className={`assessment-badge ${isLikely ? 'likely-same' : isDifferent ? 'likely-different' : 'possibly'}`}>
      {isLikely ? <ShieldCheck size={14} /> : isDifferent ? <ShieldX size={14} /> : <ShieldAlert size={14} />}
      {assessment}
    </span>
  );
};

const EvidencePanel = ({ pair, llmPair, onClose }) => {
  if (!pair) return null;

  const signals = pair.signals || {};
  const profileMatches = signals.profile_matches || {};
  const platformOverlap = signals.platform_overlap || {};
  const topMatches = profileMatches.top_matches || [];

  const scoreLevel = (s) => s >= 0.5 ? 'high' : s >= 0.25 ? 'med' : 'low';

  // Count signals by category
  const allSignals = topMatches.flatMap(m => Object.keys(m.signals || {}));
  const strongCount = allSignals.filter(s => ['gravatar_hash', 'cross_linked', 'email_hash', 'avatar', 'shared_linked_accounts'].includes(s)).length;
  const moderateCount = allSignals.filter(s => ['fullname', 'bio_similarity', 'location'].includes(s)).length;
  const weakCount = allSignals.filter(s => ['creation_date', 'shared_tags'].includes(s)).length;
  const negativeCount = allSignals.filter(s => s.includes('penalty')).length;

  return (
    <div className="evidence-overlay" onClick={onClose}>
      <div className="evidence-panel glass-panel" onClick={e => e.stopPropagation()}>
        <div className="evidence-header">
          <h3><Fingerprint size={20} /> Correlation Evidence</h3>
          <button className="close-btn" onClick={onClose}><X size={20} /></button>
        </div>

        <div className="evidence-pair-title">
          <span className="pair-username">{pair.username_a}</span>
          <span className="pair-connector">↔</span>
          <span className="pair-username">{pair.username_b}</span>
        </div>

        {/* Composite Score */}
        <div className={`composite-score composite-${scoreLevel(pair.composite_score)}`}>
          <span className="composite-label">Algorithmic Correlation Score</span>
          <span className="composite-value">{(pair.composite_score * 100).toFixed(0)}%</span>
        </div>

        {/* LLM Assessment */}
        {llmPair && (
          <div className="llm-assessment-section">
            <h4><Shield size={14} /> LLM Intelligence Assessment</h4>
            <AssessmentBadge assessment={llmPair.assessment} />
            {llmPair.llm_confidence != null && (
              <div className="llm-confidence">
                LLM Confidence: <strong>{(llmPair.llm_confidence * 100).toFixed(0)}%</strong>
              </div>
            )}
            {llmPair.key_insight && <p className="llm-insight">{llmPair.key_insight}</p>}
            {llmPair.key_evidence?.length > 0 && (
              <div className="llm-evidence-list">
                <span className="raw-data-label">Key Evidence:</span>
                <ul>
                  {llmPair.key_evidence.map((e, i) => <li key={i}>{e}</li>)}
                </ul>
              </div>
            )}
          </div>
        )}

        {/* Signal Overview */}
        <div className="signal-overview">
          <h4><Fingerprint size={14} /> Signal Summary</h4>
          <div className="signal-counts">
            {strongCount > 0 && <span className="signal-count critical">{strongCount} Strong</span>}
            {moderateCount > 0 && <span className="signal-count moderate">{moderateCount} Moderate</span>}
            {weakCount > 0 && <span className="signal-count weak">{weakCount} Weak</span>}
            {negativeCount > 0 && <span className="signal-count negative">{negativeCount} Negative</span>}
            <span className="signal-count total">{profileMatches.num_total || topMatches.length} total comparisons</span>
          </div>
        </div>

        {/* Profile-Level Match Cards (expandable) */}
        {topMatches.length > 0 && (
          <div className="evidence-detail-section">
            <h4>Profile-to-Profile Correlations ({topMatches.length})</h4>
            <div className="profile-matches-list">
              {topMatches.map((match, i) => (
                <ProfileMatchCard key={i} match={match} index={i} />
              ))}
            </div>
          </div>
        )}

        {/* Platform Overlap Warning */}
        {platformOverlap.overlapping?.length > 0 && (
          <div className="evidence-detail-section">
            <h4><AlertTriangle size={16} /> Platform Overlap (Negative Signal)</h4>
            <p className="overlap-note">Both usernames have accounts on these platforms — this is evidence they may be different people:</p>
            <div className="detail-tags">
              {platformOverlap.overlapping.map(p => (
                <span key={p} className="detail-tag warning">{p}</span>
              ))}
            </div>
            <p className="overlap-note" style={{ marginTop: '0.5rem', fontSize: '0.75rem' }}>
              Penalty: {platformOverlap.penalty_applied ? `−${(platformOverlap.penalty_applied * 100).toFixed(0)}%` : 'Applied per-comparison'}
            </p>
          </div>
        )}

        {/* All Evidence */}
        {pair.evidence?.length > 0 && (
          <div className="evidence-detail-section">
            <h4>All Evidence ({pair.evidence.length})</h4>
            <ul className="evidence-list">
              {pair.evidence.map((e, i) => <li key={i}>{e}</li>)}
            </ul>
          </div>
        )}
      </div>
    </div>
  );
};

export default EvidencePanel;

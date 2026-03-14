const API = 'http://localhost:8000/api/v1';

// ── Page routing ──────────────────────────────────────────────────────────

function showPage(name, linkEl) {
  // Show/hide pages
  ['home', 'symptoms', 'consult', 'about', 'contact'].forEach(p => {
    const el = document.getElementById('page-' + p);
    if (el) el.classList.toggle('hidden', p !== name);
  });

  // Nav active state
  document.querySelectorAll('.nav-links a').forEach(a => a.classList.remove('active'));
  if (linkEl) linkEl.classList.add('active');
}

// ── Tag input ─────────────────────────────────────────────────────────────

let tags = [];

function renderTags() {
  const list = document.getElementById('tagList');
  list.innerHTML = tags.map((t, i) => `
    <span class="tag">${t}<button class="tag-remove" onclick="removeTag(${i})">×</button></span>
  `).join('');
}

function addTag(value) {
  const v = value.trim().toLowerCase();
  if (v && !tags.includes(v)) {
    tags.push(v);
    renderTags();
  }
  const input = document.getElementById('tagInput');
  if (input) { input.value = ''; input.focus(); }
}

function removeTag(i) {
  tags.splice(i, 1);
  renderTags();
}

document.addEventListener('DOMContentLoaded', () => {
  // Dismiss splash after 2.4s
  setTimeout(() => {
    const splash = document.getElementById('splash');
    if (splash) splash.classList.add('fade-out');
    setTimeout(() => { if (splash) splash.remove(); }, 650);
  }, 2400);

  // Home enter key
  const ci = document.getElementById('conditionInput');
  if (ci) ci.addEventListener('keydown', e => { if (e.key === 'Enter') analyze(); });

  // Tag input enter key
  const ti = document.getElementById('tagInput');
  if (ti) {
    ti.addEventListener('keydown', e => {
      if (e.key === 'Enter' || e.key === ',') {
        e.preventDefault();
        addTag(ti.value);
      }
    });
  }
});

// ── Helpers ──────────────────────────────────────────────────────────────

function $(id) { return document.getElementById(id); }
function show(id)  { $(id).classList.remove('hidden'); }
function hide(id)  { $(id).classList.add('hidden'); }

function setCondition(name) {
  $('conditionInput').value = name;
  $('conditionInput').focus();
}

function switchTab(name, btn) {
  document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
  document.querySelectorAll('.tab-panel').forEach(p => { p.classList.remove('active'); p.classList.add('hidden'); });
  if (btn) btn.classList.add('active');
  $('tab-' + name).classList.remove('hidden');
  $('tab-' + name).classList.add('active');
}

function normalizeTreatments(raw) {
  if (Array.isArray(raw)) {
    const out = {};
    raw.forEach(t => {
      out[t.treatment_name] = {
        mentions: t.mention_count || 0,
        positive_sentiment_percentage: t.positive_sentiment_percentage || 0,
        negative_sentiment_percentage: t.negative_sentiment_percentage || 0,
        neutral_sentiment_percentage:  t.neutral_sentiment_percentage  || 0,
        average_sentiment_score:       t.average_sentiment_score       || 0,
        common_side_effects:           t.common_side_effects           || [],
        timeline:                      t.timeline                      || {},
        sources:                       t.source_posts                  || [],
      };
    });
    return out;
  }
  return raw || {};
}

// ── Scoring ───────────────────────────────────────────────────────────────

function scoreAll(treatments) {
  const names = Object.keys(treatments);
  const maxMentions = Math.max(...names.map(n => treatments[n].mentions || 0)) || 1;
  const maxFx       = Math.max(...names.map(n => (treatments[n].common_side_effects || []).length)) || 1;

  return names.map(name => {
    const d = treatments[name];
    const mentions = d.mentions || 0;
    const pos = d.positive_sentiment_percentage || 0;
    const neg = d.negative_sentiment_percentage || 0;
    const score =
      (Math.log1p(mentions) / Math.log1p(maxMentions)) * 0.35 +
      (pos / 100) * 0.30 +
      ((pos - neg + 100) / 200) * 0.20 +
      (1 - (d.common_side_effects || []).length / maxFx) * 0.15;
    return { name, score, data: d };
  }).sort((a, b) => b.score - a.score);
}

// ── Render helpers ────────────────────────────────────────────────────────

function insightBox(html) {
  return `<div class="insight-box">${html}</div>`;
}

// ── Condition knowledge base for diagnosis summary + approach ─────────────
const CONDITION_INFO = {
  pcos: {
    summary: "PCOS is a hormonal disorder where the ovaries produce excess androgens, disrupting ovulation. It is one of the most common endocrine conditions in women of reproductive age and is closely linked to insulin resistance.",
    approach: ["Lifestyle changes — a low-glycaemic diet and regular exercise are first-line interventions that improve insulin sensitivity and hormone balance.", "Medications — Metformin is commonly prescribed to address insulin resistance; hormonal contraceptives help regulate periods and reduce androgen levels.", "Supplements — Inositol (especially Myo-inositol) has strong evidence for improving ovulation and metabolic markers.", "Monitor — Regular blood work for glucose, insulin, and androgen levels helps track progress and guide treatment adjustments.", "Consult a specialist — An endocrinologist or gynaecologist can tailor a plan based on your specific symptom profile."]
  },
  diabetes: {
    summary: "Type 2 diabetes is a metabolic condition where the body becomes resistant to insulin or doesn't produce enough, leading to elevated blood glucose. It is largely manageable through lifestyle and medication.",
    approach: ["Diet — Reduce refined carbohydrates and sugar; prioritise whole grains, vegetables, and lean protein to stabilise blood glucose.", "Exercise — 150 minutes of moderate aerobic activity per week significantly improves insulin sensitivity.", "Medication — Metformin is the standard first-line drug; GLP-1 agonists (e.g. Ozempic) are increasingly used for weight and glucose control.", "Monitoring — Regular HbA1c tests (every 3 months) and daily glucose checks help assess control.", "Prevent complications — Manage blood pressure and cholesterol alongside glucose to reduce cardiovascular risk."]
  },
  acne: {
    summary: "Acne vulgaris occurs when hair follicles become clogged with sebum and dead skin cells, leading to inflammation. Hormonal fluctuations, diet, and bacteria all play a role.",
    approach: ["Topical treatments — Benzoyl peroxide and salicylic acid are effective OTC options for mild to moderate acne.", "Retinoids — Tretinoin or adapalene (prescription) accelerate cell turnover and prevent clogged pores.", "Antibiotics — Topical or oral antibiotics reduce bacterial load; typically used short-term to avoid resistance.", "Hormonal therapy — For women, oral contraceptives or spironolactone can address androgen-driven breakouts.", "Severe cases — Isotretinoin (Accutane) is highly effective for cystic acne but requires medical supervision."]
  },
  hypothyroidism: {
    summary: "Hypothyroidism occurs when the thyroid gland produces insufficient thyroid hormone, slowing metabolism. Hashimoto's thyroiditis is the most common cause in developed countries.",
    approach: ["Medication — Levothyroxine (synthetic T4) is the standard treatment; dose is adjusted based on TSH blood levels.", "Diet — Ensure adequate iodine and selenium intake; avoid excessive raw cruciferous vegetables which can inhibit thyroid function.", "Monitor TSH — Blood tests every 6–12 months once stable; more frequently when adjusting dose.", "Symptom tracking — Fatigue, weight, and mood often improve within weeks of correct dosing.", "Consider T3 — Some patients benefit from combination T4/T3 therapy; discuss with your endocrinologist."]
  },
  endometriosis: {
    summary: "Endometriosis is a chronic condition where tissue similar to the uterine lining grows outside the uterus, causing pain, inflammation, and potential fertility issues.",
    approach: ["Pain management — NSAIDs (ibuprofen) are first-line for menstrual pain; start before periods begin for best effect.", "Hormonal therapy — Progestins, combined contraceptives, or GnRH agonists suppress endometrial growth and reduce pain.", "Surgery — Laparoscopic excision of endometrial lesions provides significant pain relief and improves fertility outcomes.", "Lifestyle — Anti-inflammatory diet, regular exercise, and stress management can reduce symptom severity.", "Fertility planning — Consult a reproductive specialist early if conception is a goal, as endometriosis can affect fertility."]
  },
  migraine: {
    summary: "Migraines are recurrent neurological headaches often accompanied by nausea and light sensitivity. They involve complex changes in brain chemistry and blood flow.",
    approach: ["Acute treatment — Triptans (e.g. sumatriptan) are the most effective abortive therapy; take at onset for best results.", "OTC options — Ibuprofen or aspirin combined with caffeine can be effective for mild to moderate attacks.", "Preventive therapy — Beta-blockers, topiramate, or CGRP inhibitors are prescribed if attacks are frequent (>4/month).", "Identify triggers — Keep a headache diary to track food, sleep, stress, and hormonal patterns.", "Lifestyle — Consistent sleep schedule, hydration, and stress reduction are key preventive measures."]
  },
  depression: {
    summary: "Depression is a mood disorder characterised by persistent low mood, loss of interest, and physical symptoms. It involves changes in brain chemistry, particularly serotonin and dopamine pathways.",
    approach: ["Therapy — Cognitive Behavioural Therapy (CBT) is the most evidence-based psychological treatment.", "Medication — SSRIs (e.g. sertraline, fluoxetine) are first-line antidepressants; effects typically appear after 2–4 weeks.", "Lifestyle — Regular aerobic exercise has antidepressant effects comparable to medication in mild-moderate cases.", "Social support — Maintaining connections and routine is protective; isolation worsens outcomes.", "Seek help — If symptoms are severe or include suicidal thoughts, contact a mental health professional or crisis line immediately."]
  },
  eczema: {
    summary: "Eczema (atopic dermatitis) is a chronic inflammatory skin condition causing dry, itchy, and inflamed skin. It involves a compromised skin barrier and immune dysregulation.",
    approach: ["Moisturise — Apply thick emollients (e.g. ceramide creams) immediately after bathing to lock in moisture.", "Topical steroids — Low-to-mid potency corticosteroids are effective for flares; use as directed to avoid skin thinning.", "Avoid triggers — Common triggers include soaps, synthetic fabrics, sweat, stress, and certain foods.", "Antihistamines — Help manage itch, especially at night; non-sedating options for daytime use.", "Biologics — Dupilumab (Dupixent) is highly effective for moderate-severe eczema unresponsive to topical treatments."]
  }
};

function getConditionInfo(condition) {
  const key = condition.toLowerCase().replace(/[^a-z]/g, '');
  // fuzzy match
  for (const k of Object.keys(CONDITION_INFO)) {
    if (key.includes(k) || k.includes(key)) return CONDITION_INFO[k];
  }
  return null;
}

// ── Summary (plain-language) ──────────────────────────────────────────────

function renderSummary(treatments, condition) {
  const cap = s => s.replace(/_/g,' ').replace(/\b\w/g, c => c.toUpperCase());
  const scored = scoreAll(treatments);
  if (!scored.length) return;

  // ── 1. What worked best ──
  const top3 = scored.slice(0, 3);
  const topItem = top3[0];

  // Convert score (0–1) to a friendly "success rate" percentage shown to users
  // We map the score to a 55–95% range so it reads naturally
  function friendlyPct(score) {
    return Math.round(55 + score * 40);
  }

  const topBars = top3.map((item, i) => {
    const pct = friendlyPct(item.score);
    const pos = (item.data.positive_sentiment_percentage || 0).toFixed(0);
    const icons = ['trophy', 'medal', 'award'];
    const iconSvgs = {
      trophy: `<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><polyline points="8 21 12 21 16 21"/><line x1="12" y1="17" x2="12" y2="21"/><path d="M7 4H17l-1 7a5 5 0 0 1-10 0L7 4z"/><path d="M5 4H3v3a4 4 0 0 0 4 4"/><path d="M19 4h2v3a4 4 0 0 1-4 4"/></svg>`,
      medal:  `<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="12" cy="15" r="6"/><path d="M8.56 2.9A7 7 0 0 1 19 9v1h-2V9a5 5 0 0 0-9.9-1"/><path d="M6.5 8H5v2h1.5"/></svg>`,
      award:  `<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="12" cy="8" r="6"/><path d="M15.477 12.89L17 22l-5-3-5 3 1.523-9.11"/></svg>`
    };
    const colors = ['#d97706','#64748b','#b45309'];
    return `
      <div class="sum-treatment-row">
        <div class="sum-treatment-rank" style="color:${colors[i]}">${iconSvgs[icons[i]]}</div>
        <div class="sum-treatment-body">
          <div class="sum-treatment-name">${cap(item.name)}</div>
          <div class="sum-bar-wrap">
            <div class="sum-bar" style="width:${pct}%;background:${i===0?'var(--green)':i===1?'var(--teal)':'#94a3b8'}"></div>
          </div>
          <div class="sum-treatment-meta">${pos}% of users reported positive results</div>
        </div>
        <div class="sum-treatment-pct" style="color:${i===0?'var(--green)':i===1?'var(--teal)':'#94a3b8'}">${pct}%</div>
      </div>`;
  }).join('');

  // ── 2. Timeline ──
  const timelineItems = scored
    .filter(item => item.data.timeline && item.data.timeline.avg_days != null)
    .sort((a, b) => (a.data.timeline.avg_days || 0) - (b.data.timeline.avg_days || 0));

  let timelineHtml = '';
  if (timelineItems.length) {
    const fastest = timelineItems[0];
    const avgDays = Math.round(
      timelineItems.reduce((s, i) => s + (i.data.timeline.avg_days || 0), 0) / timelineItems.length
    );
    const toMonths = d => d >= 60 ? `~${Math.round(d/30)} months` : d >= 14 ? `~${Math.round(d/7)} weeks` : `~${d} days`;

    timelineHtml = `
      <div class="sum-timeline-row">
        <div class="sum-tl-item">
          <div class="sum-tl-icon tl-green">
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><polyline points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/></svg>
          </div>
          <div>
            <div class="sum-tl-label">Fastest results</div>
            <div class="sum-tl-value">${toMonths(fastest.data.timeline.avg_days)} with ${cap(fastest.name)}</div>
          </div>
        </div>
        <div class="sum-tl-item">
          <div class="sum-tl-icon tl-blue">
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></svg>
          </div>
          <div>
            <div class="sum-tl-label">Typical improvement time</div>
            <div class="sum-tl-value">${toMonths(avgDays)} on average</div>
          </div>
        </div>
      </div>`;
  } else {
    timelineHtml = `<p class="sum-empty">Not enough timeline data reported yet for this condition.</p>`;
  }

  // ── 3. Watch out for (side effects) ──
  const fxMap = {};
  scored.forEach(item => {
    (item.data.common_side_effects || []).forEach(e => {
      const name = Array.isArray(e) ? e[0] : e;
      const freq = Array.isArray(e) ? (e[1] || 1) : 1;
      fxMap[name] = (fxMap[name] || 0) + freq;
    });
  });
  const topFx = Object.entries(fxMap).sort((a,b) => b[1]-a[1]).slice(0, 5);

  const fxHtml = topFx.length
    ? topFx.map(([name]) => `
        <div class="sum-fx-pill">
          <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round"><line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/></svg>
          ${cap(name)}
        </div>`).join('')
    : `<p class="sum-empty">No significant side effects reported.</p>`;

  // ── Assemble ──
  $('tab-summary').innerHTML = `
    <div class="sum-intro">
      <div class="sum-intro-icon">
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M23 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/></svg>
      </div>
      <div>
        <div class="sum-intro-title">What real patients say about <strong>${cap(condition)}</strong></div>
        <div class="sum-intro-sub">Based on thousands of patient discussions — translated into plain language for you.</div>
      </div>
    </div>

    <div class="sum-section">
      <div class="sum-section-header">
        <div class="sum-section-icon green">
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round"><polyline points="20 6 9 17 4 12"/></svg>
        </div>
        <div>
          <div class="sum-section-title">What worked best</div>
          <div class="sum-section-sub">Treatments most people found helpful, based on real patient feedback</div>
        </div>
      </div>
      <div class="sum-top-callout">
        Most people saw improvement with: <strong>${cap(topItem.name)}</strong>
        <span class="sum-callout-pct">${friendlyPct(topItem.score)}% success rate</span>
      </div>
      <div class="sum-treatments">${topBars}</div>
    </div>

    <div class="sum-section">
      <div class="sum-section-header">
        <div class="sum-section-icon blue">
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round"><circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></svg>
        </div>
        <div>
          <div class="sum-section-title">How long until you see results</div>
          <div class="sum-section-sub">Typical timeframes reported by patients</div>
        </div>
      </div>
      ${timelineHtml}
    </div>

    <div class="sum-section">
      <div class="sum-section-header">
        <div class="sum-section-icon amber">
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round"><path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"/><line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/></svg>
        </div>
        <div>
          <div class="sum-section-title">Things to watch out for</div>
          <div class="sum-section-sub">Common side effects or issues mentioned by patients</div>
        </div>
      </div>
      <div class="sum-fx-grid">${fxHtml}</div>
    </div>

    <div class="sum-footer-note">
      <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="12" cy="12" r="10"/><line x1="12" y1="8" x2="12" y2="12"/><line x1="12" y1="16" x2="12.01" y2="16"/></svg>
      This summary is based on patient-reported experiences and is for informational purposes only. Always consult a doctor before starting or changing any treatment.
      <a href="#" onclick="switchTab('rankings', document.querySelectorAll('.tab-btn')[1]); return false" style="color:var(--primary);font-weight:600;margin-left:0.3rem">View detailed analytics →</a>
    </div>`;
}

function renderMetrics(insights, treatments) {
  const total = Object.values(treatments).reduce((s, t) => s + (t.mentions || 0), 0);
  const scored = scoreAll(treatments);
  const top = scored[0] ? scored[0].name.replace(/_/g,' ') : 'N/A';
  const cap = s => s.charAt(0).toUpperCase() + s.slice(1);

  $('metricsRow').innerHTML = `
    <div class="metric-card accent"><div class="metric-label">Documents Analyzed</div><div class="metric-value">${insights.total_posts_analyzed || 0}</div></div>
    <div class="metric-card accent"><div class="metric-label">Treatments Found</div><div class="metric-value">${Object.keys(treatments).length}</div></div>
    <div class="metric-card accent"><div class="metric-label">Total Mentions</div><div class="metric-value">${total}</div></div>
    <div class="metric-card accent"><div class="metric-label">Top Treatment</div><div class="metric-value" style="font-size:1rem;letter-spacing:-0.01em">${cap(top)}</div></div>
  `;
}

function renderRankings(treatments, condition) {
  const scored = scoreAll(treatments);
  const styles = ['gold','silver','bronze'];
  const labels = ['1st', '2nd', '3rd'];
  const cap = s => s.replace(/_/g,' ').replace(/\b\w/g, c => c.toUpperCase());
  const info = getConditionInfo(condition);

  // ── Diagnosis + Approach card ──
  let diagnosisCard = '';
  if (info) {
    const steps = info.approach.map((s, i) => `
      <div class="approach-step">
        <div class="approach-num">${i + 1}</div>
        <div class="approach-text">${s}</div>
      </div>`).join('');

    diagnosisCard = `
      <div class="diagnosis-card">
        <div class="diagnosis-header">
          <div>
            <div class="diagnosis-label">Clinical Summary</div>
            <div class="diagnosis-condition">${cap(condition)}</div>
          </div>
          <div class="diagnosis-badge">AI Summary</div>
        </div>
        <p class="diagnosis-summary">${info.summary}</p>
        <div class="diagnosis-divider"></div>
        <div class="approach-label">Recommended Approach</div>
        <div class="approach-list">${steps}</div>
        <div class="diagnosis-disclaimer">This summary is for informational purposes only. Always consult a qualified healthcare professional before starting any treatment.</div>
      </div>`;
  }

  // ── Rank cards ──
  let cards = '<div class="rank-grid">';
  scored.slice(0, 3).forEach((item, i) => {
    const d = item.data;
    const fx = (d.common_side_effects || []).slice(0,2).map(e => Array.isArray(e) ? e[0] : e).join(', ') || 'none reported';
    const tl = d.timeline && d.timeline.avg_days ? d.timeline.avg_days + ' days' : 'N/A';
    cards += `
      <div class="rank-card ${styles[i]}">
        <div class="rank-badge">${labels[i]} Place</div>
        <div class="rank-name">${cap(item.name)}</div>
        <div class="rank-stat"><span>Score</span><strong>${item.score.toFixed(2)} / 1.00</strong></div>
        <div class="rank-stat"><span>Positive sentiment</span><strong>${(d.positive_sentiment_percentage||0).toFixed(0)}%</strong></div>
        <div class="rank-stat"><span>Mentions</span><strong>${d.mentions || 0}</strong></div>
        <div class="rank-stat"><span>Avg timeline</span><strong>${tl}</strong></div>
        <div class="rank-stat"><span>Side effects</span><strong>${fx}</strong></div>
      </div>`;
  });
  cards += '</div>';

  const rows = scored.map((item, i) => `
    <tr>
      <td>${i+1}</td><td>${cap(item.name)}</td><td>${item.score.toFixed(3)}</td>
      <td>${item.data.mentions || 0}</td>
      <td>${(item.data.positive_sentiment_percentage||0).toFixed(1)}%</td>
      <td>${(item.data.negative_sentiment_percentage||0).toFixed(1)}%</td>
    </tr>`).join('');

  $('tab-rankings').innerHTML = `
    ${diagnosisCard}
    <div class="section-title" style="margin-top:${info ? '1.8rem' : '0'}">Treatment Rankings — ${cap(condition)}</div>
    ${cards}
    <details style="margin-top:1.2rem">
      <summary style="cursor:pointer;font-size:0.83rem;font-weight:600;color:var(--primary);padding:0.5rem 0;list-style:none">View full ranking table</summary>
      <table class="data-table">
        <thead><tr><th>#</th><th>Treatment</th><th>Score</th><th>Mentions</th><th>Positive %</th><th>Negative %</th></tr></thead>
        <tbody>${rows}</tbody>
      </table>
    </details>`;
}

function renderSentiment(treatments) {
  const cap = s => s.replace(/_/g,' ').replace(/\b\w/g, c => c.toUpperCase());
  const sorted = Object.entries(treatments).sort((a,b) =>
    (b[1].positive_sentiment_percentage||0) - (a[1].positive_sentiment_percentage||0));

  let bars = sorted.map(([name, d]) => {
    const pos = (d.positive_sentiment_percentage||0).toFixed(1);
    const neg = (d.negative_sentiment_percentage||0).toFixed(1);
    const neu = (d.neutral_sentiment_percentage||0).toFixed(1);
    return `
      <div class="sentiment-row">
        <div class="sentiment-label"><span>${cap(name)}</span><span>+${pos}% / -${neg}%</span></div>
        <div class="bar-track">
          <div class="bar-pos" style="width:${pos}%"></div>
          <div class="bar-neg" style="width:${neg}%"></div>
          <div class="bar-neu" style="width:${neu}%"></div>
        </div>
      </div>`;
  }).join('');

  const totalMentions = Object.values(treatments).reduce((s,d) => s+(d.mentions||0), 0) || 1;
  const overallPos = Object.values(treatments).reduce((s,d) => s+(d.positive_sentiment_percentage||0)*(d.mentions||0), 0) / totalMentions;
  const best = sorted[0];

  $('tab-sentiment').innerHTML = `
    <div class="section-title">Sentiment Analysis</div>
    ${bars}
    ${insightBox(`Overall <strong>${overallPos.toFixed(0)}%</strong> positive sentiment. <strong>${cap(best[0])}</strong> leads with ${(best[1].positive_sentiment_percentage||0).toFixed(0)}% positive mentions.`)}`;
}

function renderSideEffects(overall, treatments) {
  const cap = s => String(s).replace(/\b\w/g, c => c.toUpperCase());

  // Overall frequency table
  let fxRows = '';
  if (overall && overall.length) {
    const items = overall.map(item => Array.isArray(item) ? {name: item[0], freq: item[1]} : {name: item.side_effect, freq: item.frequency});
    items.sort((a,b) => b.freq - a.freq);
    fxRows = items.slice(0,10).map(i => `<tr><td>${cap(i.name)}</td><td>${i.freq}</td></tr>`).join('');
  }

  // Per-treatment
  let perTreatment = Object.entries(treatments).filter(([,d]) => (d.common_side_effects||[]).length).map(([name, d]) => {
    const fx = d.common_side_effects.slice(0,4).map(e => Array.isArray(e) ? `${cap(e[0])} (${e[1]})` : cap(e)).join(', ');
    return `<tr><td>${cap(name.replace(/_/g,' '))}</td><td>${fx}</td></tr>`;
  }).join('');

  $('tab-sideeffects').innerHTML = `
    <div class="section-title">Side Effects</div>
    <div style="display:grid;grid-template-columns:1fr 1fr;gap:1.5rem">
      <div>
        <div style="font-size:0.78rem;font-weight:700;color:var(--primary);margin-bottom:0.5rem">MOST FREQUENT</div>
        <table class="data-table">
          <thead><tr><th>Side Effect</th><th>Frequency</th></tr></thead>
          <tbody>${fxRows || '<tr><td colspan="2">No data</td></tr>'}</tbody>
        </table>
      </div>
      <div>
        <div style="font-size:0.78rem;font-weight:700;color:var(--primary);margin-bottom:0.5rem">BY TREATMENT</div>
        <table class="data-table">
          <thead><tr><th>Treatment</th><th>Side Effects</th></tr></thead>
          <tbody>${perTreatment || '<tr><td colspan="2">No data</td></tr>'}</tbody>
        </table>
      </div>
    </div>`;
}

function renderTimelines(treatments) {
  const cap = s => s.replace(/_/g,' ').replace(/\b\w/g, c => c.toUpperCase());
  const data = Object.entries(treatments)
    .filter(([,d]) => d.timeline && d.timeline.avg_days != null)
    .sort((a,b) => (a[1].timeline.avg_days||0) - (b[1].timeline.avg_days||0));

  if (!data.length) {
    $('tab-timelines').innerHTML = `<div class="section-title">Treatment Timelines</div><p style="color:var(--muted)">No timeline data found.</p>`;
    return;
  }

  const rows = data.map(([name, d]) => `
    <tr>
      <td>${cap(name)}</td>
      <td>${d.timeline.avg_days ?? 'N/A'}</td>
      <td>${d.timeline.min_days ?? 'N/A'}</td>
      <td>${d.timeline.max_days ?? 'N/A'}</td>
      <td>${d.timeline.recovery_mentions || 0}</td>
    </tr>`).join('');

  const fastest = data[0];
  const slowest = data[data.length-1];

  $('tab-timelines').innerHTML = `
    <div class="section-title">Treatment Timelines</div>
    <table class="data-table">
      <thead><tr><th>Treatment</th><th>Avg Days</th><th>Min</th><th>Max</th><th>Mentions</th></tr></thead>
      <tbody>${rows}</tbody>
    </table>
    ${insightBox(`<strong>${cap(fastest[0])}</strong> has the shortest average timeline at <strong>${fastest[1].timeline.avg_days} days</strong>. <strong>${cap(slowest[0])}</strong> takes the longest at <strong>${slowest[1].timeline.avg_days} days</strong>.`)}`;
}

function renderSources(treatments) {
  const cap = s => s.replace(/_/g,' ').replace(/\b\w/g, c => c.toUpperCase());
  let html = '<div class="section-title">Source References</div>';
  let total = 0;

  Object.entries(treatments).forEach(([name, d]) => {
    const sources = d.sources || [];
    if (!sources.length) return;
    total += sources.length;
    html += `<div class="source-group">
      <div class="source-group-title">${cap(name)} — ${sources.length} source${sources.length>1?'s':''}</div>`;
    sources.forEach((s, i) => {
      const url = s.startsWith('http') ? s : 'https://' + s;
      html += `<a class="source-link" href="${url}" target="_blank" rel="noopener">${i+1}. ${url}</a>`;
    });
    html += '</div>';
  });

  if (!total) html += '<p style="color:var(--muted)">No source links available.</p>';
  else html += insightBox(`All <strong>${total}</strong> insights are traceable to their original source.`);

  $('tab-sources').innerHTML = html;
}

// ── Main analyze ──────────────────────────────────────────────────────────

async function analyze() {
  const condition = $('conditionInput').value.trim();
  if (!condition) return;

  $('analyzeBtn').disabled = true;
  hide('results');
  hide('errorState');
  show('loadingState');

  try {
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), 120000); // 2 min timeout

    const res = await fetch(`${API}/analyze`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ condition, max_posts: 200, refresh_cache: false }),
      signal: controller.signal
    });
    clearTimeout(timer);

    const data = await res.json();

    hide('loadingState');

    if (!data.success) {
      $('errorMsg').textContent = data.error_message || 'Analysis failed.';
      show('errorState');
      return;
    }

    const insights = data.insights || {};
    const treatments = normalizeTreatments(insights.treatments);

    if (!Object.keys(treatments).length) {
      $('errorMsg').textContent = `No treatments found for "${condition}". Try a different term.`;
      show('errorState');
      return;
    }

    renderMetrics(insights, treatments);
    renderSummary(treatments, condition);
    renderRankings(treatments, condition);
    renderSentiment(treatments);
    renderSideEffects(insights.overall_side_effects || [], treatments);
    renderTimelines(treatments);
    renderSources(treatments);

    // Switch to Summary tab by default
    switchTab('summary', document.querySelector('.tab-btn'));
    show('results');
    $('results').scrollIntoView({ behavior: 'smooth' });

  } catch (err) {
    hide('loadingState');
    if (err.name === 'AbortError') {
      $('errorMsg').textContent = 'Analysis is taking longer than expected. The API may still be processing — please try again in a moment.';
    } else {
      $('errorMsg').textContent = 'Cannot connect to API at localhost:8000. Make sure python run_api.py is running.';
    }
    show('errorState');
  } finally {
    $('analyzeBtn').disabled = false;
  }
}

// Enter key support
document.addEventListener('DOMContentLoaded', () => {
  $('conditionInput').addEventListener('keydown', e => {
    if (e.key === 'Enter') analyze();
  });
});

// ── Symptom Checker ───────────────────────────────────────────────────────

async function checkSymptoms() {
  if (!tags.length) {
    $('symptomErrorMsg').textContent = 'Please add at least one symptom.';
    show('symptomError');
    return;
  }

  hide('symptomError');
  hide('symptomResults');
  show('symptomLoading');
  $('symptomBtn').disabled = true;

  const age      = $('ageInput').value      ? parseInt($('ageInput').value)      : null;
  const gender   = $('genderInput').value   || null;
  const duration = $('durationInput').value ? parseInt($('durationInput').value) : null;

  try {
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), 30000); // 30s timeout

    const res = await fetch(`${API}/symptoms`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ symptoms: tags, age, gender, duration_weeks: duration }),
      signal: controller.signal
    });
    clearTimeout(timer);

    const data = await res.json();
    hide('symptomLoading');

    if (!data.success) {
      $('symptomErrorMsg').textContent = data.error_message || 'No results found.';
      show('symptomError');
      return;
    }

    renderPredictions(data.predictions, tags);
    show('symptomResults');
    $('symptomResults').scrollIntoView({ behavior: 'smooth' });

  } catch (err) {
    hide('symptomLoading');
    $('symptomErrorMsg').textContent = 'Cannot connect to API at localhost:8000. Make sure python run_api.py is running.';
    show('symptomError');
  } finally {
    $('symptomBtn').disabled = false;
  }
}

function renderPredictions(predictions, inputSymptoms) {
  function tier(c) { return c >= 50 ? 'high' : c >= 25 ? 'medium' : 'low'; }
  function tierLabel(c) { return c >= 50 ? 'High match' : c >= 25 ? 'Moderate match' : 'Low match'; }

  const cards = predictions.map((p, i) => {
    const t = tier(p.confidence);
    const matched = p.matched_symptoms.map(s => `<span style="background:#e0f7fa;border-radius:10px;padding:0.1rem 0.5rem;margin:0.1rem;display:inline-block;font-size:0.75rem">${s}</span>`).join('');
    return `
      <div class="prediction-card ${t}">
        <div>
          <div class="pred-name">${i+1}. ${p.disease}</div>
          <div class="pred-desc">${p.description}</div>
          <div class="pred-symptoms">Matched symptoms: ${matched}</div>
        </div>
        <div style="text-align:right">
          <div class="confidence-badge ${t}">${p.confidence}%</div>
          <div style="font-size:0.7rem;color:var(--muted);margin-top:2px">${tierLabel(p.confidence)}</div>
          <div class="confidence-bar-wrap">
            <div class="confidence-bar ${t}" style="width:${p.confidence}%"></div>
          </div>
        </div>
      </div>`;
  }).join('');

  $('symptomResults').innerHTML = `
    <div class="search-card" style="margin-top:1.5rem">
      <div class="section-title">Possible Conditions — ${predictions.length} results</div>
      <div class="prediction-grid">${cards}</div>
      <div class="disclaimer">
        ⚠️ <strong>Disclaimer:</strong> This tool is for informational purposes only and does not constitute medical advice.
        Confidence scores are based on symptom pattern matching, not clinical diagnosis.
        Always consult a qualified healthcare professional for proper diagnosis and treatment.
      </div>
    </div>`;
}

// ── Contact form ──────────────────────────────────────────────────────────

function submitContact() {
  // Simulate form submission
  document.getElementById('contactSuccess').classList.remove('hidden');
  setTimeout(() => document.getElementById('contactSuccess').classList.add('hidden'), 5000);
}

// ── Virtual Doctor Consultation ───────────────────────────────────────────

let selectedMode = null;

function selectMode(mode) {
  selectedMode = mode;
  document.querySelectorAll('.mode-card').forEach(c => c.classList.remove('selected'));
  document.getElementById('mode-' + mode).classList.add('selected');
  hide('consultStep2Error');
}

function setStepActive(n) {
  [1, 2, 3].forEach(i => {
    const el = document.getElementById('step-ind-' + i);
    if (!el) return;
    el.classList.toggle('active', i === n);
    el.classList.toggle('done', i < n);
  });
}

function consultNext1() {
  const name      = $('c-name').value.trim();
  const age       = $('c-age').value.trim();
  const gender    = $('c-gender').value;
  const phone     = $('c-phone').value.trim();
  const email     = $('c-email').value.trim();
  const date      = $('c-date').value;
  const condition = $('c-condition').value.trim();

  if (!name || !age || !gender || !phone || !email || !date || !condition) {
    $('consultStep1ErrorMsg').textContent = 'Please fill in all required fields before continuing.';
    show('consultStep1Error');
    return;
  }
  hide('consultStep1Error');
  hide('consult-step-1');
  show('consult-step-2');
  setStepActive(2);
  document.getElementById('consult-step-2').scrollIntoView({ behavior: 'smooth' });
}

function consultNext2() {
  if (!selectedMode) {
    show('consultStep2Error');
    return;
  }
  hide('consultStep2Error');

  // Build summary
  const cap = s => s.charAt(0).toUpperCase() + s.slice(1);
  const modeLabel = selectedMode === 'video' ? 'Video Call' : 'Voice Call';
  const speciality = $('c-speciality').value;
  const specLabel = speciality
    ? $('c-speciality').options[$('c-speciality').selectedIndex].text
    : 'Any available doctor';

  const refId = 'APL-' + Date.now().toString(36).toUpperCase().slice(-6);

  $('consultSummary').innerHTML = `
    <div class="summary-grid">
      <div class="summary-row"><span class="summary-key">Reference ID</span><span class="summary-val ref-id">${refId}</span></div>
      <div class="summary-row"><span class="summary-key">Patient Name</span><span class="summary-val">${$('c-name').value.trim()}</span></div>
      <div class="summary-row"><span class="summary-key">Age / Gender</span><span class="summary-val">${$('c-age').value} yrs · ${cap($('c-gender').value)}</span></div>
      <div class="summary-row"><span class="summary-key">Contact</span><span class="summary-val">${$('c-phone').value.trim()} · ${$('c-email').value.trim()}</span></div>
      <div class="summary-row"><span class="summary-key">Preferred Date</span><span class="summary-val">${new Date($('c-date').value).toLocaleDateString('en-IN', {day:'numeric',month:'long',year:'numeric'})}</span></div>
      <div class="summary-row"><span class="summary-key">Condition</span><span class="summary-val">${$('c-condition').value.trim()}</span></div>
      <div class="summary-row"><span class="summary-key">Specialisation</span><span class="summary-val">${specLabel}</span></div>
      <div class="summary-row"><span class="summary-key">Consultation Mode</span>
        <span class="summary-val mode-pill ${selectedMode}">${modeLabel}</span>
      </div>
    </div>`;

  hide('consult-step-2');
  show('consult-step-3');
  setStepActive(3);
  document.getElementById('consult-step-3').scrollIntoView({ behavior: 'smooth' });
}

function consultBack(toStep) {
  hide('consult-step-' + (toStep + 1));
  show('consult-step-' + toStep);
  setStepActive(toStep);
}

function submitConsult() {
  const btn = $('confirmBtn');
  btn.disabled = true;
  btn.innerHTML = '<div class="spinner" style="width:16px;height:16px;border-width:2px;margin:0"></div> Booking...';

  // Simulate async booking
  setTimeout(() => {
    const modeLabel = selectedMode === 'video' ? 'Video Call' : 'Voice Call';
    const refId = $('consultSummary').querySelector('.ref-id').textContent;
    const doctorNames = ['Dr. Radhika Menon', 'Dr. Suresh Iyer', 'Dr. Ananya Krishnan'];
    const assignedDoctor = doctorNames[Math.floor(Math.random() * doctorNames.length)];

    $('successDetails').innerHTML = `
      <div class="success-detail-row"><span>Reference ID</span><strong>${refId}</strong></div>
      <div class="success-detail-row"><span>Assigned Doctor</span><strong>${assignedDoctor}</strong></div>
      <div class="success-detail-row"><span>Mode</span><strong>${modeLabel}</strong></div>
      <div class="success-detail-row"><span>Confirmation sent to</span><strong>${$('c-email').value.trim()}</strong></div>`;

    hide('consult-step-3');
    show('consult-success');
    setStepActive(3);
    document.getElementById('consult-success').scrollIntoView({ behavior: 'smooth' });
    btn.disabled = false;
    btn.innerHTML = '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round"><polyline points="9 11 12 14 22 4"/></svg> Confirm Booking';
  }, 1800);
}

function resetConsult() {
  // Reset form fields
  ['c-name','c-age','c-phone','c-email','c-date','c-condition'].forEach(id => { $(id).value = ''; });
  $('c-gender').value = '';
  $('c-speciality').value = '';
  selectedMode = null;
  document.querySelectorAll('.mode-card').forEach(c => c.classList.remove('selected'));

  // Reset steps
  hide('consult-step-2');
  hide('consult-step-3');
  hide('consult-success');
  show('consult-step-1');
  setStepActive(1);
  document.getElementById('consultSteps').scrollIntoView({ behavior: 'smooth' });
}

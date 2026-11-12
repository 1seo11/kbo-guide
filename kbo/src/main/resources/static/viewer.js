'use strict';
const $ = selector => document.querySelector(selector);
const form = $('#filters');
const selected = new Map();
let page = 0, totalPages = 0, loading = false, requestVersion = 0;

const TEAMS = {
  HT: 'KIA', SS: '삼성', LG: 'LG', OB: '두산', KT: 'KT',
  SK: 'SSG', LT: '롯데', HH: '한화', NC: 'NC', WO: '키움'
};

const ROLES = {
  batter: '타자',
  starter: '선발투수',
  reliever: '구원투수'
};

const num = v => (v === null || v === undefined || v === '' || Number.isNaN(Number(v))) ? null : Number(v);

const number = (value, digits = 2, fallback = '—') => {
  const n = num(value);
  return n === null ? fallback : n.toLocaleString('ko-KR', {
    minimumFractionDigits: digits === 0 ? 0 : Math.min(digits, 2),
    maximumFractionDigits: digits
  });
};

const signedNumber = (value, digits = 2, fallback = '평가 보류') => {
  const n = num(value);
  if (n === null) return fallback;
  return `${n > 0 ? '+' : ''}${n.toFixed(digits)}`;
};

function fmtSalary(p) {
  const amount = num(p?.salary_amount);
  if (amount === null) return '연봉 미확인';
  const cur = p?.salary_currency;
  if (cur === 'KRW') {
    const man = Math.round(amount / 10000);
    if (man >= 10000) {
      const eok = Math.floor(man / 10000);
      const rem = man % 10000;
      return rem > 0 ? `${eok}억 ${rem.toLocaleString('ko-KR')}만 원` : `${eok}억 원`;
    }
    return `${man.toLocaleString('ko-KR')}만 원`;
  }
  if (cur === 'USD') return `$${amount.toLocaleString('en-US')}`;
  if (cur === 'JPY') return `¥${amount.toLocaleString('en-US')}`;
  return `${amount.toLocaleString('ko-KR')} ${cur || ''}`.trim();
}

function fmtCohort(c) {
  if (!c) return '비교군 미확인';
  if (c === 'foreign') return '외국인';
  if (c === 'asia_quota') return '아시아쿼터';
  if (c.startsWith('domestic_')) return `국내 ${c.slice(9)}년차`;
  return c;
}

function fmtTeams(teamsStr) {
  if (!teamsStr) return '미확인';
  return teamsStr.split('|').filter(Boolean).map(t => TEAMS[t] || t).join('·');
}

function fmtExposure(roleKey, s) {
  if (!s) return '—';
  if (roleKey === 'batter') {
    const pa = num(s.official_PA);
    return pa !== null ? `${Math.round(pa)} 타석` : '—';
  }
  const outs = num(s.official_outs);
  if (outs === null) return '—';
  const ip = Math.floor(outs / 3);
  const rem = outs % 3;
  return rem ? `${ip} ${rem}/3 이닝` : `${ip} 이닝`;
}

function computeTier(s, v, sortMode = 'value') {
  if (sortMode === 'performance') {
    const pct = num(s?.performance_percentile);
    const perf = num(s?.performance_score);
    if (perf === null || pct === null) return { code: 'HOLD', label: '보류' };
    if (pct >= 92) return { code: 'OP', label: 'OP' };
    if (pct >= 75) return { code: '1', label: '1티어' };
    if (pct >= 50) return { code: '2', label: '2티어' };
    if (pct >= 30) return { code: '3', label: '3티어' };
    if (pct >= 15) return { code: '4', label: '4티어' };
    return { code: '5', label: '5티어' };
  }
  const gap = num(v?.standardized_gap);
  if (gap === null) return { code: 'HOLD', label: '보류' };
  if (gap >= 1.35) return { code: 'OP', label: 'OP' };
  if (gap >= 0.65) return { code: '1', label: '1티어' };
  if (gap >= 0.05) return { code: '2', label: '2티어' };
  if (gap >= -0.55) return { code: '3', label: '3티어' };
  if (gap >= -1.15) return { code: '4', label: '4티어' };
  return { code: '5', label: '5티어' };
}

function node(tag, text, className) {
  const el = document.createElement(tag);
  if (text != null) el.textContent = text;
  if (className) el.className = className;
  return el;
}

function message(text) { $('#message').textContent = text; }

async function api(path) {
  const response = await fetch(`/api/v1${path}`, { headers: { Accept: 'application/json' } });
  let body;
  try { body = await response.json(); } catch { throw new Error('응답을 읽을 수 없습니다. 서버 연결을 확인해 주세요.'); }
  if (!response.ok) throw new Error(body.message || `요청에 실패했습니다 (${response.status}).`);
  return body;
}

function syncSelection() {
  $('#compare').textContent = `선수 비교 (${selected.size}/4)`;
  $('#compare').disabled = selected.size < 2;
}

function syncPages() {
  $('#previous').disabled = loading || page <= 0;
  $('#next').disabled = loading || page + 1 >= totalPages;
}

function openPlayerInTierPage(playerId, roleKey) {
  window.location.href = `/data-players.html?player=${encodeURIComponent(playerId)}&role=${encodeURIComponent(roleKey)}`;
}

function renderPlayers(result, roleKey, sortMode) {
  if (typeof renderSpotlightCards === 'function') {
    renderSpotlightCards(result, roleKey, sortMode);
  }
  $('#players').replaceChildren();
  $('#result-title').textContent = `2026 시즌 ${ROLES[roleKey] || '선수'} ${number(result.totalElements, 0)}명`;
  totalPages = result.totalPages;
  $('#page-info').textContent = totalPages ? `${page + 1} / ${totalPages} 페이지` : '결과 없음';

  if (!result.content.length) {
    const row = node('tr');
    const cell = node('td', '조건에 맞는 선수가 없습니다.');
    cell.colSpan = 9;
    row.append(cell);
    $('#players').append(row);
    return;
  }

  result.content.forEach((item, idx) => {
    const p = item.player;
    const s = (item.scores && item.scores[0]) || {};
    const v = (item.values && item.values[0]) || {};
    const rankNum = page * 20 + idx + 1;
    const rowKey = `${p.player_id}:${roleKey}`;

    const row = node('tr');
    const checkbox = node('input');
    checkbox.type = 'checkbox';
    checkbox.checked = selected.has(rowKey);
    checkbox.setAttribute('aria-label', `${p.season_name} 비교 선택`);
    checkbox.addEventListener('change', () => {
      if (checkbox.checked && selected.size >= 4) {
        checkbox.checked = false;
        message('최대 4명까지 선택할 수 있습니다.');
        return;
      }
      checkbox.checked ? selected.set(rowKey, { item, roleKey }) : selected.delete(rowKey);
      syncSelection();
      message('');
      $('#compare-panel').hidden = true;
    });

    const choice = node('td');
    choice.append(checkbox);
    row.append(choice, node('td', `#${rankNum}`));

    const nameCell = node('td');
    const button = node('button', p.season_name, 'player-link');
    button.type = 'button';
    button.addEventListener('click', () => openPlayerInTierPage(p.player_id, roleKey));
    nameCell.append(button);
    row.append(nameCell);

    const teamPos = `${fmtTeams(p.teams)} · ${p.primary_position || ROLES[roleKey]}`;
    row.append(node('td', teamPos));

    const tier = computeTier(s, v, sortMode);
    const tierTd = node('td');
    tierTd.append(node('span', tier.label, `tier-badge tier-${tier.code}`));
    row.append(tierTd);

    const cohortText = fmtCohort(v.value_cohort || p.value_cohort);
    row.append(node('td', `${fmtSalary(p)} · ${cohortText}`));
    row.append(node('td', fmtExposure(roleKey, s)));

    const gap = num(v.standardized_gap);
    row.append(node('td', signedNumber(gap, 2), gap !== null ? (gap >= 0 ? 'positive' : 'negative') : ''));
    row.append(node('td', `${number(s.performance_score, 2)}점`));

    $('#players').append(row);
  });
}

async function loadRankings() {
  const version = ++requestVersion;
  loading = true;
  syncPages();
  message('선수 목록을 불러오는 중…');

  const roleKey = form.elements.type?.value || 'batter';
  const sortMode = form.elements.sort?.value || 'value';
  const q = (form.elements.q?.value || '').trim();
  const team = form.elements.team?.value || '';
  const position = form.elements.position?.value || '';

  const params = new URLSearchParams({
    season: '2026',
    role: roleKey,
    sort: sortMode,
    scoredOnly: 'true',
    page: String(page),
    size: '20'
  });
  if (q) params.set('q', q);
  if (team) params.set('team', team);
  if (position) params.set('position', position);

  try {
    const result = await api(`/dataset/players?${params}`);
    if (version !== requestVersion) return;
    if (form.elements.direction?.value === 'asc' && result.content) {
      result.content = [...result.content].reverse();
    }
    renderPlayers(result, roleKey, sortMode);
    message('');
  } catch (error) {
    if (version !== requestVersion) return;
    $('#players').replaceChildren();
    $('#player-cards').replaceChildren(node('p', '선수 목록을 불러오지 못했습니다.', 'board-empty'));
    if (typeof syncCardButtons === 'function') syncCardButtons();
    totalPages = 0;
    $('#result-title').textContent = '조회 실패';
    $('#page-info').textContent = '—';
    message(error.message);
  } finally {
    if (version === requestVersion) {
      loading = false;
      syncPages();
    }
  }
}

form.addEventListener('submit', event => {
  event.preventDefault();
  page = 0;
  loadRankings();
});

form.elements.type?.addEventListener('change', () => {
  page = 0;
  loadRankings();
});

$('#previous').addEventListener('click', () => {
  if (!loading && page > 0) { page--; loadRankings(); }
});
$('#next').addEventListener('click', () => {
  if (!loading && page + 1 < totalPages) { page++; loadRankings(); }
});
$('#clear-selection').addEventListener('click', () => {
  selected.clear();
  syncSelection();
  $('#compare-panel').hidden = true;
  $('#players').querySelectorAll('input').forEach(el => { el.checked = false; });
});
$('#close-detail')?.addEventListener('click', () => { $('#detail-panel').hidden = true; });
$('#close-comparison').addEventListener('click', () => { $('#compare-panel').hidden = true; });

$('#compare').addEventListener('click', () => {
  if (selected.size < 2) return;
  const entries = [...selected.values()];
  const table = $('#comparison');
  table.replaceChildren();
  const head = node('thead'), names = node('tr');
  names.append(node('th', '지표'));
  entries.forEach(({ item }) => names.append(node('th', item.player.season_name)));
  head.append(names);
  table.append(head);

  const body = node('tbody');
  const rows = [
    ['구단 · 포지션', ({ item, roleKey }) => `${fmtTeams(item.player.teams)} · ${item.player.primary_position || ROLES[roleKey]}`],
    ['티어', ({ item }) => computeTier(item.scores?.[0], item.values?.[0], 'value').label],
    ['연봉', ({ item }) => fmtSalary(item.player)],
    ['비교군', ({ item }) => fmtCohort(item.values?.[0]?.value_cohort || item.player.value_cohort)],
    ['가성비 지수', ({ item }) => signedNumber(item.values?.[0]?.standardized_gap, 2)],
    ['실력점수', ({ item }) => `${number(item.scores?.[0]?.performance_score, 2)}점`],
    ['포지션 보정 실력', ({ item }) => `${number(item.values?.[0]?.value_performance_score, 2)}점`],
    ['출전량', ({ item, roleKey }) => fmtExposure(roleKey, item.scores?.[0])]
  ];
  for (const [label, format] of rows) {
    const row = node('tr');
    row.append(node('th', label));
    entries.forEach(entry => row.append(node('td', format(entry))));
    body.append(row);
  }
  table.append(body);
  $('#compare-panel').hidden = false;
  $('#compare-panel').scrollIntoView({ behavior: 'smooth', block: 'start' });
});

async function init() {
  syncPages();
  await loadRankings();
}
document.addEventListener('DOMContentLoaded', init);

'use strict';

const TEAMS = {
  HT: 'KIA', SS: '삼성', LG: 'LG', OB: '두산', KT: 'KT',
  SK: 'SSG', LT: '롯데', HH: '한화', NC: 'NC', WO: '키움'
};

const ROLES = {
  batter: '타자',
  starter: '선발투수',
  reliever: '구원투수'
};

const FEATURE_NAMES = {
  two_strike: '2S 이후 출루',
  risp: '득점권 성과 (타자 적시타 / 투수 위기억제)',
  gdp_avoidance: '병살타 억제',
  third_conversion: '3루 주자 득점 전환',
  long_quality_start: '선발 이닝·실점 결합'
};

const HOLD_REASONS = {
  performance_unavailable: '출전 기준 미달',
  position_missing: '포지션 미확인',
  position_unverified: '포지션 검증 중',
  cohort_unverified: '연차·비교군 미확인',
  salary_missing: '연봉 미확인',
  partial_or_nonannual_salary: '급여 유형·자료 대조 필요',
  group_below_5: '비교군 표본 5명 미만',
  salary_coverage_below_50pct: '연봉 확보율 50% 미만',
  zero_variance: '비교군 분산 부족',
  currency_missing: '통화 미확인'
};

const INITIALS = 'ㄱㄲㄴㄷㄸㄹㅁㅂㅃㅅㅆㅇㅈㅉㅊㅋㅌㅍㅎ';
const CHOSUNG_GROUP = {
  'ㄱ': ['ㄱ', 'ㄲ'], 'ㄴ': ['ㄴ'], 'ㄷ': ['ㄷ', 'ㄸ'], 'ㄹ': ['ㄹ'],
  'ㅁ': ['ㅁ'], 'ㅂ': ['ㅂ', 'ㅃ'], 'ㅅ': ['ㅅ', 'ㅆ'], 'ㅇ': ['ㅇ'],
  'ㅈ': ['ㅈ', 'ㅉ'], 'ㅊ': ['ㅊ'], 'ㅋ': ['ㅋ'], 'ㅌ': ['ㅌ'],
  'ㅍ': ['ㅍ'], 'ㅎ': ['ㅎ']
};

const state = {
  season: 2026,
  role: 'batter',        // 'batter' | 'starter' | 'reliever' | 'all'
  sort: 'value',         // 'value' | 'performance' | 'adj' | 'salary' | 'pa'
  sortDir: 'desc',
  position: '',
  team: '',
  cohort: '',
  chosung: '',
  localQuery: '',
  tierFilter: '',        // '' | 'OP' | '1' | '2' | '3' | '4' | '5' | 'HOLD'
  scoredOnly: true,
  valueOnly: false,
  selectedKey: null,     // `${player_id}:${season}:${role}`
  standaloneDetail: false,
  seasonCache: new Map(),
  dropdownIndex: -1,
  dropdownMatches: []
};

let detailAbort = null;

function getInitials(str = '') {
  let out = '';
  for (const ch of String(str)) {
    const code = ch.charCodeAt(0);
    out += (code >= 0xAC00 && code <= 0xD7A3)
      ? INITIALS[Math.floor((code - 0xAC00) / 588)]
      : ch;
  }
  return out;
}

function el(tag, text, cls) {
  const node = document.createElement(tag);
  if (text != null) node.textContent = text;
  if (cls) node.className = cls;
  return node;
}

function num(v) {
  if (v === null || v === undefined || v === '' || Number.isNaN(Number(v))) return null;
  return Number(v);
}

function fmt(v, digits = 2, fallback = '미산출') {
  const n = num(v);
  if (n === null) return fallback;
  return n.toLocaleString('ko-KR', {
    minimumFractionDigits: digits === 0 ? 0 : Math.min(digits, 2),
    maximumFractionDigits: digits
  });
}

function fmtSigned(v, digits = 2, fallback = '평가 보류') {
  const n = num(v);
  if (n === null) return fallback;
  const prefix = n > 0 ? '+' : '';
  return `${prefix}${n.toFixed(digits)}`;
}

function fmtPercent(v, digits = 0) {
  const n = num(v);
  if (n === null) return '미산출';
  return `${(n * 100).toFixed(digits)}%`;
}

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

function salarySortValue(p) {
  const amount = num(p?.salary_amount);
  if (amount === null) return null;
  const cur = p?.salary_currency;
  if (cur === 'USD') return amount * 1380;
  if (cur === 'JPY') return amount * 9.2;
  return amount;
}

function fmtCohort(c) {
  if (!c) return '비교군 미확인';
  if (c === 'foreign') return '외국인';
  if (c === 'asia_quota') return '아시아쿼터';
  if (c.startsWith('domestic_')) return `국내 ${c.slice(9)}년차`;
  return c;
}

function fmtHoldReason(v) {
  if (!v || !v.hold_reasons) return '평가 자료 확인 중';
  return v.hold_reasons
    .split('|')
    .map(code => HOLD_REASONS[code] || '자료 검토 필요')
    .join(' · ');
}

function fmtTeamList(teamsStr) {
  if (!teamsStr) return '미확인';
  return teamsStr
    .split('|')
    .filter(Boolean)
    .map(t => TEAMS[t] || t)
    .join('·');
}

function fmtExposure(role, s) {
  if (!s) return '—';
  if (role === 'batter') {
    const pa = num(s.official_PA);
    return pa !== null ? `${Math.round(pa)} 타석` : '—';
  }
  const outs = num(s.official_outs);
  if (outs === null) return '—';
  const ip = Math.floor(outs / 3);
  const rem = outs % 3;
  return rem ? `${ip} ${rem}/3 이닝` : `${ip} 이닝`;
}

function exposureSortValue(role, s) {
  if (!s) return null;
  return role === 'batter' ? num(s.official_PA) : num(s.official_outs);
}

/**
 * 티어 산출 (가성비 기준 또는 실력 백분위 기준)
 */
function computeTier(entry, mode = state.sort) {
  if (mode === 'performance') {
    const pct = num(entry.score?.performance_percentile);
    const perf = num(entry.score?.performance_score);
    if (perf === null || pct === null) return { code: 'HOLD', label: '보류' };
    if (pct >= 92) return { code: 'OP', label: 'OP' };
    if (pct >= 75) return { code: '1', label: '1티어' };
    if (pct >= 50) return { code: '2', label: '2티어' };
    if (pct >= 30) return { code: '3', label: '3티어' };
    if (pct >= 15) return { code: '4', label: '4티어' };
    return { code: '5', label: '5티어' };
  }
  const gap = num(entry.value?.standardized_gap);
  if (gap === null) return { code: 'HOLD', label: '보류' };
  if (gap >= 1.35) return { code: 'OP', label: 'OP' };
  if (gap >= 0.65) return { code: '1', label: '1티어' };
  if (gap >= 0.05) return { code: '2', label: '2티어' };
  if (gap >= -0.55) return { code: '3', label: '3티어' };
  if (gap >= -1.15) return { code: '4', label: '4티어' };
  return { code: '5', label: '5티어' };
}

function createTierBadge(tier, compact = false) {
  const span = el('span', compact && tier.code !== 'OP' && tier.code !== 'HOLD' ? `${tier.code}T` : tier.label, `tier-badge tier-${tier.code}`);
  return span;
}

async function apiGet(url, signal) {
  const r = await fetch(url, { signal });
  if (!r.ok) {
    throw new Error(r.status === 404 ? '선수 정보를 찾을 수 없습니다.' : '데이터를 불러오지 못했습니다.');
  }
  return r.json();
}

/**
 * 2026 시즌의 모든 역할(batter, starter, reliever) 데이터를 병렬 로드하여 캐시합니다.
 */
async function loadSeasonEntries(season = 2026) {
  if (state.seasonCache.has(season)) {
    return state.seasonCache.get(season);
  }
  const roles = ['batter', 'starter', 'reliever'];
  const allEntries = [];

  await Promise.all(roles.map(async role => {
    const first = await apiGet(`/api/v1/dataset/players?season=${season}&role=${role}&scoredOnly=false&size=100&page=0`);
    const pages = [first.content || []];
    const totalPages = first.totalPages || 1;
    if (totalPages > 1) {
      const more = await Promise.all(
        Array.from({ length: totalPages - 1 }, (_, i) =>
          apiGet(`/api/v1/dataset/players?season=${season}&role=${role}&scoredOnly=false&size=100&page=${i + 1}`)
        )
      );
      for (const m of more) pages.push(m.content || []);
    }
    for (const item of pages.flat()) {
      const p = item.player;
      const s = (item.scores && item.scores[0]) || {};
      const v = (item.values && item.values[0]) || {};
      const name = p.season_name || p.current_name || '';
      allEntries.push({
        entryKey: `${p.player_id}:${p.season}:${role}`,
        playerId: p.player_id,
        season: Number(p.season),
        role,
        player: p,
        score: s,
        value: v,
        photoUrl: item.photoUrl,
        name,
        nameLower: name.toLowerCase(),
        currentNameLower: (p.current_name || '').toLowerCase(),
        initials: getInitials(name),
        firstInitial: getInitials(name).charAt(0),
        teamsList: (p.teams || '').split('|').filter(Boolean),
        primaryPosition: p.primary_position || (role === 'batter' ? '타자' : '투수'),
        cohort: v?.value_cohort || p?.value_cohort || ''
      });
    }
  }));

  state.seasonCache.set(season, allEntries);
  return allEntries;
}

function matchesSearchQuery(entry, q) {
  if (!q) return true;
  const query = q.trim().toLowerCase();
  if (!query) return true;
  return (
    entry.nameLower.includes(query) ||
    entry.currentNameLower.includes(query) ||
    entry.initials.includes(query)
  );
}

function getFilteredEntries() {
  const all = state.seasonCache.get(state.season) || [];

  const updateCounts = roleName =>
    all.filter(e =>
      (roleName === 'all' || e.role === roleName) &&
      (!state.scoredOnly || num(e.score?.performance_score) !== null) &&
      (!state.valueOnly || num(e.value?.standardized_gap) !== null)
    ).length;

  document.querySelector('#count-batter').textContent = updateCounts('batter');
  document.querySelector('#count-starter').textContent = updateCounts('starter');
  document.querySelector('#count-reliever').textContent = updateCounts('reliever');
  document.querySelector('#count-all').textContent = updateCounts('all');

  const filtered = all.filter(e => {
    if (state.role !== 'all' && e.role !== state.role) return false;
    if (state.scoredOnly && num(e.score?.performance_score) === null) return false;
    if (state.valueOnly && num(e.value?.standardized_gap) === null) return false;
    if (state.position && e.primaryPosition !== state.position) return false;
    if (state.team && !e.teamsList.includes(state.team)) return false;
    if (state.cohort && e.cohort !== state.cohort) return false;
    if (state.chosung) {
      const allowed = CHOSUNG_GROUP[state.chosung] || [state.chosung];
      if (!allowed.includes(e.firstInitial)) return false;
    }
    if (state.localQuery && !matchesSearchQuery(e, state.localQuery)) return false;
    return true;
  });

  const sortMode = state.sort;
  const dir = state.sortDir === 'asc' ? 1 : -1;

  filtered.sort((a, b) => {
    let va = null, vb = null;
    if (sortMode === 'value') {
      va = num(a.value?.standardized_gap);
      vb = num(b.value?.standardized_gap);
    } else if (sortMode === 'performance') {
      va = num(a.score?.performance_score);
      vb = num(b.score?.performance_score);
    } else if (sortMode === 'adj') {
      va = num(a.value?.value_performance_score) ?? num(a.score?.performance_score);
      vb = num(b.value?.value_performance_score) ?? num(b.score?.performance_score);
    } else if (sortMode === 'salary') {
      va = salarySortValue(a.player);
      vb = salarySortValue(b.player);
    } else if (sortMode === 'pa') {
      va = exposureSortValue(a.role, a.score);
      vb = exposureSortValue(b.role, b.score);
    }

    if (va === null && vb === null) {
      const pa = num(a.score?.performance_score);
      const pb = num(b.score?.performance_score);
      if (pa !== null && pb !== null && pa !== pb) return pb - pa;
      return a.name.localeCompare(b.name, 'ko');
    }
    if (va === null) return 1;
    if (vb === null) return -1;
    if (va !== vb) return (va - vb) * dir;
    return a.name.localeCompare(b.name, 'ko');
  });

  return filtered;
}

function renderPortraitGrid(entries) {
  const grid = document.querySelector('#cards');
  grid.replaceChildren();
  document.querySelector('#grid-count').textContent = `${entries.length}명`;

  if (!entries.length) {
    grid.append(el('p', '조건에 맞는 선수가 없습니다.', 'empty'));
    return;
  }

  const tierMode = state.sort === 'performance' ? 'performance' : 'value';

  for (const item of entries) {
    const tile = el('button', null, 'ps-portrait-tile');
    tile.type = 'button';
    if (state.selectedKey === item.entryKey) tile.classList.add('selected');

    const avatarWrap = el('div', null, 'tile-avatar-wrap');
    if (item.photoUrl) {
      const img = el('img');
      img.src = item.photoUrl;
      img.alt = `${item.name} 사진`;
      img.loading = 'lazy';
      img.addEventListener('error', () => {
        img.replaceWith(el('div', item.name.slice(0, 1), 'tile-placeholder'));
      }, { once: true });
      avatarWrap.append(img);
    } else {
      avatarWrap.append(el('div', item.name.slice(0, 1), 'tile-placeholder'));
    }

    const teamTag = el('span', fmtTeamList(item.player.teams), 'tile-team-tag');
    const tier = computeTier(item, tierMode);
    const tierTag = el('span', tier.code === 'HOLD' ? '보류' : tier.code === 'OP' ? 'OP' : `${tier.code}T`, `tile-tier-tag tier-${tier.code}`);
    avatarWrap.append(teamTag, tierTag);

    const nameEl = el('div', item.name, 'tile-name');
    const primaryStat = tierMode === 'performance'
      ? `실력 ${fmt(item.score?.performance_score, 1, '-')}`
      : `가성비 ${fmtSigned(item.value?.standardized_gap, 2, '보류')}`;
    const subEl = el('div', `${item.primaryPosition} · ${primaryStat}`, 'tile-sub');

    tile.append(avatarWrap, nameEl, subEl);
    tile.addEventListener('click', () => {
      selectPlayer(item.playerId, item.season, item.role);
    });
    grid.append(tile);
  }
}

function renderTierSummaryChips(entries) {
  const bar = document.querySelector('#tier-summary-bar');
  bar.replaceChildren();
  const tierMode = state.sort === 'performance' ? 'performance' : 'value';
  const counts = { ALL: entries.length, OP: 0, '1': 0, '2': 0, '3': 0, '4': 0, '5': 0, HOLD: 0 };

  for (const item of entries) {
    const t = computeTier(item, tierMode);
    counts[t.code] = (counts[t.code] || 0) + 1;
  }

  const chips = [
    { code: '', label: `전체 ${counts.ALL}` },
    { code: 'OP', label: `OP ${counts.OP}` },
    { code: '1', label: `1티어 ${counts['1']}` },
    { code: '2', label: `2티어 ${counts['2']}` },
    { code: '3', label: `3티어 ${counts['3']}` },
    { code: '4', label: `4티어 ${counts['4']}` },
    { code: '5', label: `5티어 ${counts['5']}` },
    { code: 'HOLD', label: `보류 ${counts.HOLD}` }
  ];

  for (const c of chips) {
    if (c.code !== '' && counts[c.code] === 0) continue;
    const btn = el('button', c.label, `ps-tier-filter-chip${state.tierFilter === c.code ? ' active' : ''}`);
    btn.type = 'button';
    btn.addEventListener('click', () => {
      state.tierFilter = state.tierFilter === c.code ? '' : c.code;
      renderAll();
    });
    bar.append(btn);
  }
}

function renderTierTable(entries) {
  const tbody = document.querySelector('#tier-tbody');
  tbody.replaceChildren();

  const tierMode = state.sort === 'performance' ? 'performance' : 'value';
  const roleTitle = state.role === 'all' ? '전체 역할 통합' : ROLES[state.role];
  const posTitle = state.position ? ` · ${state.position}` : '';
  const teamTitle = state.team ? ` · ${TEAMS[state.team]}` : '';
  document.querySelector('#table-title').textContent =
    `2026 시즌 ${roleTitle}${posTitle}${teamTitle} ${tierMode === 'performance' ? '실력점수' : '가성비'} 티어 랭킹`;

  renderTierSummaryChips(entries);

  const visibleEntries = state.tierFilter
    ? entries.filter(e => computeTier(e, tierMode).code === state.tierFilter)
    : entries;

  document.querySelector('#results-status').textContent =
    `조회 ${visibleEntries.length}명 · ${state.sort === 'performance' ? '실력점수' : '가성비 지수'} 기준 정렬`;

  document.querySelectorAll('.ps-tier-table th.sortable').forEach(th => {
    const col = th.dataset.col;
    const arrow = th.querySelector('.sort-arrow');
    if (col === state.sort) {
      th.classList.add('active-sort');
      if (arrow) arrow.textContent = state.sortDir === 'asc' ? '▲' : '▼';
    } else {
      th.classList.remove('active-sort');
      if (arrow) arrow.textContent = '';
    }
  });

  if (!visibleEntries.length) {
    const tr = el('tr');
    const td = el('td', '검색·필터 조건에 맞는 선수가 없습니다.', 'empty');
    td.colSpan = 8;
    tr.append(td);
    tbody.append(tr);
    return;
  }

  visibleEntries.forEach((item, idx) => {
    const p = item.player;
    const s = item.score;
    const v = item.value;
    const tr = el('tr');
    if (state.selectedKey === item.entryKey) tr.classList.add('selected-row');

    // 1. 순위
    const rankTd = el('td', `#${idx + 1}`, `col-rank${idx < 3 ? ' rank-top' : ''}`);

    // 2. 선수 (초상화 + 이름 + 구단 + 포지션)
    const playerTd = el('td');
    const cellWrap = el('div', null, 'row-player-cell');
    if (item.photoUrl) {
      const img = el('img', null, 'row-avatar');
      img.src = item.photoUrl;
      img.alt = `${item.name} 사진`;
      img.loading = 'lazy';
      img.addEventListener('error', () => {
        img.replaceWith(el('div', item.name.slice(0, 1), 'mini-placeholder'));
      }, { once: true });
      cellWrap.append(img);
    } else {
      cellWrap.append(el('div', item.name.slice(0, 1), 'mini-placeholder'));
    }

    const info = el('div', null, 'row-player-info');
    const nameRow = el('div', null, 'row-player-name');
    nameRow.append(el('span', item.name));

    const subRow = el('div', null, 'row-player-sub');
    subRow.append(
      el('span', fmtTeamList(p.teams), 'team-pill'),
      el('span', `${item.primaryPosition} · ${ROLES[item.role]}`)
    );
    info.append(nameRow, subRow);
    cellWrap.append(info);
    playerTd.append(cellWrap);

    // 3. 티어 배지
    const tierTd = el('td');
    const tier = computeTier(item, tierMode);
    tierTd.append(createTierBadge(tier));

    // 4. 가성비 지수 + 게이지 바
    const valTd = el('td', null, 'metric-cell');
    const gap = num(v?.standardized_gap);
    const valTop = el('div', null, 'metric-top');
    if (gap !== null) {
      const valSpan = el('span', fmtSigned(gap, 2), `metric-val ${gap >= 0 ? 'pos' : 'neg'}`);
      const rankInfo = v.standardized_gap_rank && v.group_n
        ? `연차군 ${v.standardized_gap_rank}/${v.group_n}위`
        : '';
      valTop.append(valSpan, el('span', rankInfo, 'metric-sub'));
      const track = el('div', null, 'gauge-track');
      const pct = Math.max(6, Math.min(100, Math.round(((gap + 2.5) / 5) * 100)));
      const fill = el('div', null, `gauge-fill ${gap >= 1.2 ? 'purple' : gap >= 0 ? 'emerald' : 'rose'}`);
      fill.style.width = `${pct}%`;
      track.append(fill);
      valTd.append(valTop, track);
    } else {
      valTop.append(el('span', '평가 보류', 'metric-sub'));
      valTd.append(valTop, el('div', fmtHoldReason(v), 'metric-sub'));
    }

    // 5. 실력점수 + 백분위 게이지 바
    const perfTd = el('td', null, 'metric-cell');
    const perf = num(s?.performance_score);
    const pctile = num(s?.performance_percentile);
    const perfTop = el('div', null, 'metric-top');
    if (perf !== null) {
      perfTop.append(
        el('span', `${fmt(perf, 2)}점`, 'metric-val hi'),
        el('span', pctile !== null ? `상위 ${fmt(100 - pctile, 1)}%` : '', 'metric-sub')
      );
      const track = el('div', null, 'gauge-track');
      const fill = el('div', null, 'gauge-fill blue');
      fill.style.width = `${Math.max(5, Math.min(100, pctile ?? 50))}%`;
      track.append(fill);
      perfTd.append(perfTop, track);
    } else {
      perfTop.append(el('span', '기준 미달', 'metric-sub'));
      perfTd.append(perfTop);
    }

    // 6. 포지션 보정 실력
    const adjTd = el('td');
    const vPerf = num(v?.value_performance_score);
    const posAdj = num(v?.position_adjustment);
    if (vPerf !== null) {
      adjTd.append(
        el('div', `${fmt(vPerf, 2)}점`, 'metric-val'),
        el('div', posAdj !== null && posAdj !== 0 ? `보정 ${posAdj > 0 ? '-' : '+'}${fmt(Math.abs(posAdj), 2)}` : '보정 없음', 'metric-sub')
      );
    } else {
      adjTd.append(el('span', '—', 'metric-sub'));
    }

    // 7. 연봉 · 비교군
    const salTd = el('td');
    salTd.append(
      el('div', fmtSalary(p), 'metric-val'),
      el('div', fmtCohort(item.cohort), 'metric-sub')
    );

    // 8. 출전량
    const paTd = el('td');
    const posRankText = v?.position_value_rank && v?.position_value_n
      ? `포지션 가성비 ${v.position_value_rank}/${v.position_value_n}위`
      : '—';
    paTd.append(
      el('div', fmtExposure(item.role, s), 'metric-val'),
      el('div', posRankText, 'metric-sub')
    );

    tr.append(rankTd, playerTd, tierTd, valTd, perfTd, adjTd, salTd, paTd);
    tr.addEventListener('click', () => {
      selectPlayer(item.playerId, item.season, item.role);
    });
    tbody.append(tr);
  });
}

function setStandaloneDetailMode(enabled) {
  state.standaloneDetail = Boolean(enabled);
  const headerEl = document.querySelector('.ps-header');
  const filterEl = document.querySelector('.ps-filter-panel');
  const workspaceEl = document.querySelector('.ps-workspace');
  if (headerEl) headerEl.hidden = state.standaloneDetail;
  if (filterEl) filterEl.hidden = state.standaloneDetail;
  if (workspaceEl) workspaceEl.hidden = state.standaloneDetail;
}

/**
 * 선수 클릭 시 상세 분석 대시보드만 단독 표시 (하단 가성비 순위 숨김)
 */
async function selectPlayer(playerId, season = 2026, preferredRole = null) {
  const targetSeason = 2026;
  const roleToSelect = preferredRole || (state.role === 'all' ? 'batter' : state.role);
  state.selectedKey = `${playerId}:${targetSeason}:${roleToSelect}`;

  setStandaloneDetailMode(true);

  const detailSection = document.querySelector('#detail-section');
  const detailContainer = document.querySelector('#detail');
  detailSection.hidden = false;
  detailAbort?.abort();
  detailAbort = new AbortController();

  detailContainer.replaceChildren(el('p', '선수 상세 분석 데이터를 불러오는 중…'));
  window.scrollTo({ top: 0, behavior: 'smooth' });

  try {
    const item = await apiGet(`/api/v1/dataset/players/${encodeURIComponent(playerId)}/${targetSeason}`, detailAbort.signal);
    renderPlayerDashboard(item, targetSeason, preferredRole);
  } catch (e) {
    if (e.name !== 'AbortError') {
      detailContainer.replaceChildren(el('p', e.message, 'error'));
    }
  }
}

function renderPlayerDashboard(item, season, preferredRole) {
  const detailContainer = document.querySelector('#detail');
  detailContainer.replaceChildren();
  const p = item.player;

  const availableRoles = item.scores.map(s => s.role);
  const activeRole = preferredRole && availableRoles.includes(preferredRole)
    ? preferredRole
    : (availableRoles[0] || 'batter');

  const s = item.scores.find(x => x.role === activeRole) || item.scores[0] || {};
  const v = item.values.find(x => x.role === activeRole) || item.values[0] || {};
  const entryStub = { score: s, value: v };
  const valueTier = computeTier(entryStub, 'value');
  const perfTier = computeTier(entryStub, 'performance');

  const params = new URLSearchParams(window.location.search);
  const fromLineup = params.get('from') === 'lineup' || Boolean(params.get('player'));

  // 상단 바: 역할 전환 (투타 겸업 등 복수 역할 시) + 닫기/돌아가기 버튼
  const topBar = el('div', null, 'detail-top-bar');
  const leftBar = el('div', null, 'detail-season-switch');
  leftBar.append(el('span', '2026 시즌 선수 상세페이지', 'metric-sub'));

  if (availableRoles.length > 1) {
    for (const r of availableRoles) {
      const rBtn = el('button', ROLES[r] || r, `detail-season-btn${r === activeRole ? ' active' : ''}`);
      rBtn.type = 'button';
      rBtn.addEventListener('click', () => renderPlayerDashboard(item, season, r));
      leftBar.append(rBtn);
    }
  }

  const closeBtn = el(
    'button',
    fromLineup ? '← 승부예측 · 라인업으로 돌아가기' : '← 선수 목록으로 돌아가기',
    'detail-close-btn'
  );
  closeBtn.type = 'button';
  closeBtn.addEventListener('click', () => {
    if (fromLineup) {
      window.location.href = '/';
      return;
    }
    setStandaloneDetailMode(false);
    document.querySelector('#detail-section').hidden = true;
    state.selectedKey = null;
    const entries = getFilteredEntries();
    renderPortraitGrid(entries);
    renderTierTable(entries);
  });

  topBar.append(leftBar, closeBtn);
  detailContainer.append(topBar);

  // 히어로 영역: 대형 사진 + 선수명 + 티어 배지 + 핵심 신상/계약 칩
  const hero = el('div', null, 'detail-hero');
  const photoBox = el('div', null, 'detail-photo-box');
  if (item.photoUrl) {
    const img = el('img', null, 'detail-photo');
    img.src = item.photoUrl;
    img.alt = `${p.season_name} 프로필 사진`;
    img.addEventListener('error', () => {
      img.replaceWith(el('div', p.season_name.slice(0, 1), 'detail-photo mini-placeholder'));
    }, { once: true });
    photoBox.append(img);
  } else {
    photoBox.append(el('div', p.season_name.slice(0, 1), 'detail-photo mini-placeholder'));
  }

  const heroInfo = el('div', null, 'detail-hero-info');
  const titleRow = el('div', null, 'detail-title-row');
  titleRow.append(
    el('h2', p.season_name),
    el('span', `${season} · ${(item.teams || []).map(t => TEAMS[t.team] || t.team).join(' · ') || fmtTeamList(p.teams)}`, 'team-pill'),
    el('span', `${p.primary_position || '포지션 미확인'} · ${ROLES[activeRole] || activeRole}`, 'team-pill'),
    createTierBadge({ code: valueTier.code, label: `가성비 ${valueTier.label}` }),
    createTierBadge({ code: perfTier.code, label: `실력 ${perfTier.label}` })
  );

  const metaTags = el('div', null, 'detail-meta-tags');
  const addChip = (label, valText) => {
    const chip = el('span', label, 'meta-chip');
    chip.append(el('strong', valText));
    metaTags.append(chip);
  };
  addChip('연봉', fmtSalary(p));
  addChip('비교군', fmtCohort(v?.value_cohort || p.value_cohort));
  addChip('프로 최초 입단', p.first_pro_join_year ? `${p.first_pro_join_year}년` : '미확인');
  addChip('경과 연차', p.elapsed_years !== '' && p.elapsed_years != null ? `${p.elapsed_years}년차` : '미확인');

  heroInfo.append(titleRow, metaTags);
  hero.append(photoBox, heroInfo);
  detailContainer.append(hero);

  // 4대 KPI 요약 카드
  const kpiGrid = el('div', null, 'detail-kpi-grid');
  const perfScore = num(s?.performance_score);
  const perfPct = num(s?.performance_percentile);
  const gapScore = num(v?.standardized_gap);
  const adjScore = num(v?.value_performance_score);
  const posAdj = num(v?.position_adjustment);

  const makeKpi = (title, mainText, subText, badgeEl = null) => {
    const card = el('div', null, 'kpi-card');
    const head = el('div', null, 'kpi-label');
    head.append(el('span', title));
    if (badgeEl) head.append(badgeEl);
    card.append(head, el('div', mainText, 'kpi-main'), el('div', subText, 'kpi-sub'));
    return card;
  };

  kpiGrid.append(
    makeKpi(
      '⚡ 실력점수',
      perfScore !== null ? `${fmt(perfScore, 2)}점` : '평가 보류',
      perfPct !== null
        ? `역할 내 상위 ${fmt(100 - perfPct, 1)}% (백분위 ${fmt(perfPct, 1)}%)`
        : '타자 250타석 · 투수 30이닝 기준 미달',
      createTierBadge(perfTier)
    ),
    makeKpi(
      '💎 가성비 지수',
      fmtSigned(gapScore, 2, '평가 보류'),
      gapScore !== null
        ? `${fmtCohort(v.value_cohort)} 내 ${v.standardized_gap_rank}/${v.group_n}위 · 포지션 내 ${v.position_value_rank || '-'}/${v.position_value_n || '-'}위`
        : `사유: ${fmtHoldReason(v)}`,
      createTierBadge(valueTier)
    ),
    makeKpi(
      '🎯 포지션 보정 실력',
      adjScore !== null ? `${fmt(adjScore, 2)}점` : '미산출',
      posAdj !== null
        ? `포지션 평균 보정 차감값: ${fmtSigned(posAdj, 2)} (표본 ${v.position_sample || '-'}명)`
        : '투수 또는 포지션 보정 미적용'
    ),
    makeKpi(
      '📊 시즌 출전량',
      fmtExposure(activeRole, s),
      `연봉 ${fmtSalary(p)}`
    )
  );
  detailContainer.append(kpiGrid);

  // 하단 2단 패널: 좌측 [상황별 세부 플레이 기여] + 우측 [공식 성적 & 핵심 지표]
  const panelsGrid = el('div', null, 'detail-panels-grid');

  const featureBox = el('div', null, 'detail-box');
  featureBox.append(el('h3', '상황별 세부 플레이 기여'));
  const featureList = el('div', null, 'feature-list');
  const roleFeatures = (item.features || []).filter(f => f.role === activeRole);

  if (!roleFeatures.length) {
    featureList.append(el('p', '연결된 세부 플레이 지표가 없습니다.', 'metric-sub'));
  } else {
    for (const f of roleFeatures) {
      const fCard = el('div', null, 'feature-item');
      const fHead = el('div', null, 'feature-head');
      const fTitle = el('div', null, 'feature-title');
      const label = f.feature === 'risp'
        ? (activeRole === 'batter' ? '득점권 적시타 성과' : '위기 억제 (득점권 피안타 억제)')
        : (FEATURE_NAMES[f.feature] || f.feature);
      fTitle.append(
        el('span', label),
        el('span', `비중 ${fmtPercent(f.weight, 0)}`, 'feature-weight')
      );

      const contrib = num(f.weighted_contribution);
      const contribText = perfScore === null
        ? '평가 대상 아님'
        : `기여 ${contrib !== null && contrib > 0 ? '+' : ''}${fmt(contrib, 3, '0.000')}`;
      const contribEl = el('span', contribText, `feature-contrib ${contrib > 0 ? 'metric-val pos' : contrib < 0 ? 'metric-val neg' : 'metric-sub'}`);
      fHead.append(fTitle, contribEl);

      const track = el('div', null, 'gauge-track');
      const z = num(f.feature_z) ?? 0;
      const barPct = Math.max(6, Math.min(100, Math.round(((z + 2.5) / 5) * 100)));
      const fill = el('div', null, `gauge-fill ${z >= 0 ? 'emerald' : 'rose'}`);
      fill.style.width = f.status === 'observed' && perfScore !== null ? `${barPct}%` : '50%';
      track.append(fill);

      const stateDesc = f.status === 'observed'
        ? `기회 ${fmt(f.opportunities, 0)}회 · 성공 ${fmt(f.successes, 1)}회 (기대 ${fmt(f.expected_successes, 1)}회)`
        : f.status === 'no_opportunity_neutral'
          ? '기회 0회'
          : '집계 준비 중';

      const fMeta = el('div', null, 'feature-meta');
      fMeta.append(
        el('span', stateDesc),
        el('span', f.feature_z !== '' && f.feature_z != null ? `표준점수 z = ${fmtSigned(f.feature_z, 2)}` : '')
      );

      fCard.append(fHead, track, fMeta);
      featureList.append(fCard);
    }
  }
  featureBox.append(featureList);

  const officialBox = el('div', null, 'detail-box');
  officialBox.append(el('h3', '시즌 공식 성적 & 핵심 지표'));

  const roleMetrics = (item.metrics || []).filter(m => m.role === (activeRole === 'batter' ? 'batter' : 'pitcher'));
  const metricMap = new Map(roleMetrics.map(m => [m.metric, num(m.value)]));

  const statsGrid = el('div', null, 'official-stats-grid');
  const addStatCell = (label, valueStr) => {
    const cell = el('div', null, 'stat-cell');
    cell.append(el('span', label), el('strong', valueStr));
    statsGrid.append(cell);
  };

  if (activeRole === 'batter') {
    const pa = metricMap.get('PA');
    const ab = metricMap.get('AB');
    const h = metricMap.get('H');
    const hr = metricMap.get('HR');
    const bb = metricMap.get('BB');
    const hbp = metricMap.get('HBP') ?? 0;
    const so = metricMap.get('SO');
    const sf = metricMap.get('SF') ?? 0;
    const sh = metricMap.get('SH') ?? 0;

    const avg = ab > 0 && h != null ? (h / ab).toFixed(3) : '—';
    const obpDenom = (ab ?? 0) + (bb ?? 0) + hbp + sf;
    const obp = obpDenom > 0 && h != null && bb != null ? ((h + bb + hbp) / obpDenom).toFixed(3) : '—';

    addStatCell('타율', avg);
    addStatCell('출루율', obp);
    addStatCell('타석 (PA)', fmt(pa, 0, '—'));
    addStatCell('타수 (AB)', fmt(ab, 0, '—'));
    addStatCell('안타 (H)', fmt(h, 0, '—'));
    addStatCell('홈런 (HR)', fmt(hr, 0, '—'));
    addStatCell('볼넷 (BB)', fmt(bb, 0, '—'));
    addStatCell('사구 (HBP)', fmt(hbp, 0, '—'));
    addStatCell('삼진 (SO)', fmt(so, 0, '—'));
    addStatCell('희생플라이 (SF)', fmt(sf, 0, '—'));
    addStatCell('희생번트 (SH)', fmt(sh, 0, '—'));
    addStatCell('기본 성적 z', fmtSigned(s?.base_z, 2, '—'));
  } else {
    const outs = metricMap.get('outs') ?? num(s?.official_outs);
    const er = metricMap.get('ER');
    const r = metricMap.get('R');
    const h = metricMap.get('H');
    const hr = metricMap.get('HR');
    const bb = metricMap.get('BB');
    const hbp = metricMap.get('HBP') ?? 0;
    const so = metricMap.get('SO');
    const pa = metricMap.get('PA');
    const pitches = metricMap.get('pitches');

    const era = outs > 0 && er != null ? ((er * 27) / outs).toFixed(2) : '—';
    const whip = outs > 0 && h != null && bb != null ? (((h + bb) * 3) / outs).toFixed(2) : '—';

    addStatCell('평균자책점 (ERA)', era);
    addStatCell('WHIP (이닝당 출루)', whip);
    addStatCell('투구 이닝', fmtExposure(activeRole, s));
    addStatCell('자책점 / 실점', `${fmt(er, 0, '—')} / ${fmt(r, 0, '—')}`);
    addStatCell('탈삼진 (SO)', fmt(so, 0, '—'));
    addStatCell('피안타 (H)', fmt(h, 0, '—'));
    addStatCell('피홈런 (HR)', fmt(hr, 0, '—'));
    addStatCell('볼넷 / 사구', `${fmt(bb, 0, '—')} / ${fmt(hbp, 0, '—')}`);
    addStatCell('상대한 타자 (TBF)', fmt(pa, 0, '—'));
    addStatCell('투구 수', fmt(pitches, 0, '—'));
    addStatCell('기본 성적 z', fmtSigned(s?.base_z, 2, '—'));
  }

  officialBox.append(statsGrid);
  panelsGrid.append(featureBox, officialBox);
  detailContainer.append(panelsGrid);
}

/**
 * 상단 글로벌 실시간 검색 자동완성 드롭다운
 */
function updateGlobalSearchDropdown() {
  const input = document.querySelector('#global-search-input');
  const dropdown = document.querySelector('#search-dropdown');
  const q = input.value.trim();

  if (!q) {
    dropdown.hidden = true;
    state.dropdownMatches = [];
    state.dropdownIndex = -1;
    return;
  }

  const all = state.seasonCache.get(state.season) || [];
  const matches = all
    .filter(e => matchesSearchQuery(e, q))
    .sort((a, b) => {
      const sa = num(a.score?.performance_score) ?? -999;
      const sb = num(b.score?.performance_score) ?? -999;
      return sb - sa;
    })
    .slice(0, 10);

  state.dropdownMatches = matches;
  state.dropdownIndex = matches.length ? 0 : -1;
  dropdown.replaceChildren();

  const header = el('div', null, 'ps-dropdown-header');
  header.append(
    el('span', `'${q}' 검색 결과`),
    el('span', '↑↓ 이동 · Enter 선택')
  );
  dropdown.append(header);

  if (!matches.length) {
    dropdown.append(el('div', '일치하는 선수가 없습니다.', 'empty'));
    dropdown.hidden = false;
    return;
  }

  matches.forEach((item, idx) => {
    const btn = el('button', null, `ps-dropdown-item${idx === state.dropdownIndex ? ' active' : ''}`);
    btn.type = 'button';
    btn.setAttribute('role', 'option');

    if (item.photoUrl) {
      const img = el('img');
      img.src = item.photoUrl;
      img.alt = '';
      img.addEventListener('error', () => {
        img.replaceWith(el('div', item.name.slice(0, 1), 'mini-placeholder'));
      }, { once: true });
      btn.append(img);
    } else {
      btn.append(el('div', item.name.slice(0, 1), 'mini-placeholder'));
    }

    const main = el('div', null, 'ps-dropdown-main');
    const nameRow = el('div', null, 'ps-dropdown-name');
    nameRow.append(
      el('span', item.name),
      el('span', fmtTeamList(item.player.teams), 'team-pill'),
      createTierBadge(computeTier(item, state.sort))
    );
    const metaRow = el('div', `${item.primaryPosition} · ${ROLES[item.role]} · ${fmtSalary(item.player)}`, 'ps-dropdown-meta');
    main.append(nameRow, metaRow);

    const scores = el('div', null, 'ps-dropdown-scores');
    scores.append(
      el('span', `가성비 ${fmtSigned(item.value?.standardized_gap, 2, '보류')}`, 'metric-val pos'),
      el('span', `실력 ${fmt(item.score?.performance_score, 1, '미산출')}점`, 'metric-sub')
    );

    btn.append(main, scores);
    btn.addEventListener('click', () => {
      dropdown.hidden = true;
      selectPlayer(item.playerId, item.season, item.role);
    });
    dropdown.append(btn);
  });

  dropdown.hidden = false;
}

function renderAll() {
  const entries = getFilteredEntries();
  renderPortraitGrid(entries);
  renderTierTable(entries);
}

function bindEvents() {
  // 역할 탭
  document.querySelectorAll('#role-tabs .ps-role-btn').forEach(btn => {
    btn.addEventListener('click', () => {
      state.role = btn.dataset.role;
      state.tierFilter = '';
      document.querySelectorAll('#role-tabs .ps-role-btn').forEach(b => b.classList.toggle('active', b === btn));
      if ((state.role === 'starter' || state.role === 'reliever') && state.position && state.position !== '투수') {
        state.position = '';
        document.querySelectorAll('#position-tabs .ps-pos-pill').forEach(p => p.classList.toggle('active', p.dataset.pos === ''));
      }
      renderAll();
    });
  });

  // 티어 정렬 기준 스위치
  document.querySelectorAll('#sort-tabs .ps-sort-btn').forEach(btn => {
    btn.addEventListener('click', () => {
      state.sort = btn.dataset.sort;
      state.sortDir = 'desc';
      state.tierFilter = '';
      document.querySelectorAll('#sort-tabs .ps-sort-btn').forEach(b => b.classList.toggle('active', b === btn));
      renderAll();
    });
  });

  // 포지션 칩
  document.querySelectorAll('#position-tabs .ps-pos-pill').forEach(btn => {
    btn.addEventListener('click', () => {
      state.position = btn.dataset.pos;
      document.querySelectorAll('#position-tabs .ps-pos-pill').forEach(b => b.classList.toggle('active', b === btn));
      if (state.position && state.position !== '투수' && (state.role === 'starter' || state.role === 'reliever')) {
        state.role = 'batter';
        document.querySelectorAll('#role-tabs .ps-role-btn').forEach(b => b.classList.toggle('active', b.dataset.role === 'batter'));
      }
      renderAll();
    });
  });

  // 구단 칩
  document.querySelectorAll('#team-tabs .ps-team-pill').forEach(btn => {
    btn.addEventListener('click', () => {
      state.team = btn.dataset.team;
      document.querySelectorAll('#team-tabs .ps-team-pill').forEach(b => b.classList.toggle('active', b === btn));
      renderAll();
    });
  });

  // 비교군 & 체크박스
  document.querySelector('#cohort-filter').addEventListener('change', e => {
    state.cohort = e.target.value;
    renderAll();
  });

  document.querySelector('#scored-only-toggle').addEventListener('change', e => {
    state.scoredOnly = e.target.checked;
    renderAll();
  });

  document.querySelector('#value-only-toggle').addEventListener('change', e => {
    state.valueOnly = e.target.checked;
    renderAll();
  });

  // 좌측 초성 버튼
  document.querySelectorAll('#chosung-bar .ps-chosung-btn').forEach(btn => {
    btn.addEventListener('click', () => {
      state.chosung = btn.dataset.chosung;
      document.querySelectorAll('#chosung-bar .ps-chosung-btn').forEach(b => b.classList.toggle('active', b === btn));
      renderAll();
    });
  });

  // 좌측 로컬 검색
  const gridSearch = document.querySelector('#grid-search-input');
  gridSearch.addEventListener('input', () => {
    state.localQuery = gridSearch.value;
    renderAll();
  });

  document.querySelector('#grid-reset-btn').addEventListener('click', () => {
    state.position = '';
    state.team = '';
    state.cohort = '';
    state.chosung = '';
    state.localQuery = '';
    state.tierFilter = '';
    gridSearch.value = '';
    document.querySelector('#cohort-filter').value = '';
    document.querySelectorAll('#position-tabs .ps-pos-pill').forEach(b => b.classList.toggle('active', b.dataset.pos === ''));
    document.querySelectorAll('#team-tabs .ps-team-pill').forEach(b => b.classList.toggle('active', b.dataset.team === ''));
    document.querySelectorAll('#chosung-bar .ps-chosung-btn').forEach(b => b.classList.toggle('active', b.dataset.chosung === ''));
    renderAll();
  });

  // 테이블 컬럼 정렬 클릭
  document.querySelectorAll('.ps-tier-table th.sortable').forEach(th => {
    th.addEventListener('click', () => {
      const col = th.dataset.col;
      if (state.sort === col) {
        state.sortDir = state.sortDir === 'desc' ? 'asc' : 'desc';
      } else {
        state.sort = col;
        state.sortDir = 'desc';
      }
      document.querySelectorAll('#sort-tabs .ps-sort-btn').forEach(b => {
        b.classList.toggle('active', b.dataset.sort === state.sort);
      });
      renderAll();
    });
  });

  // 상단 글로벌 실시간 자동완성 검색
  const globalInput = document.querySelector('#global-search-input');
  const dropdown = document.querySelector('#search-dropdown');

  globalInput.addEventListener('input', () => {
    updateGlobalSearchDropdown();
  });

  globalInput.addEventListener('focus', () => {
    if (globalInput.value.trim()) updateGlobalSearchDropdown();
  });

  globalInput.addEventListener('keydown', e => {
    if (dropdown.hidden || !state.dropdownMatches.length) return;
    if (e.key === 'ArrowDown') {
      e.preventDefault();
      state.dropdownIndex = (state.dropdownIndex + 1) % state.dropdownMatches.length;
      highlightDropdownItem();
    } else if (e.key === 'ArrowUp') {
      e.preventDefault();
      state.dropdownIndex = (state.dropdownIndex - 1 + state.dropdownMatches.length) % state.dropdownMatches.length;
      highlightDropdownItem();
    } else if (e.key === 'Enter') {
      e.preventDefault();
      const chosen = state.dropdownMatches[state.dropdownIndex] || state.dropdownMatches[0];
      if (chosen) {
        dropdown.hidden = true;
        selectPlayer(chosen.playerId, chosen.season, chosen.role);
      }
    } else if (e.key === 'Escape') {
      dropdown.hidden = true;
    }
  });

  document.addEventListener('click', e => {
    if (!document.querySelector('#global-search-box').contains(e.target)) {
      dropdown.hidden = true;
    }
  });

  document.addEventListener('keydown', e => {
    if (e.key === '/' && document.activeElement !== globalInput && document.activeElement.tagName !== 'INPUT') {
      e.preventDefault();
      globalInput.focus();
    }
  });
}

function highlightDropdownItem() {
  const items = document.querySelectorAll('#search-dropdown .ps-dropdown-item');
  items.forEach((elItem, i) => elItem.classList.toggle('active', i === state.dropdownIndex));
}

async function init() {
  bindEvents();
  const params = new URLSearchParams(window.location.search);
  const urlRole = params.get('role');
  if (['batter', 'starter', 'reliever', 'all'].includes(urlRole)) {
    state.role = urlRole;
    document.querySelectorAll('#role-tabs .ps-role-btn').forEach(b => b.classList.toggle('active', b.dataset.role === state.role));
  }
  const urlQ = params.get('q');
  if (urlQ) {
    state.localQuery = urlQ;
    document.querySelector('#grid-search-input').value = urlQ;
    document.querySelector('#global-search-input').value = urlQ;
  }

  const urlPlayer = params.get('player');
  if (urlPlayer) {
    setStandaloneDetailMode(true);
    selectPlayer(urlPlayer, 2026, urlRole || null);
  }

  try {
    await loadSeasonEntries(2026);
    if (!state.standaloneDetail) {
      renderAll();
    }
    if (!urlPlayer && urlQ) {
      updateGlobalSearchDropdown();
    }
  } catch (e) {
    document.querySelector('#results-status').textContent = e.message;
  }
}

init();

'use strict';

const $ = selector => document.querySelector(selector);

const num = v => (v === null || v === undefined || v === '' || Number.isNaN(Number(v))) ? null : Number(v);

const number = (value, digits = 2, fallback = '—') => {
  const n = num(value);
  return n === null ? fallback : n.toLocaleString('ko-KR', {
    minimumFractionDigits: digits === 0 ? 0 : Math.min(digits, 2),
    maximumFractionDigits: digits
  });
};

function fmtExposure(roleKey, s) {
  if (!s) return '1군 엔트리';
  if (roleKey === 'batter') {
    const pa = num(s.official_PA);
    return pa !== null ? `${Math.round(pa)}타석` : '1군 엔트리';
  }
  const outs = num(s.official_outs);
  if (outs === null) return '1군 엔트리';
  const ip = Math.floor(outs / 3);
  const rem = outs % 3;
  return rem ? `${ip} ${rem}/3이닝` : `${ip}이닝`;
}

function node(tag, text, className) {
  const el = document.createElement(tag);
  if (text != null) el.textContent = text;
  if (className) el.className = className;
  return el;
}

async function api(path) {
  const response = await fetch(`/api/v1${path}`, { headers: { Accept: 'application/json' } });
  let body;
  try { body = await response.json(); } catch { throw new Error('응답을 읽을 수 없습니다.'); }
  if (!response.ok) throw new Error(body.message || `요청 실패 (${response.status})`);
  return body;
}

function openPlayerDetailPage(playerId, roleKey) {
  window.location.href = `/data-players.html?player=${encodeURIComponent(playerId)}&role=${encodeURIComponent(roleKey)}&from=lineup`;
}

const TEAM_META = {
  OB: { code: 'OB', name: '두산', full: '두산 베어스', stadium: '잠실 야구장', color: '#1e3a8a' },
  SS: { code: 'SS', name: '삼성', full: '삼성 라이온즈', stadium: '대구 라이온즈파크', color: '#2563eb' },
  HT: { code: 'HT', name: 'KIA', full: 'KIA 타이거즈', stadium: '광주 챔피언스필드', color: '#dc2626' },
  KT: { code: 'KT', name: 'KT', full: 'KT 위즈', stadium: '수원 위즈파크', color: '#334155' },
  HH: { code: 'HH', name: '한화', full: '한화 이글스', stadium: '대전 볼파크', color: '#ea580c' },
  LG: { code: 'LG', name: 'LG', full: 'LG 트윈스', stadium: '잠실 야구장', color: '#be123c' },
  SK: { code: 'SK', name: 'SSG', full: 'SSG 랜더스', stadium: '인천 랜더스필드', color: '#b91c1c' },
  WO: { code: 'WO', name: '키움', full: '키움 히어로즈', stadium: '고척 스카이돔', color: '#881337' },
  LT: { code: 'LT', name: '롯데', full: '롯데 자이언츠', stadium: '사직 야구장', color: '#0284c7' },
  NC: { code: 'NC', name: 'NC', full: 'NC 다이노스', stadium: '창원 NC파크', color: '#0369a1' }
};

const TEAM_ORDER = ['OB', 'SS', 'HT', 'KT', 'HH', 'LG', 'SK', 'WO', 'LT', 'NC'];

// 10개 구단 라운드로빈 9개 대진 라운드 (각 라운드마다 5경기 = 10개 구단 전원 출전)
const MATCHUP_ROUNDS = [
  [['HT', 'LG'], ['SS', 'OB'], ['KT', 'SK'], ['LT', 'HH'], ['NC', 'WO']],
  [['LG', 'SS'], ['OB', 'KT'], ['SK', 'LT'], ['HH', 'NC'], ['WO', 'HT']],
  [['HT', 'OB'], ['SS', 'KT'], ['LG', 'HH'], ['SK', 'NC'], ['LT', 'WO']],
  [['KT', 'HT'], ['OB', 'SK'], ['HH', 'SS'], ['NC', 'LT'], ['WO', 'LG']],
  [['HT', 'SK'], ['SS', 'LT'], ['LG', 'KT'], ['OB', 'NC'], ['HH', 'WO']],
  [['SK', 'SS'], ['LT', 'LG'], ['KT', 'HH'], ['NC', 'HT'], ['WO', 'OB']],
  [['HT', 'HH'], ['SS', 'NC'], ['LG', 'SK'], ['OB', 'LT'], ['KT', 'WO']],
  [['HH', 'OB'], ['NC', 'KT'], ['SK', 'WO'], ['LT', 'HT'], ['LG', 'SS']],
  [['HT', 'KT'], ['SS', 'WO'], ['LG', 'NC'], ['OB', 'HH'], ['SK', 'LT']]
];

// 월요일은 KBO 경기가 없으므로 화~일(dayIndex 1~6)만 운영
const GAME_DAYS = [
  { dayIndex: 1, name: '화' },
  { dayIndex: 2, name: '수' },
  { dayIndex: 3, name: '목' },
  { dayIndex: 4, name: '금' },
  { dayIndex: 5, name: '토' },
  { dayIndex: 6, name: '일' }
];

const LINEUP_POSITIONS = ['중견수', '2루수', '3루수', '1루수', '좌익수', '지명타자', '우익수', '포수', '유격수'];
const SEASON_UPDATES_STORAGE_KEY = 'kbo_season_updates_2026_v1';

const predictionState = {
  weekOffset: 0,
  dayIndex: 1,         // 1(화) ~ 6(일), 월요일 제외
  selectedGameIdx: 0,  // 0 ~ 4 (하루 5경기 중 선택된 경기)
  autoCycleTimer: null,
  rostersByTeam: new Map(),
  rawByTeam: new Map(), // teamCode -> { batters: [], starters: [], relievers: [] }
  loaded: false,
  editorOpen: false,
  lastSyncedAt: null
};

function createTeamDot(teamCode) {
  const dot = node('span', null, 'team-color-dot');
  dot.style.background = TEAM_META[teamCode]?.color || '#38bdf8';
  return dot;
}

function loadSeasonOverrides() {
  try {
    const raw = localStorage.getItem(SEASON_UPDATES_STORAGE_KEY);
    return raw ? JSON.parse(raw) : { days: {}, lineups: {}, updatedAt: null };
  } catch {
    return { days: {}, lineups: {}, updatedAt: null };
  }
}

function saveSeasonOverrides(data) {
  data.updatedAt = new Date().toISOString();
  localStorage.setItem(SEASON_UPDATES_STORAGE_KEY, JSON.stringify(data));
  updateStatusBanner();
}

function formatDateTime(isoOrDate) {
  const d = isoOrDate ? new Date(isoOrDate) : new Date();
  const y = d.getFullYear();
  const m = String(d.getMonth() + 1).padStart(2, '0');
  const day = String(d.getDate()).padStart(2, '0');
  const hh = String(d.getHours()).padStart(2, '0');
  const mm = String(d.getMinutes()).padStart(2, '0');
  return `${y}-${m}-${day} ${hh}:${mm}`;
}

function updateStatusBanner() {
  const el = $('#update-status-text');
  if (!el) return;
  const overrides = loadSeasonOverrides();
  const customDayCount = Object.keys(overrides.days || {}).length;
  const customLineupCount = Object.keys(overrides.lineups || {}).length;
  if (overrides.updatedAt && (customDayCount > 0 || customLineupCount > 0)) {
    el.textContent = `시즌중 업데이트 반영됨 (대진 ${customDayCount}일 · 라인업 ${customLineupCount}경기) · 최근 수정: ${formatDateTime(overrides.updatedAt)}`;
  } else {
    el.textContent = `2026 정규시즌 실시간 연동 가능 · 최근 동기화: ${formatDateTime(predictionState.lastSyncedAt)}`;
  }
}

function getMondayOfCurrentWeek(weekOffset = 0) {
  const now = new Date();
  const day = now.getDay(); // 0(일) ~ 6(토)
  const diffToMon = day === 0 ? -6 : 1 - day;
  return new Date(now.getFullYear(), now.getMonth(), now.getDate() + diffToMon + weekOffset * 7);
}

function getTodayDayIndex() {
  const day = new Date().getDay(); // 0(일), 1(월), 2(화) ~ 6(토)
  if (day === 1) return 1; // 월요일은 경기가 없으므로 화요일(1) 기본 선택
  return day === 0 ? 6 : day - 1; // 화=1, 수=2, 목=3, 금=4, 토=5, 일=6
}

async function loadAll2026RostersForPrediction() {
  const roles = ['batter', 'starter', 'reliever'];
  const byTeam = new Map();
  Object.keys(TEAM_META).forEach(code => {
    byTeam.set(code, { batters: [], starters: [], relievers: [] });
  });

  await Promise.all(roles.map(async role => {
    const first = await api(`/dataset/players?season=2026&role=${role}&scoredOnly=false&size=100&page=0`);
    const pages = [first.content || []];
    const total = first.totalPages || 1;
    if (total > 1) {
      const rest = await Promise.all(
        Array.from({ length: total - 1 }, (_, i) =>
          api(`/dataset/players?season=2026&role=${role}&scoredOnly=false&size=100&page=${i + 1}`)
        )
      );
      rest.forEach(r => pages.push(r.content || []));
    }

    for (const item of pages.flat()) {
      const p = item.player;
      const s = (item.scores && item.scores[0]) || {};
      const perf = num(s.performance_score) ?? 42;
      const paOrOuts = role === 'batter' ? (num(s.official_PA) ?? 0) : (num(s.official_outs) ?? 0);
      const entry = {
        playerId: p.player_id,
        name: p.season_name || p.current_name,
        position: p.primary_position || (role === 'batter' ? '지명타자' : '투수'),
        role,
        photoUrl: item.photoUrl,
        perf,
        paOrOuts,
        scoreObj: s,
        playerObj: p
      };

      const teams = (p.teams || '').split('|').filter(Boolean);
      const primaryTeam = teams[teams.length - 1];
      if (byTeam.has(primaryTeam)) {
        const bucket = byTeam.get(primaryTeam);
        if (role === 'batter') bucket.batters.push(entry);
        else if (role === 'starter') bucket.starters.push(entry);
        else bucket.relievers.push(entry);
      }
    }
  }));

  // 각 구단별 5선발 로테이션 + 1~9번 선발 타선 라인업 + 대기 불펜 3인 구성
  for (const [code, raw] of byTeam.entries()) {
    const sortByPerfAndPA = (a, b) => {
      const aScored = num(a.scoreObj?.performance_score) !== null ? 1 : 0;
      const bScored = num(b.scoreObj?.performance_score) !== null ? 1 : 0;
      if (aScored !== bScored) return bScored - aScored;
      if (b.perf !== a.perf) return b.perf - a.perf;
      return b.paOrOuts - a.paOrOuts;
    };

    const sortedStarters = [...raw.starters].sort(sortByPerfAndPA);
    const sortedRelievers = [...raw.relievers].sort(sortByPerfAndPA);
    const allBatters = [...raw.batters].sort(sortByPerfAndPA);

    predictionState.rawByTeam.set(code, {
      batters: allBatters,
      starters: sortedStarters,
      relievers: sortedRelievers
    });

    const starters = sortedStarters.slice(0, 5);
    const bullpen = sortedRelievers.slice(0, 3);

    const usedIds = new Set();
    const chosenByPos = [];

    for (const pos of LINEUP_POSITIONS) {
      let pick = allBatters.find(b => !usedIds.has(b.playerId) && b.position === pos);
      if (!pick) {
        pick = allBatters.find(b => !usedIds.has(b.playerId));
      }
      if (pick) {
        usedIds.add(pick.playerId);
        chosenByPos.push({ ...pick, lineupPos: pos === '지명타자' ? '지명타자' : (pick.position || pos) });
      }
    }

    const sortedNine = [...chosenByPos].sort((a, b) => b.perf - a.perf);
    const battingOrder = new Array(9);
    const slotPriority = [2, 3, 0, 4, 1, 5, 6, 7, 8]; // 3번, 4번, 1번, 5번, 2번, 6번, 7번, 8번, 9번 순 배정
    sortedNine.forEach((player, idx) => {
      const targetSlot = slotPriority[idx] ?? idx;
      battingOrder[targetSlot] = { ...player, order: targetSlot + 1 };
    });

    const validLineup = battingOrder.filter(Boolean);
    const avgBatterPerf = validLineup.reduce((acc, cur) => acc + cur.perf, 0) / (validLineup.length || 1);
    const avgStarterPerf = starters.reduce((acc, cur) => acc + cur.perf, 0) / (starters.length || 1);

    predictionState.rostersByTeam.set(code, {
      starters,
      lineup: validLineup,
      bullpen,
      teamPower: avgBatterPerf * 0.68 + avgStarterPerf * 0.32
    });
  }

  predictionState.loaded = true;
  predictionState.lastSyncedAt = new Date().toISOString();
  updateStatusBanner();
}

function resolveTeamLineupAndStarter(teamCode, defaultStarter, defaultLineup, customConfig) {
  const raw = predictionState.rawByTeam.get(teamCode) || { batters: [], starters: [], relievers: [] };
  const allPitchers = [...raw.starters, ...raw.relievers];
  let starter = defaultStarter;
  if (customConfig?.starterId) {
    starter = allPitchers.find(p => p.playerId === customConfig.starterId) || defaultStarter;
  }

  let lineup = defaultLineup || [];
  if (Array.isArray(customConfig?.slots) && customConfig.slots.length === 9) {
    lineup = customConfig.slots.map((slot, idx) => {
      const found = raw.batters.find(b => b.playerId === slot.playerId) || defaultLineup[idx] || raw.batters[idx];
      if (!found) return null;
      return {
        ...found,
        order: idx + 1,
        lineupPos: slot.pos || found.lineupPos || found.position || '타자'
      };
    }).filter(Boolean);
  }
  return { starter, lineup };
}

/**
 * 선택한 주(weekOffset)와 요일(dayIndex: 1=화 ~ 6=일)의 5경기를 생성합니다.
 * 시즌중 커스텀 업데이트(대진표, 경기상태, 선발투수, 1~9번 라인업)가 있으면 우선 반영합니다.
 */
function getDailyFiveGames(weekOffset, dayIndex) {
  const monday = getMondayOfCurrentWeek(weekOffset);
  const targetDate = new Date(monday.getFullYear(), monday.getMonth(), monday.getDate() + dayIndex);
  const weekSeed = Math.floor(targetDate.getTime() / (7 * 24 * 3600 * 1000));

  const roundIdx = Math.abs(weekSeed * 6 + dayIndex) % MATCHUP_ROUNDS.length;
  const defaultPairs = MATCHUP_ROUNDS[roundIdx];

  const dayMeta = GAME_DAYS.find(d => d.dayIndex === dayIndex) || GAME_DAYS[0];
  const dateKey = `${targetDate.getFullYear()}-${String(targetDate.getMonth() + 1).padStart(2, '0')}-${String(targetDate.getDate()).padStart(2, '0')}`;
  const defaultTime = dayIndex === 5 ? '17:00' : dayIndex === 6 ? '14:00' : '18:30';

  const overrides = loadSeasonOverrides();
  const dayOverride = overrides.days?.[dateKey];

  return defaultPairs.map(([t1, t2], idx) => {
    const swapHomeAway = (weekSeed + dayIndex + idx) % 2 === 1;
    const defAway = swapHomeAway ? t2 : t1;
    const defHome = swapHomeAway ? t1 : t2;

    const customMatch = dayOverride?.[idx];
    const awayCode = customMatch?.awayCode && TEAM_META[customMatch.awayCode] ? customMatch.awayCode : defAway;
    const homeCode = customMatch?.homeCode && TEAM_META[customMatch.homeCode] ? customMatch.homeCode : defHome;
    const gameTime = customMatch?.time || defaultTime;
    const gameStatus = customMatch?.status || '경기예정';

    const awayRoster = predictionState.rostersByTeam.get(awayCode);
    const homeRoster = predictionState.rostersByTeam.get(homeCode);

    const rotIdx = Math.max(0, dayIndex - 1);
    const defAwayStarter = awayRoster?.starters[rotIdx % (awayRoster.starters.length || 1)] || null;
    const defHomeStarter = homeRoster?.starters[rotIdx % (homeRoster.starters.length || 1)] || null;

    const gameId = `${dateKey}_${awayCode}_${homeCode}`;
    const lineupOverride = overrides.lineups?.[gameId];

    const resolvedAway = resolveTeamLineupAndStarter(awayCode, defAwayStarter, awayRoster?.lineup, lineupOverride?.away);
    const resolvedHome = resolveTeamLineupAndStarter(homeCode, defHomeStarter, homeRoster?.lineup, lineupOverride?.home);

    const awayStarter = resolvedAway.starter;
    const homeStarter = resolvedHome.starter;

    const awayLineupPerf = resolvedAway.lineup.reduce((a, c) => a + c.perf, 0) / (resolvedAway.lineup.length || 1);
    const homeLineupPerf = resolvedHome.lineup.reduce((a, c) => a + c.perf, 0) / (resolvedHome.lineup.length || 1);

    const awayStrength = (awayLineupPerf * 0.68 + (awayStarter?.perf ?? 50) * 0.32);
    const homeStrength = (homeLineupPerf * 0.68 + (homeStarter?.perf ?? 50) * 0.32) + 1.2;
    const diff = awayStrength - homeStrength;
    const awayWinProb = Math.min(78, Math.max(22, Math.round(50 + diff * 1.6)));
    const homeWinProb = 100 - awayWinProb;

    const baseAwayVotes = 140 + ((weekSeed * 17 + idx * 31 + dayIndex * 13) % 180) + awayWinProb * 2;
    const baseHomeVotes = 140 + ((weekSeed * 23 + idx * 29 + dayIndex * 19) % 180) + homeWinProb * 2;
    const userVote = localStorage.getItem(`kbo_vote_${gameId}`);

    return {
      idx,
      gameId,
      dateKey,
      targetDate,
      dayName: dayMeta.name,
      time: gameTime,
      status: gameStatus,
      isCustomUpdated: Boolean(customMatch || lineupOverride),
      stadium: TEAM_META[homeCode].stadium,
      awayCode,
      homeCode,
      awayMeta: TEAM_META[awayCode],
      homeMeta: TEAM_META[homeCode],
      awayRoster: { ...awayRoster, lineup: resolvedAway.lineup },
      homeRoster: { ...homeRoster, lineup: resolvedHome.lineup },
      awayStarter,
      homeStarter,
      awayWinProb,
      homeWinProb,
      awayVotes: baseAwayVotes + (userVote === 'away' ? 1 : 0),
      homeVotes: baseHomeVotes + (userVote === 'home' ? 1 : 0),
      userVote
    };
  });
}

function renderTeamQuickRibbon(games, selectedGame) {
  const ribbon = $('#team-quick-ribbon');
  if (!ribbon) return;
  ribbon.replaceChildren();

  TEAM_ORDER.forEach(code => {
    const meta = TEAM_META[code];
    const isPlayingInSelected = selectedGame && (selectedGame.awayCode === code || selectedGame.homeCode === code);
    const btn = node('button', null, `team-quick-chip${isPlayingInSelected ? ' active' : ''}`);
    btn.type = 'button';
    btn.title = `${meta.full} 오늘 경기 바로가기`;

    btn.append(
      createTeamDot(code),
      node('span', meta.name)
    );

    btn.addEventListener('click', () => {
      const matchIdx = games.findIndex(g => g.awayCode === code || g.homeCode === code);
      if (matchIdx >= 0) {
        predictionState.selectedGameIdx = matchIdx;
        renderPredictionCenter();
      }
    });

    ribbon.append(btn);
  });
}

function renderDayTabs() {
  const bar = $('#day-tabs-bar');
  if (!bar) return;
  bar.replaceChildren();

  const monday = getMondayOfCurrentWeek(predictionState.weekOffset);
  const tuesday = new Date(monday.getFullYear(), monday.getMonth(), monday.getDate() + 1);
  const sunday = new Date(monday.getFullYear(), monday.getMonth(), monday.getDate() + 6);
  $('#current-week-label').textContent =
    `${tuesday.getMonth() + 1}월 ${tuesday.getDate()}일(화) ~ ${sunday.getMonth() + 1}월 ${sunday.getDate()}일(일)`;

  const actualDay = new Date().getDay();
  const todayIdx = actualDay === 1 ? -1 : (actualDay === 0 ? 6 : actualDay - 1);

  GAME_DAYS.forEach(({ dayIndex, name }) => {
    const d = new Date(monday.getFullYear(), monday.getMonth(), monday.getDate() + dayIndex);
    const isToday = predictionState.weekOffset === 0 && dayIndex === todayIdx;
    const isActive = dayIndex === predictionState.dayIndex;

    const btn = node('button', null, `day-tab-btn${isActive ? ' active' : ''}`);
    btn.type = 'button';
    btn.setAttribute('role', 'tab');
    btn.setAttribute('aria-selected', String(isActive));

    const topRow = node('div', `${name}요일`, 'day-tab-name');
    const dateRow = node('div', `${d.getMonth() + 1}/${d.getDate()} · 5경기`, 'day-tab-date');
    btn.append(topRow, dateRow);
    if (isToday) {
      btn.append(node('span', '오늘', 'day-today-badge'));
    }

    btn.addEventListener('click', () => {
      predictionState.dayIndex = dayIndex;
      predictionState.selectedGameIdx = 0;
      renderPredictionCenter();
    });
    bar.append(btn);
  });
}

function renderDailyGamesStrip(games) {
  const strip = $('#daily-games-strip');
  if (!strip) return;
  strip.replaceChildren();

  games.forEach((g, idx) => {
    const card = node('button', null, `game-strip-card${idx === predictionState.selectedGameIdx ? ' selected' : ''}`);
    card.type = 'button';

    const head = node('div', null, 'strip-head');
    const badgeText = g.userVote
      ? `내 예측: ${g.userVote === 'away' ? g.awayMeta.name : g.homeMeta.name}`
      : `${g.status} · ${g.stadium.split(' ')[0]}`;
    head.append(
      node('span', `GAME ${idx + 1} · ${g.time}`),
      node('span', badgeText, 'strip-live-pill')
    );

    const teams = node('div', null, 'strip-teams');
    const awaySide = node('div', null, 'strip-team-side away');
    const awayRow = node('div', null, 'strip-team-row');
    awayRow.append(
      createTeamDot(g.awayCode),
      node('span', g.awayMeta.name, 'strip-team-name')
    );
    awaySide.append(
      awayRow,
      node('span', `선발 ${g.awayStarter?.name || '미정'}`, 'strip-pitcher')
    );

    const vs = node('span', 'VS', 'strip-vs');

    const homeSide = node('div', null, 'strip-team-side home');
    const homeRow = node('div', null, 'strip-team-row');
    homeRow.append(
      createTeamDot(g.homeCode),
      node('span', g.homeMeta.name, 'strip-team-name')
    );
    homeSide.append(
      homeRow,
      node('span', `선발 ${g.homeStarter?.name || '미정'}`, 'strip-pitcher')
    );
    teams.append(awaySide, vs, homeSide);

    const winbar = node('div', null, 'strip-winbar');
    const awayBar = node('div', null, 'strip-winbar-away');
    awayBar.style.width = `${g.awayWinProb}%`;
    const homeBar = node('div', null, 'strip-winbar-home');
    homeBar.style.width = `${g.homeWinProb}%`;
    winbar.append(awayBar, homeBar);

    const foot = node('div', null, 'strip-foot');
    foot.append(
      node('span', `${g.awayWinProb}%`),
      node('span', idx === predictionState.selectedGameIdx ? '현재 선택됨' : '승부예측 · 라인업 보기'),
      node('span', `${g.homeWinProb}%`)
    );

    card.append(head, teams, winbar, foot);
    card.addEventListener('click', () => {
      predictionState.selectedGameIdx = idx;
      renderPredictionCenter();
    });
    strip.append(card);
  });
}

function createAvatarImg(photoUrl, name, cls) {
  if (photoUrl) {
    const img = node('img', null, cls);
    img.src = photoUrl;
    img.alt = `${name} 사진`;
    img.loading = 'lazy';
    img.addEventListener('error', () => {
      img.replaceWith(node('div', name.slice(0, 1), cls));
    }, { once: true });
    return img;
  }
  return node('div', name.slice(0, 1), cls);
}

function renderMainMatchupStage(game) {
  const stage = $('#main-matchup-stage');
  if (!stage || !game) return;
  stage.replaceChildren();

  const totalVotes = game.awayVotes + game.homeVotes;
  const awayVotePct = Math.round((game.awayVotes / totalVotes) * 100);
  const homeVotePct = 100 - awayVotePct;

  // 1. 상단 매치업 배너 & 승부예측 투표
  const banner = node('div', null, 'stage-header-banner');

  const awayBox = node('div', null, 'stage-team-box away');
  const awayTitle = node('div', null, 'stage-team-title');
  const awayEmblem = node('div', game.awayMeta.name, 'stage-team-emblem');
  awayEmblem.style.background = game.awayMeta.color;
  const awayText = node('div');
  awayText.append(
    node('h3', `${game.awayMeta.full} (원정)`, 'stage-team-name'),
    node('div', `예상 선발: ${game.awayStarter?.name || '미정'}`, 'stage-team-sub')
  );
  awayTitle.append(awayEmblem, awayText);

  const awayVoteBtn = node(
    'button',
    `${game.userVote === 'away' ? '✓ ' : ''}원정 ${game.awayMeta.name} 승리 예측 (${awayVotePct}% · ${game.awayVotes.toLocaleString('ko-KR')}표)`,
    `vote-btn${game.userVote === 'away' ? ' voted-away' : ''}`
  );
  awayVoteBtn.type = 'button';
  awayVoteBtn.addEventListener('click', () => {
    localStorage.setItem(`kbo_vote_${game.gameId}`, 'away');
    renderPredictionCenter();
  });
  awayBox.append(awayTitle, awayVoteBtn);

  // 중앙 승부예측 승률 & 팬 투표율 비교
  const centerVs = node('div', null, 'stage-center-vs');
  centerVs.append(
    node(
      'div',
      `${game.dateKey} (${game.dayName}요일) · ${game.time} · ${game.stadium} · [${game.status}]`,
      'stage-game-meta'
    )
  );

  const probLabel = node('div', null, 'stage-prob-row');
  probLabel.append(
    node('span', `${game.awayMeta.name} 승률 ${game.awayWinProb}%`, 'positive'),
    node('span', '매치업 예상 승률', 'muted small'),
    node('span', `${game.homeMeta.name} 승률 ${game.homeWinProb}%`, 'negative')
  );
  const probBar = node('div', null, 'stage-prob-bar');
  const pAway = node('div', null, 'stage-prob-away');
  pAway.style.width = `${game.awayWinProb}%`;
  const pHome = node('div', null, 'stage-prob-home');
  pHome.style.width = `${game.homeWinProb}%`;
  probBar.append(pAway, pHome);

  const voteLabel = node('div', null, 'stage-prob-row');
  voteLabel.append(
    node('span', `팬 예측 ${awayVotePct}%`),
    node('span', `승부예측 ${totalVotes.toLocaleString('ko-KR')}명 참여`, 'muted small'),
    node('span', `팬 예측 ${homeVotePct}%`)
  );
  const voteBar = node('div', null, 'stage-prob-bar');
  const vAway = node('div', null, 'stage-prob-away');
  vAway.style.width = `${awayVotePct}%`;
  const vHome = node('div', null, 'stage-prob-home');
  vHome.style.width = `${homeVotePct}%`;
  voteBar.append(vAway, vHome);

  centerVs.append(probLabel, probBar, voteLabel, voteBar);

  const homeBox = node('div', null, 'stage-team-box home');
  const homeTitle = node('div', null, 'stage-team-title');
  const homeEmblem = node('div', game.homeMeta.name, 'stage-team-emblem');
  homeEmblem.style.background = game.homeMeta.color;
  const homeText = node('div');
  homeText.append(
    node('h3', `${game.homeMeta.full} (홈)`, 'stage-team-name'),
    node('div', `예상 선발: ${game.homeStarter?.name || '미정'}`, 'stage-team-sub')
  );
  homeTitle.append(homeText, homeEmblem);

  const homeVoteBtn = node(
    'button',
    `${game.userVote === 'home' ? '✓ ' : ''}홈 ${game.homeMeta.name} 승리 예측 (${homeVotePct}% · ${game.homeVotes.toLocaleString('ko-KR')}표)`,
    `vote-btn${game.userVote === 'home' ? ' voted-home' : ''}`
  );
  homeVoteBtn.type = 'button';
  homeVoteBtn.addEventListener('click', () => {
    localStorage.setItem(`kbo_vote_${game.gameId}`, 'home');
    renderPredictionCenter();
  });
  homeBox.append(homeTitle, homeVoteBtn);

  banner.append(awayBox, centerVs, homeBox);
  stage.append(banner);

  // 2. 선발투수 맞대결 카드 (클릭 시 선수 상세페이지 이동)
  const duelBox = node('div', null, 'starter-duel-box');
  duelBox.append(node('div', 'STARTING PITCHER MATCHUP · 선발투수 맞대결', 'starter-duel-title'));
  const duelGrid = node('div', null, 'starter-duel-grid');

  const makeStarterCard = (starter, teamMeta, sideCls) => {
    const card = node('div', null, `starter-card ${sideCls}`);
    if (!starter) {
      card.append(node('div', `${teamMeta.name} 선발투수 정보 없음`));
      return card;
    }
    const photo = createAvatarImg(starter.photoUrl, starter.name, 'starter-photo');
    const info = node('div', null, 'starter-info');
    const h4 = node('h4');
    h4.append(
      createTeamDot(teamMeta.code),
      node('span', `${starter.name} (${teamMeta.name} 선발투수)`)
    );
    const stats = node('div', null, 'starter-stats');
    stats.append(
      node('span', `2026 시즌 ${fmtExposure('starter', starter.scoreObj)}`),
      node('span', '선수 상세페이지 보기 ↗', 'positive')
    );
    info.append(h4, stats);
    card.append(photo, info);
    card.addEventListener('click', () => openPlayerDetailPage(starter.playerId, 'starter'));
    return card;
  };

  duelGrid.append(
    makeStarterCard(game.awayStarter, game.awayMeta, 'away'),
    node('span', 'VS', 'strip-vs'),
    makeStarterCard(game.homeStarter, game.homeMeta, 'home')
  );
  duelBox.append(duelGrid);
  stage.append(duelBox);

  // 3. 양 팀 1~9번 선발 타선 라인업 & 대기 불펜 (클릭 시 선수 상세페이지 이동)
  const lineupGrid = node('div', null, 'lineup-board-grid');

  const makeLineupColumn = (teamMeta, roster) => {
    const col = node('div', null, 'lineup-column');
    const head = node('div', null, 'lineup-col-head');
    const h3 = node('h3');
    h3.append(
      createTeamDot(teamMeta.code),
      node('span', `${teamMeta.full} 선발 라인업 (1~9번)`)
    );
    head.append(
      h3,
      node('span', '선수 클릭 시 상세페이지 이동 ↗', 'muted small')
    );
    col.append(head);

    const list = node('div', null, 'lineup-list');
    (roster?.lineup || []).forEach(b => {
      const row = node('div', null, 'lineup-row');
      const isCleanup = b.order >= 3 && b.order <= 5;
      const orderBadge = node('span', `${b.order}번`, `batting-order-badge${isCleanup ? ' cleanup' : ''}`);
      const avatar = createAvatarImg(b.photoUrl, b.name, 'lineup-avatar');
      const posPill = node('span', b.lineupPos, 'lineup-pos-pill');

      const nameWrap = node('div', null, 'lineup-player-name');
      nameWrap.append(node('span', b.name));

      const metrics = node('div', null, 'lineup-metrics');
      metrics.append(
        node('span', fmtExposure('batter', b.scoreObj), 'muted'),
        node('strong', '상세페이지 ↗', 'positive')
      );

      row.append(orderBadge, avatar, posPill, nameWrap, metrics);
      row.addEventListener('click', () => openPlayerDetailPage(b.playerId, 'batter'));
      list.append(row);
    });
    col.append(list);

    // 대기 불펜 3인
    const bullpenStrip = node('div', null, 'bullpen-strip');
    bullpenStrip.append(node('strong', '🛡️ 대기 불펜:'));
    (roster?.bullpen || []).forEach(rel => {
      const chip = node('button', `${rel.name} ↗`, 'bullpen-chip');
      chip.type = 'button';
      chip.addEventListener('click', () => openPlayerDetailPage(rel.playerId, 'reliever'));
      bullpenStrip.append(chip);
    });
    col.append(bullpenStrip);

    return col;
  };

  lineupGrid.append(
    makeLineupColumn(game.awayMeta, game.awayRoster),
    makeLineupColumn(game.homeMeta, game.homeRoster)
  );
  stage.append(lineupGrid);
}

/**
 * 시즌중 대진표 · 경기상태 · 선발투수 · 1~9번 타순 라인업 직접 업데이트 패널 렌더링
 */
function renderSeasonUpdatePanel(games, selectedGame) {
  const panel = $('#season-update-panel');
  if (!panel) return;
  panel.hidden = !predictionState.editorOpen;
  if (!predictionState.editorOpen || !selectedGame) return;

  panel.replaceChildren();

  const head = node('div', null, 'update-panel-head');
  head.append(
    node('h3', `⚙️ 시즌중 실시간 대진 · 선발 라인업 업데이트 (${selectedGame.dateKey} ${selectedGame.dayName}요일)`),
    node('span', '시즌 중 변경된 매치업·경기상태·선발투수·1~9번 타순을 즉시 수정하고 반영할 수 있습니다.', 'muted small')
  );
  panel.append(head);

  const grid = node('div', null, 'update-panel-grid');

  // 좌측: 해당 요일 5경기 대진 및 경기 상태 수정
  const scheduleCard = node('div', null, 'update-panel-card');
  scheduleCard.append(node('h4', `📅 ${selectedGame.dayName}요일 5경기 매치업 · 진행 상태 변경`));

  const matchRowsSelectors = [];
  games.forEach((g, i) => {
    const row = node('div', null, 'update-game-edit-row');
    row.append(node('strong', `GAME ${i + 1}`));

    const awaySelect = node('select');
    const homeSelect = node('select');
    TEAM_ORDER.forEach(code => {
      const optA = node('option', TEAM_META[code].name);
      optA.value = code;
      if (code === g.awayCode) optA.selected = true;
      awaySelect.append(optA);

      const optH = node('option', TEAM_META[code].name);
      optH.value = code;
      if (code === g.homeCode) optH.selected = true;
      homeSelect.append(optH);
    });

    const timeSelect = node('select');
    ['18:30', '17:00', '14:00', '18:00'].forEach(t => {
      const opt = node('option', t);
      opt.value = t;
      if (t === g.time) opt.selected = true;
      timeSelect.append(opt);
    });

    const statusSelect = node('select');
    ['경기예정', 'LIVE 진행중', '경기종료', '우천취소'].forEach(st => {
      const opt = node('option', st);
      opt.value = st;
      if (st === g.status) opt.selected = true;
      statusSelect.append(opt);
    });

    row.append(awaySelect, node('span', 'VS', 'muted'), homeSelect, timeSelect, statusSelect);
    scheduleCard.append(row);
    matchRowsSelectors.push({ awaySelect, homeSelect, timeSelect, statusSelect });
  });

  // 우측: 현재 선택된 경기의 양 팀 선발투수 & 1~9번 선발 라인업 수정
  const lineupCard = node('div', null, 'update-panel-card');
  lineupCard.append(
    node('h4', `⚾ 선택 경기 [GAME ${selectedGame.idx + 1}: ${selectedGame.awayMeta.name} vs ${selectedGame.homeMeta.name}] 선발 · 1~9번 라인업 업데이트`)
  );

  const lineupCols = node('div', null, 'update-lineup-columns');

  const buildTeamLineupEditor = (teamCode, currentStarter, currentLineup, sideLabel) => {
    const box = node('div', null, 'update-lineup-box');
    const meta = TEAM_META[teamCode];
    const raw = predictionState.rawByTeam.get(teamCode) || { batters: [], starters: [], relievers: [] };
    const pitchers = [...raw.starters, ...raw.relievers];

    const title = node('h5');
    title.append(createTeamDot(teamCode), node('span', `${meta.full} (${sideLabel})`));
    box.append(title);

    // 선발투수 선택
    const starterRow = node('div', null, 'update-slot-row');
    starterRow.append(node('strong', '선발'), node('span', '투수', 'muted'));
    const starterSel = node('select', null, 'update-lineup-select');
    pitchers.forEach(p => {
      const opt = node('option', `${p.name} (${fmtExposure('starter', p.scoreObj)})`);
      opt.value = p.playerId;
      if (currentStarter && p.playerId === currentStarter.playerId) opt.selected = true;
      starterSel.append(opt);
    });
    starterRow.append(starterSel);
    box.append(starterRow);

    const slotSelectors = [];
    for (let i = 0; i < 9; i++) {
      const cur = currentLineup[i] || raw.batters[i];
      const sRow = node('div', null, 'update-slot-row');
      sRow.append(node('span', `${i + 1}번`));

      const posSel = node('select', null, 'update-lineup-select');
      LINEUP_POSITIONS.forEach(pos => {
        const opt = node('option', pos);
        opt.value = pos;
        if (cur && cur.lineupPos === pos) opt.selected = true;
        posSel.append(opt);
      });

      const batterSel = node('select', null, 'update-lineup-select');
      raw.batters.forEach(b => {
        const opt = node('option', `${b.name} (${b.position})`);
        opt.value = b.playerId;
        if (cur && b.playerId === cur.playerId) opt.selected = true;
        batterSel.append(opt);
      });

      sRow.append(posSel, batterSel);
      box.append(sRow);
      slotSelectors.push({ posSel, batterSel });
    }

    return { box, starterSel, slotSelectors };
  };

  const awayEditor = buildTeamLineupEditor(
    selectedGame.awayCode,
    selectedGame.awayStarter,
    selectedGame.awayRoster?.lineup || [],
    '원정'
  );
  const homeEditor = buildTeamLineupEditor(
    selectedGame.homeCode,
    selectedGame.homeStarter,
    selectedGame.homeRoster?.lineup || [],
    '홈'
  );

  lineupCols.append(awayEditor.box, homeEditor.box);
  lineupCard.append(lineupCols);

  grid.append(scheduleCard, lineupCard);
  panel.append(grid);

  const foot = node('div', null, 'update-panel-foot');
  const resetBtn = node('button', '↺ 이 요일 기본 대진·라인업으로 복원', 'secondary update-action-btn');
  resetBtn.type = 'button';
  resetBtn.addEventListener('click', () => {
    const overrides = loadSeasonOverrides();
    if (overrides.days) delete overrides.days[selectedGame.dateKey];
    if (overrides.lineups) {
      Object.keys(overrides.lineups).forEach(k => {
        if (k.startsWith(selectedGame.dateKey)) delete overrides.lineups[k];
      });
    }
    saveSeasonOverrides(overrides);
    renderPredictionCenter();
  });

  const saveBtn = node('button', '💾 시즌중 업데이트 저장 · 즉시 반영', 'update-editor-btn');
  saveBtn.type = 'button';
  saveBtn.addEventListener('click', () => {
    const overrides = loadSeasonOverrides();
    if (!overrides.days) overrides.days = {};
    if (!overrides.lineups) overrides.lineups = {};

    overrides.days[selectedGame.dateKey] = matchRowsSelectors.map(sel => ({
      awayCode: sel.awaySelect.value,
      homeCode: sel.homeSelect.value === sel.awaySelect.value
        ? (TEAM_ORDER.find(c => c !== sel.awaySelect.value) || 'LG')
        : sel.homeSelect.value,
      time: sel.timeSelect.value,
      status: sel.statusSelect.value
    }));

    const updatedMatch = overrides.days[selectedGame.dateKey][selectedGame.idx];
    const targetGameId = `${selectedGame.dateKey}_${updatedMatch.awayCode}_${updatedMatch.homeCode}`;

    overrides.lineups[targetGameId] = {
      away: {
        starterId: awayEditor.starterSel.value,
        slots: awayEditor.slotSelectors.map(s => ({ pos: s.posSel.value, playerId: s.batterSel.value }))
      },
      home: {
        starterId: homeEditor.starterSel.value,
        slots: homeEditor.slotSelectors.map(s => ({ pos: s.posSel.value, playerId: s.batterSel.value }))
      }
    };

    saveSeasonOverrides(overrides);
    renderPredictionCenter();
  });

  foot.append(resetBtn, saveBtn);
  panel.append(foot);
}

function renderPredictionCenter() {
  if (!predictionState.loaded) return;
  renderDayTabs();
  const games = getDailyFiveGames(predictionState.weekOffset, predictionState.dayIndex);
  if (predictionState.selectedGameIdx >= games.length) {
    predictionState.selectedGameIdx = 0;
  }
  const selectedGame = games[predictionState.selectedGameIdx];
  renderTeamQuickRibbon(games, selectedGame);
  renderDailyGamesStrip(games);
  renderMainMatchupStage(selectedGame);
  renderSeasonUpdatePanel(games, selectedGame);
  updateStatusBanner();
}

function initPredictionControls() {
  predictionState.dayIndex = getTodayDayIndex();

  $('#prev-week-btn')?.addEventListener('click', () => {
    predictionState.weekOffset--;
    renderPredictionCenter();
  });

  $('#next-week-btn')?.addEventListener('click', () => {
    predictionState.weekOffset++;
    renderPredictionCenter();
  });

  $('#refresh-status-btn')?.addEventListener('click', async () => {
    const statusEl = $('#update-status-text');
    if (statusEl) statusEl.textContent = '2026 시즌 최신 데이터 동기화 중…';
    await loadAll2026RostersForPrediction();
    renderPredictionCenter();
  });

  const toggleEditorBtn = $('#toggle-update-editor-btn');
  toggleEditorBtn?.addEventListener('click', () => {
    predictionState.editorOpen = !predictionState.editorOpen;
    toggleEditorBtn.setAttribute('aria-expanded', String(predictionState.editorOpen));
    toggleEditorBtn.textContent = predictionState.editorOpen
      ? '✕ 시즌중 업데이트 닫기'
      : '⚙️ 시즌중 대진 · 라인업 업데이트';
    renderPredictionCenter();
  });

  const autoBtn = $('#auto-day-toggle');
  autoBtn?.addEventListener('click', () => {
    if (predictionState.autoCycleTimer) {
      clearInterval(predictionState.autoCycleTimer);
      predictionState.autoCycleTimer = null;
      autoBtn.setAttribute('aria-pressed', 'false');
      autoBtn.textContent = '⟳ 요일 자동 넘김: 꺼짐';
    } else {
      autoBtn.setAttribute('aria-pressed', 'true');
      autoBtn.textContent = '⟳ 요일 자동 넘김: 작동 중 (5초)';
      predictionState.autoCycleTimer = setInterval(() => {
        // 화(1)~일(6) 요일을 자동으로 순환 (월요일 제외)
        predictionState.dayIndex = predictionState.dayIndex >= 6 ? 1 : predictionState.dayIndex + 1;
        predictionState.selectedGameIdx = 0;
        renderPredictionCenter();
      }, 5000);
    }
  });
}

function boardRows(target, posts, teams) {
  target.replaceChildren();
  if (!posts.length) {
    target.append(node('li', '아직 게시글이 없습니다. 첫 이야기를 남겨보세요.', 'board-empty'));
    return;
  }
  for (const p of posts) {
    const row = node('li'), link = node('a', null, 'board-row');
    link.href = `/community.html?post=${p.id}`;
    const title = node('span', null, 'board-row-title');
    title.append(node('span', p.title), node('small', `[${p.commentCount}]`));
    link.append(node('span', p.team || '자유', 'board-tag'), title, node('span', `♥ ${p.likeCount}`, 'board-likes'));
    link.title = `${teams.get(p.team) || '자유게시판'} · ${p.author}`;
    row.append(link);
    target.append(row);
  }
}

async function loadHomeCommunity() {
  const teams = new Map();
  try { (await api('/teams')).forEach(t => teams.set(t.code, t.name)); } catch { /* ignore */ }
  await Promise.all(['latest', 'hot'].map(async sort => {
    const target = $(`#home-${sort}`);
    try {
      const data = await api(`/community/posts?sort=${sort}&size=8`);
      boardRows(target, data.content, teams);
    } catch {
      target.replaceChildren(node('li', '게시글을 불러오지 못했습니다. ', 'board-empty'));
      const retry = node('button', '다시 불러오기', 'secondary');
      retry.onclick = loadHomeCommunity;
      target.append(retry);
    }
  }));
}

async function initHomeAll() {
  initPredictionControls();
  loadHomeCommunity();
  try {
    await loadAll2026RostersForPrediction();
    renderPredictionCenter();
  } catch {
    const stage = $('#main-matchup-stage');
    if (stage) stage.textContent = '매치업 데이터를 불러오지 못했습니다.';
  }
}

initHomeAll();

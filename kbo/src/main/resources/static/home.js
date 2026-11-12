'use strict';

function renderSpotlightCards(result, roleKey = 'batter', sortMode = 'value') {
  const target = $('#player-cards');
  target.replaceChildren();

  const roleName = ROLES[roleKey] || '선수';
  $('#spotlight-title').textContent = sortMode === 'performance'
    ? `2026 시즌 ${roleName} 실력점수 순위`
    : `2026 시즌 ${roleName} 가성비 순위`;

  if (!result.content || !result.content.length) {
    target.append(node('p', '검색 결과가 없습니다. 다른 이름이나 조건으로 찾아보세요.', 'board-empty'));
    return;
  }

  result.content.forEach((item, idx) => {
    const p = item.player;
    const s = (item.scores && item.scores[0]) || {};
    const v = (item.values && item.values[0]) || {};
    const rankNum = page * 20 + idx + 1;
    const tier = computeTier(s, v, sortMode);

    const card = node('button', null, 'spotlight-card');
    card.type = 'button';
    card.setAttribute('aria-label', `${rankNum}위 ${p.season_name}, 상세 보기`);

    const top = node('div', null, 'spotlight-top');
    top.append(
      node('span', `#${String(rankNum).padStart(2, '0')}`, 'rank-number'),
      node('span', tier.label, `tier-badge tier-${tier.code}`)
    );

    const art = node('div', null, 'spotlight-avatar-wrap');
    if (item.photoUrl) {
      const img = node('img', null, 'spotlight-avatar');
      img.src = item.photoUrl;
      img.alt = `${p.season_name} 사진`;
      img.loading = 'lazy';
      img.addEventListener('error', () => {
        const fallback = node('div', null, 'player-monogram');
        fallback.append(node('span', p.season_name.slice(0, 1)));
        img.replaceWith(fallback);
      }, { once: true });
      art.append(img);
    } else {
      const fallback = node('div', null, 'player-monogram');
      fallback.append(node('span', p.season_name.slice(0, 1)));
      art.append(fallback);
    }

    const title = node('div', null, 'spotlight-name');
    title.append(
      node('h3', p.season_name),
      node('span', `${fmtTeams(p.teams)} · ${p.primary_position || roleName} · ${fmtSalary(p)}`)
    );

    const score = node('div', null, 'spotlight-score');
    if (sortMode === 'performance') {
      score.append(node('span', '실력점수'), node('strong', `${number(s.performance_score, 2)}점`));
    } else {
      score.append(node('span', '가성비 지수'), node('strong', signedNumber(v.standardized_gap, 2)));
    }

    card.append(top, art, title, score, node('span', '선수 상세 분석 보기 ↗', 'spotlight-link'));
    card.onclick = () => openPlayerInTierPage(p.player_id, roleKey);
    target.append(card);
  });

  target.scrollLeft = 0;
  syncCardButtons();
}

function syncCardButtons() {
  const cards = $('#player-cards');
  if (!cards) return;
  $('#cards-prev').disabled = cards.scrollLeft <= 1;
  $('#cards-next').disabled = cards.scrollLeft + cards.clientWidth >= cards.scrollWidth - 2;
}

$('#cards-prev').onclick = () => $('#player-cards').scrollBy({ left: -$('#player-cards').clientWidth, behavior: 'smooth' });
$('#cards-next').onclick = () => $('#player-cards').scrollBy({ left: $('#player-cards').clientWidth, behavior: 'smooth' });
$('#player-cards').addEventListener('scroll', syncCardButtons, { passive: true });
window.addEventListener('resize', syncCardButtons);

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
loadHomeCommunity();

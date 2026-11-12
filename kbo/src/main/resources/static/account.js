'use strict';
const $ = selector => document.querySelector(selector);
let csrfToken = '', me = null;
const teams = new Map();

function message(text) {
  $('#account-message').textContent = text;
}

function switchAuthTab(mode) {
  const isLogin = mode === 'login';
  $('#login-form').hidden = !isLogin;
  $('#signup-form').hidden = isLogin;
  $('#tab-login')?.classList.toggle('active', isLogin);
  $('#tab-signup')?.classList.toggle('active', !isLogin);
  $('#tab-login')?.setAttribute('aria-selected', String(isLogin));
  $('#tab-signup')?.setAttribute('aria-selected', String(!isLogin));
  if ($('#auth-title')) {
    $('#auth-title').textContent = isLogin ? '크보가이드 로그인' : '크보가이드 회원가입';
  }
}

$('#tab-login')?.addEventListener('click', () => {
  message('');
  switchAuthTab('login');
});

$('#tab-signup')?.addEventListener('click', () => {
  message('');
  switchAuthTab('signup');
});

async function request(path, method = 'GET', body) {
  const headers = { Accept: 'application/json' };
  if (body !== undefined) headers['Content-Type'] = 'application/json';
  if (method !== 'GET') headers['X-CSRF-TOKEN'] = csrfToken;
  const response = await fetch(`/api/v1${path}`, {
    method,
    headers,
    credentials: 'same-origin',
    body: body === undefined ? undefined : JSON.stringify(body)
  });
  const data = response.status === 204 ? null : await response.json();
  if (!response.ok) {
    const error = new Error(data?.message || '요청에 실패했습니다.');
    error.status = response.status;
    throw error;
  }
  return data;
}

async function renewToken() {
  csrfToken = (await request('/auth/csrf')).token;
}

function element(tag, text) {
  const el = document.createElement(tag);
  if (text != null) el.textContent = text;
  return el;
}

function showGuest() {
  me = null;
  $('#guest-panels').hidden = false;
  $('#member-panels').hidden = true;
  $('#logout').hidden = true;
  switchAuthTab('login');
  $('#member-info').replaceChildren();
  $('#favorite-list').replaceChildren();
  $('#members-list').replaceChildren();
  for (const id of ['profile-form', 'team-form', 'password-form', 'withdraw-form']) {
    $(`#${id}`).reset();
  }
}

async function loadProfile() {
  try {
    me = await request('/me');
    $('#guest-panels').hidden = true;
    $('#member-panels').hidden = false;
    $('#logout').hidden = false;
    $('#admin-panel').hidden = me.role !== 'ADMIN';
    $('#member-info').replaceChildren();
    for (const [label, value] of [
      ['아이디', me.username],
      ['권한', me.role === 'ADMIN' ? '관리자' : '일반 회원'],
      ['선호 구단', teams.get(me.preferredTeam) || '선택 안 함'],
      ['가입 시각', me.createdAt ? new Date(me.createdAt).toLocaleString('ko-KR', { timeZone: 'Asia/Seoul' }) : '기존 기록 없음']
    ]) {
      $('#member-info').append(element('dt', label), element('dd', value));
    }
    $('#profile-form').elements.nickname.value = me.nickname;
    $('#profile-form').elements.email.value = me.email;
    $('#preferred-team').value = me.preferredTeam || '';
    try {
      const favorites = await request('/me/favorites');
      $('#favorite-list').replaceChildren();
      $('#favorite-status').textContent = favorites.length ? `관심 선수 ${favorites.length}명` : '관심 선수가 없습니다.';
      for (const player of favorites) {
        $('#favorite-list').append(element('li', `${player.data.name} · ${player.data.season} 시즌`));
      }
    } catch (error) {
      $('#favorite-status').textContent = error.message;
    }
  } catch (error) {
    if (error.status === 401) showGuest();
    else throw error;
  }
}

function handleForm(id, action) {
  const form = $(`#${id}`);
  form.addEventListener('submit', async event => {
    event.preventDefault();
    const button = form.querySelector('button[type=submit]');
    button.disabled = true;
    message('처리 중…');
    try {
      await action(Object.fromEntries(new FormData(form)), form);
    } catch (error) {
      message(error.message);
      if (error.status === 401) {
        showGuest();
        await renewToken();
      }
    } finally {
      button.disabled = false;
    }
  });
}

$('#signup-kind').addEventListener('change', () => {
  const admin = $('#signup-kind').value === 'ADMIN';
  $('#admin-token-label').hidden = !admin;
  $('#admin-token').disabled = !admin;
  $('#admin-token').required = admin;
  $('#admin-token').value = '';
});

handleForm('signup-form', async (input, form) => {
  const member = {
    username: input.username,
    password: input.password,
    nickname: input.nickname,
    email: input.email,
    preferredTeam: input.preferredTeam || null
  };
  const admin = $('#signup-kind').value === 'ADMIN';
  await request(admin ? '/auth/admin/signup' : '/auth/signup', 'POST', admin ? { member, token: input.token } : member);
  $('#login-form').elements.username.value = input.username;
  form.reset();
  $('#admin-token-label').hidden = true;
  $('#admin-token').disabled = true;
  $('#admin-token').required = false;
  switchAuthTab('login');
  message('회원가입이 완료되었습니다. 로그인해 주세요.');
});

handleForm('login-form', async (input, form) => {
  await request('/auth/login', 'POST', input);
  form.reset();
  await renewToken();
  await loadProfile();
  message('로그인되었습니다.');
});

handleForm('profile-form', async input => {
  await request('/me', 'PATCH', input);
  await loadProfile();
  message('회원정보를 저장했습니다.');
});

handleForm('team-form', async input => {
  await request('/me/preferred-team', input.team ? 'PUT' : 'DELETE', input.team ? { team: input.team } : undefined);
  await loadProfile();
  message('선호 구단을 저장했습니다.');
});

handleForm('password-form', async (input, form) => {
  await request('/me/password', 'PUT', input);
  form.reset();
  showGuest();
  await renewToken();
  message('비밀번호를 변경했습니다. 다시 로그인해 주세요.');
});

handleForm('withdraw-form', async (input, form) => {
  await request('/me', 'DELETE', { password: input.password });
  form.reset();
  showGuest();
  await renewToken();
  message('회원탈퇴가 완료되었습니다.');
});

$('#logout').addEventListener('click', async () => {
  $('#logout').disabled = true;
  try {
    await request('/auth/logout', 'POST');
    showGuest();
    await renewToken();
    message('로그아웃되었습니다.');
  } catch (error) {
    message(error.message);
  } finally {
    $('#logout').disabled = false;
  }
});

$('#load-members').addEventListener('click', async () => {
  try {
    const result = await request('/admin/members');
    $('#members-list').replaceChildren();
    for (const member of result.content) {
      const row = element('tr');
      for (const value of [member.username, member.nickname, member.role, teams.get(member.preferredTeam) || '—']) {
        row.append(element('td', value));
      }
      $('#members-list').append(row);
    }
    message(`전체 회원 ${result.totalElements}명`);
  } catch (error) {
    message(error.message);
  }
});

async function init() {
  try {
    await renewToken();
    for (const team of await request('/teams')) {
      teams.set(team.code, team.name);
      for (const selector of ['#signup-team', '#preferred-team']) {
        const option = element('option', team.name);
        option.value = team.code;
        $(selector).append(option);
      }
    }
    await loadProfile();
  } catch (error) {
    message(error.message);
  }
}
init();

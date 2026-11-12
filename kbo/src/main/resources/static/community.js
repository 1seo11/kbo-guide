'use strict';
const $=s=>document.querySelector(s), teams=new Map();
let me=null,csrf='',sort='latest',page=0,totalPages=0,current=null,editId=null,commentPage=0,commentPages=0,listVersion=0,detailVersion=0;
const el=(tag,text,cls)=>{const n=document.createElement(tag);if(text!=null)n.textContent=text;if(cls)n.className=cls;return n;};
const date=value=>new Date(value).toLocaleString('ko-KR',{timeZone:'Asia/Seoul',month:'numeric',day:'numeric',hour:'2-digit',minute:'2-digit'});
const tag=code=>teams.get(code)||'자유';
function notice(text=''){$('#notice').textContent=text;}
async function request(path,method='GET',body){
 const headers={Accept:'application/json'};if(body!==undefined)headers['Content-Type']='application/json';if(method!=='GET')headers['X-CSRF-TOKEN']=csrf;
 const r=await fetch('/api/v1'+path,{method,headers,credentials:'same-origin',body:body===undefined?undefined:JSON.stringify(body)});
 const data=r.status===204?null:await r.json();if(!r.ok){const e=new Error(data?.message||'요청을 처리하지 못했습니다.');e.status=r.status;throw e;}return data;
}
async function run(button,action){if(button)button.disabled=true;notice();try{await action();}catch(e){notice(e.status===401?'로그인이 필요합니다. 로그인 후 다시 시도해 주세요.':e.message);}finally{if(button)button.disabled=false;}}
function needLogin(){if(me)return true;notice('로그인 후 이용할 수 있습니다. 위의 로그인 · 마이페이지를 눌러 주세요.');return false;}
function button(text,action,cls='secondary'){const b=el('button',text,cls);b.type='button';b.addEventListener('click',()=>run(b,action));return b;}
function preview(target,posts){target.replaceChildren();if(!posts.length){target.append(el('li','아직 게시글이 없습니다.','empty'));return;}for(const p of posts){const row=el('li');row.append(el('span',tag(p.team),'tag'),button(`${p.title} [${p.commentCount}]`,()=>openPost(p.id),'preview-title'),el('span',`♥ ${p.likeCount}`,'like-total'));target.append(row);}}
async function highlights(){const [latest,hot]=await Promise.all([request('/community/posts?size=6'),request('/community/posts?sort=hot&size=6')]);preview($('#latest-preview'),latest.content);preview($('#hot-preview'),hot.content);}
async function list(){const version=++listVersion;const params=new URLSearchParams(new FormData($('#search-form')));params.set('sort',sort);params.set('page',page);params.set('size','15');
 const data=await request('/community/posts?'+params);if(version!==listVersion)return;totalPages=data.totalPages;
 if(page>0&&page>=totalPages){page=Math.max(0,totalPages-1);return list();}
 $('#board-title').textContent=sort==='hot'?'HOT 게시판':'자유게시판 · 최신글';document.querySelectorAll('.board-tabs [data-sort]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.sort===sort)));
 const target=$('#post-list');target.replaceChildren();if(!data.content.length){const row=el('tr'),cell=el('td','게시글이 없습니다. 첫 이야기를 남겨 주세요.','empty');cell.colSpan=5;row.append(cell);target.append(row);}
 for(const p of data.content){const row=el('tr'),title=el('td');title.append(button(`${p.hot?'HOT · ':''}${p.title} [${p.commentCount}]`,()=>openPost(p.id),'post-title-link'));row.append(el('td',tag(p.team)),title,el('td',p.author),el('td',p.likeCount),el('td',date(p.createdAt)));target.append(row);}
 $('#pages').textContent=`${totalPages?page+1:0} / ${totalPages} · ${data.totalElements}개`;
 $('#prev').disabled=page<=0;$('#next').disabled=page+1>=totalPages;
}
async function refresh(){await Promise.all([list(),highlights()]);}
async function openPost(id,scroll=true){const version=++detailVersion;const d=await request(`/community/posts/${id}`);if(version!==detailVersion)return;current=d;commentPage=0;renderPost();await loadComments();if(scroll)$('#post-detail').scrollIntoView({behavior:'smooth',block:'start'});}
function renderPost(){const d=current,p=d.post;$('#post-detail').hidden=false;$('#post-title').textContent=p.title;$('#post-meta').textContent=`${tag(p.team)} · ${p.author} · ${date(p.createdAt)} (한국 시간)${p.updatedAt!==p.createdAt?' · 수정됨':''}`;$('#post-content').textContent=d.content;$('#like').textContent=`${d.liked?'♥ 좋아요 취소':'♡ 좋아요'} ${p.likeCount}`;$('#like').setAttribute('aria-pressed',String(d.liked));$('#edit-post').hidden=$('#delete-post').hidden=!d.canManage;$('#comment-form').hidden=!me;$('#comment-login').hidden=!!me;$('#comments-title').textContent=`댓글 ${p.commentCount}`;}
async function loadComments(){if(!current)return;const id=current.post.id,version=detailVersion;const result=await request(`/community/posts/${id}/comments?page=${commentPage}`);if(version!==detailVersion||current?.post.id!==id)return;commentPages=result.totalPages;
 if(commentPage>0&&commentPage>=commentPages){commentPage=Math.max(0,commentPages-1);return loadComments();}
 const target=$('#comment-list');target.replaceChildren();if(!result.content.length)target.append(el('p','첫 댓글을 남겨 주세요.','empty'));
 for(const c of result.content){const item=el('section',null,'comment'),head=el('div',null,'toolbar');head.append(el('strong',c.author),el('span',date(c.createdAt)+(c.updatedAt!==c.createdAt?' · 수정됨':''),'muted small'));item.append(head,el('p',c.content));if(c.canManage){const actions=el('div',null,'comment-actions');actions.append(button('수정',()=>editComment(item,c,id)),button('삭제',async()=>{if(!confirm('댓글을 삭제할까요?'))return;await request(`/community/posts/${id}/comments/${c.id}`,'DELETE');await openPost(id,false);await refresh();}));item.append(actions);}target.append(item);}
 $('#comment-pages').textContent=`${commentPages?commentPage+1:0} / ${commentPages}`;$('#comment-prev').disabled=commentPage<=0;$('#comment-next').disabled=commentPage+1>=commentPages;
}
function editComment(item,c,id){if(item.querySelector('form'))return;const f=el('form',null,'comment-edit'),input=el('textarea');input.value=c.content;input.required=true;input.maxLength=2000;input.rows=3;input.setAttribute('aria-label','댓글 수정');const save=el('button','저장');save.type='submit';f.append(input,save,button('취소',()=>f.remove()));f.addEventListener('submit',e=>{e.preventDefault();run(save,async()=>{await request(`/community/posts/${id}/comments/${c.id}`,'PUT',{content:input.value});await loadComments();});});item.append(f);input.focus();}
function showEditor(d=null){if(!needLogin())return;editId=d?.post.id??null;$('#editor').hidden=false;$('#editor-title').textContent=editId?'게시글 수정':'새 글 작성';const f=$('#post-form');f.elements.title.value=d?.post.title??'';f.elements.content.value=d?.content??'';f.elements.team.value=d?.post.team??'';$('#editor').scrollIntoView({behavior:'smooth',block:'start'});f.elements.title.focus();}
$('#write').onclick=()=>showEditor();$('#cancel-edit').onclick=()=>{$('#editor').hidden=true;editId=null;};$('#edit-post').onclick=()=>showEditor(current);
$('#close-post').onclick=()=>{detailVersion++;current=null;$('#post-detail').hidden=true;$('#comment-form').reset();};
$('#post-form').addEventListener('submit',e=>{e.preventDefault();run(e.submitter,async()=>{const f=e.currentTarget,body=Object.fromEntries(new FormData(f));body.team=body.team||null;const d=await request('/community/posts'+(editId?`/${editId}`:''),editId?'PUT':'POST',body);$('#editor').hidden=true;editId=null;f.reset();await refresh();await openPost(d.post.id);notice('게시글을 저장했습니다.');});});
$('#delete-post').onclick=()=>run($('#delete-post'),async()=>{if(!current||!confirm('게시글을 삭제할까요? 삭제한 글과 댓글은 게시판에서 보이지 않습니다.'))return;await request(`/community/posts/${current.post.id}`,'DELETE');detailVersion++;current=null;$('#post-detail').hidden=true;$('#editor').hidden=true;await refresh();notice('게시글을 삭제했습니다.');});
$('#like').onclick=()=>run($('#like'),async()=>{if(!needLogin()||!current)return;const id=current.post.id,version=detailVersion;const r=await request(`/community/posts/${id}/like`,current.liked?'DELETE':'PUT');if(version===detailVersion&&current?.post.id===id){current.liked=r.liked;current.post.likeCount=r.likeCount;renderPost();}await refresh();});
$('#comment-form').addEventListener('submit',e=>{e.preventDefault();const f=e.currentTarget;run(e.submitter,async()=>{if(!needLogin()||!current)return;const id=current.post.id;await request(`/community/posts/${id}/comments`,'POST',{content:f.elements.content.value});f.reset();await openPost(id,false);await refresh();});});
$('#search-form').addEventListener('submit',e=>{e.preventDefault();page=0;run(null,list);});
document.querySelectorAll('[data-sort]').forEach(b=>b.onclick=()=>run(b,async()=>{sort=b.dataset.sort;page=0;await list();}));
$('#prev').onclick=()=>{if(page>0){page--;run(null,list);}};$('#next').onclick=()=>{if(page+1<totalPages){page++;run(null,list);}};
$('#comment-prev').onclick=()=>{if(commentPage>0){commentPage--;run(null,loadComments);}};$('#comment-next').onclick=()=>{if(commentPage+1<commentPages){commentPage++;run(null,loadComments);}};
async function init(){csrf=(await request('/auth/csrf')).token;try{me=await request('/me');}catch(e){if(e.status!==401)throw e;}$('#identity').textContent=me?`${me.nickname}님, 오늘의 야구 이야기를 들려주세요.`:'읽기와 검색은 누구나, 글·댓글·좋아요는 로그인 후 이용할 수 있습니다.';for(const t of await request('/teams')){teams.set(t.code,t.name);for(const id of ['#team-filter','#post-team']){const option=el('option',t.name);option.value=t.code;$(id).append(option);}}const params=new URLSearchParams(location.search);if(params.get('sort')==='hot')sort='hot';await refresh();const post=params.get('post');if(post&&/^[1-9]\d*$/.test(post)&&Number.isSafeInteger(Number(post)))await openPost(Number(post));}
run(null,init);

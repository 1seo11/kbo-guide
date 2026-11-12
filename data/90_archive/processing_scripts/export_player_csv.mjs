import fs from 'node:fs/promises';
import path from 'node:path';
import {createRequire} from 'node:module';
import {fileURLToPath,pathToFileURL} from 'node:url';
const require=createRequire('C:/Users/PC/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/package.json');
const {Workbook}=await import(pathToFileURL(require.resolve('@oai/artifact-tool')).href);
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
const audit=path.join(root,'data-audit');const dest=path.join(root,'data-csv');
const read=async p=>JSON.parse(await fs.readFile(path.join(audit,p),'utf8'));
const rows=await read('player-dataset/player_seasons.json');
const oldScores=await read('play-score-v2/player_scores.json');
await fs.mkdir(dest,{recursive:true});
const manifests=[];
function literal(v){if(v==null)return '';if(typeof v==='boolean')return v?'true':'false';return String(v);}
function quote(v){const s=literal(v);return /[",\r\n]/.test(s)?'"'+s.replaceAll('"','""')+'"':s;}
async function save(name,data,headers=Object.keys(data[0])){
  const wb=Workbook.create();const sheet=wb.worksheets.add('Data');
  const matrix=[headers,...data.map(r=>headers.map(h=>r[h]??null))];
  const encoded=matrix.map(r=>r.map(v=>typeof v==='string'&&/^\d{4}-\d{2}-\d{2}T/.test(v)?'timestamp_literal:'+v:v));
  const range=sheet.getRangeByIndexes(0,0,matrix.length,headers.length);range.setNumberFormat('@');range.values=encoded;wb.recalculate();
  const stored=range.values.map(r=>r.map(v=>typeof v==='string'&&v.startsWith('timestamp_literal:')?v.slice(18):v));
  if(stored.length!==matrix.length)throw Error('Row count mismatch '+name);
  for(let i=0;i<matrix.length;i++)for(let j=0;j<headers.length;j++)if(literal(stored[i][j])!==literal(matrix[i][j]))throw Error('Value changed '+name+' '+i+':'+j+' '+JSON.stringify([stored[i][j],matrix[i][j]]));
  await fs.writeFile(path.join(dest,name),'\uFEFF'+stored.map(r=>r.map(quote).join(',')).join('\r\n')+'\r\n','utf8');
  manifests.push({file:name,rows:data.length,columns:headers.length});console.log(name,data.length);
}
const pick=(r,fields)=>Object.fromEntries(fields.map(k=>[k,r[k]]));
const seasonFields=['player_id','season','season_name','current_name','provider_id','kbo_id','birth','identity_status','first_pro_join_year','elapsed_years','current_elapsed_years','photo_url','photo_status','photo_source_url','salary_amount','salary_currency','salary_status','salary_type','salary_source_url','primary_position','primary_position_status','contract_category','contract_category_status'];
await save('player_seasons.csv',rows.map(r=>({...pick(r,seasonFields),teams:r.teams.map(t=>t.team).join('|'),roles:r.roles.join('|'),career_status:r.career_evidence.status,career_source_url:r.career_evidence.source_url,career_basis:r.career_evidence.basis})));
await save('player_season_teams.csv',rows.flatMap(r=>r.teams));
await save('career_evidence.csv',[...new Map(rows.map(r=>[r.player_id,{player_id:r.player_id,name:r.current_name,...r.career_evidence}])).values()]);
await save('position_observations.csv',rows.flatMap(r=>Object.entries(r.position_observations).map(([position,count])=>({player_id:r.player_id,season:r.season,position,roster_observations:count,basis:'roster_not_defensive_innings'}))));
await save('official_metrics.csv',rows.flatMap(r=>Object.entries(r.official_metrics).flatMap(([role,m])=>Object.entries(m.metrics).map(([metric,value])=>({player_id:r.player_id,season:r.season,role,metric,value,source:m.source})))));
const lookup=new Map(rows.map(r=>[r.player_id+'_'+r.season,r]));
await save('performance_inputs.csv',oldScores.map(s=>{
 const p=lookup.get(s.player_id+'_'+s.season);if(!p)throw Error('Missing player');
 return {...pick(s,['player_id','season','role','name','base_raw','two_strike_points','long_outing_points','risp_points','risp_opportunities','risp_successes','risp_expected_successes','context_raw','context_PA_coverage','source_PA','verified_context_PA','score_eligible','model_status']),score_hold_reasons:s.score_hold_reasons.join('|'),first_pro_join_year:p.first_pro_join_year,elapsed_years:p.elapsed_years,salary_amount:p.salary_amount,salary_currency:p.salary_currency,primary_position:p.primary_position,contract_category:p.contract_category};
}));
await save('enrichment_queue.csv',await read('player-dataset/enrichment_queue.json'));
await save('score_settings.csv',[
 {parameter:'context_weight',value:0.2,description:'실력점수에서 상황점수 비중. 기본점수 비중은 1에서 이 값을 뺀 값'},
 {parameter:'score_center',value:50,description:'표준화 점수 중심값'},
 {parameter:'score_scale',value:10,description:'표준화 점수 배율'},
 {parameter:'minimum_context_coverage',value:0.95,description:'상황 판정 검증 타석 비율 하한'},
 {parameter:'minimum_risp_opportunities',value:20,description:'득점권 최소 기회 수'}
]);
await save('file_inventory.csv',manifests,['file','rows','columns']);

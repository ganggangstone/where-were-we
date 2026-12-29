"""Presentation checks use fictional state in Chrome; native calls are blocked."""
import support  # blocks real AI CLIs; drops an inherited WHERE_WERE_WE_SETTINGS
from support import CHROME,compiled_probe,dump_dom
import json,re,subprocess,tempfile,unittest
from pathlib import Path

class Clarity(unittest.TestCase):
 def test_results_actions_and_warnings_remain_visible_in_flat_layout(self):
  if not CHROME.exists():self.skipTest('Chrome is required')
  root=Path(__file__).resolve().parents[1];source=(root/'ui/index.html').read_text()
  script=source.split('<script>',1)[1].split('</script>',1)[0].split("$('q').oninput",1)[0]
  script+=source[source.index('function renderSettings() {'):source.index("$('settings').onclick")]
  script+=source[source.index('function renderAgentPrompt() {'):source.index("$('agent').onclick")]
  script+=(root/'ui/connection.js').read_text()
  bootstrap="window.__TAURI__={core:{invoke:async()=>{throw Error('Unexpected native action');}}};"
  checks=r'''
const assert=(v,m)=>{if(!v)throw Error(m);};
function visibleText(root){
 const walker=document.createTreeWalker(root,NodeFilter.SHOW_TEXT);let text='',node;
 while(node=walker.nextNode()){
  let hidden=false;
  for(let p=node.parentElement;p&&root.contains(p);p=p.parentElement){
   if(p.hidden){hidden=true;break;}
   if(p.tagName==='DETAILS'&&!p.open&&!p.querySelector(':scope > summary')?.contains(node)){hidden=true;break;}
  }
  if(!hidden)text+=node.textContent+' ';
 }
 return text;
}
try{
 S.project='Lumen';S.projectInfo={repositories:[{id:'web-app',name:'Lumen'},{id:'worker',name:'Worker'}]};S.branch='dev';S.maps={};
 const warnings=[{repository:'web-app',code:'collection_limited',part:'merged_prs'},{repository:'web-app',code:'collection_limited',part:'pr_files'},{repository:'worker',code:'collection_limited',part:'issues'},{repository:'web-app',code:'collection_failed'}];
 const input=JSON.stringify(warnings),changes={entries:[]};S.changes=changes;S.chi=3;const settings=JSON.stringify(S.settings);
 for(const lang of ['ko','en']){
  S.lang=lang;S.briefings={dev:{[lang]:{state:'not_analyzed',warnings,result:null}}};
  const pane=$('insp');pane.innerHTML=(b=>b.head+b.cards+`<details><summary>${tr('자세한 목록')}</summary>${b.detail}</details>`)(briefingPanel());let text=visibleText(pane);
  assert(!text.includes('web-app'),'Internal repository IDs must not be displayed');
  const limit=tr('일부 파일이나 PR이나 이슈가 빠졌을 수 있다.');assert(text.split(limit).length-1===1,'One limit warning per cause, naming every connection, not per connection or collection part');
  assert(text.includes('Lumen')&&text.includes('Worker'),'Connection display names must remain distinct');
  assert(tr('코드를 읽지 못했다. 새로고침하면 다시 읽는다.').split(/(?<=[.!?])\s+/).every(part=>text.includes(part)),'An actionable collection failure remains visible (bold first sentence, then the next step)');
  const rule=tr('같은 문제를 해결한 PR끼리 설명을 묶는다.');
  assert(!text.includes(rule),'Method explanation should be collapsed');
  assert(!pane.textContent.includes(rule),'Repeated method explanations are removed, not moved into another fold');
  assert(JSON.stringify(warnings)===input,'Presentation does not modify evidence warnings');
  const value={text:'Fictional saved explanation',unknown:false,evidence:[{quote:'Exact fictional evidence',source:'PR #42',url:'https://example.invalid/pull/42'}]};
  const card={title:'Fictional change',merge:'merged',prs:[{repository:'worker',number:42,url:'https://example.invalid/pull/42',branch:'feature/work',base:'main',issues:[]}],terms:[{term:'Collection',explanation:{text:'Fictional term',unknown:false,evidence:[{quote:'Independent fictional term evidence',source:'PR #42'}]}}]};
  for(const key of ['problem','why','before','after','resolution','impact','recovery','remaining'])card[key]=value;
  card.remaining={text:'Fictional unresolved fact',unknown:true,evidence:[]};
  S.briefings.dev[lang]={state:'saved',warnings,result:{cards:[card],pr_count:1,branch:'dev',input:{repositories:[{id:'worker',since:'2026-10-01T00:00:00Z',at:'2026-10-21T00:00:00Z',refs:{dev:'feature/work'},commits:{from:'aaaa1111',to:'bbbb2222'}}]},unknown:[]}};
  pane.innerHTML=(b=>b.head+b.cards+`<details><summary>${tr('자세한 목록')}</summary>${b.detail}</details>`)(briefingPanel());text=visibleText(pane);
  assert(text.includes(tr('미확인')+' 1'),'Unknown claims retain a visible count');
  const extra=pane.querySelector('.change-details');assert(extra&&!extra.open&&extra.textContent.includes('Fictional unresolved fact'),'Extra claims retained behind one disclosure');
  assert(!pane.querySelector('details details'),'No nested disclosures');assert(pane.textContent.includes('Independent fictional term evidence'),'Term evidence retained in the single detail area');
  assert(pane.querySelector('.section-heading .heading-actions #requestBriefing'),'Primary action stays beside the heading');
  assert(pane.querySelectorAll('.period-row time').length===2,'Period is a labeled range rather than paragraphs');
  assert([...pane.querySelectorAll('.metadata')].some(m=>m.textContent.includes(tr('전체 대상 브랜치'))),'Collection scope remains available without method prose');
  assert(!text.includes('aaaa1111'),'Comparison provenance is collapsed');
  const coverage=[...pane.querySelectorAll('details')].find(d=>d.textContent.includes('aaaa1111'));assert(coverage&&!coverage.open,'Provenance remains available');coverage.querySelector('summary').click();assert(visibleText(pane).includes('aaaa1111'),'Provenance can be opened');
  assert(pane.querySelector('[data-url="https://example.invalid/pull/42"]'),'Original PR action retained');
  const ev=[...pane.querySelectorAll('details')].find(d=>d.textContent.includes('Exact fictional evidence'));assert(ev,'Exact evidence retained');ev.open=true;assert(visibleText(pane).includes('Exact fictional evidence'),'One disclosure reveals exact evidence');assert(!ev.querySelector('details'),'No second evidence disclosure');

  S.agentPurpose='setup';S.agentPrompt='LONG SYNTHETIC MCP CONFIGURATION';renderAgentPrompt();
  assert(!visibleText(pane).includes(S.agentPrompt),'Setup instructions are collapsed until requested');assert($('cpAgent')&&!$('cpAgent').disabled,'Copy stays available');assert($('openConnectionDiagnostic'),'Diagnostics stays available');
  S.agentPurpose='analysis';S.analysisRequest={state:'prepared'};renderAgentPrompt();
  text=visibleText(pane);const visibleButtons=()=>[...pane.querySelectorAll('button')].filter(b=>b.checkVisibility());
  assert(visibleButtons().filter(b=>b.classList.contains('primary')).map(b=>b.id).join()==='cpAgent'&&text.includes(tr('AI에 보낼 글 복사')),'One primary copy action');
  assert(!text.includes(tr('복사됨'))&&text.includes(tr('준비한 글을 AI 채팅에 붙여 넣으면 분석을 맡길 수 있다.')),'No copy is claimed before one happened');
  assert(!pane.querySelector('.request-steps')&&!/[123]\. /.test(text),'No numbered step cards');
  assert(!visibleButtons().some(b=>b.dataset.analysisTask),'Other analyses are collapsed after a request is prepared');
  assert(visibleButtons().includes($('checkAnalysisResults'))&&!$('checkAnalysisResults').classList.contains('primary'),'Result refresh is visible and secondary before copying');
  assert(!text.includes(tr('「결과 확인」은 저장한 분석 결과만 읽는다.')),'Repeated policy text is collapsed');assert(!pane.querySelector('details details'),'Analysis help does not nest disclosures');
  S.analysisRequest.copied=true;renderAgentPrompt();text=visibleText(pane);assert(text.includes(tr('복사했다. AI 채팅에 붙여 넣으면 분석을 맡길 수 있다.'))&&!/분석 중|Analyzing/.test(text),'After copy it asks to paste and return without claiming the AI runs');
  S.analysisRequest.state='saved';renderAgentPrompt();assert(visibleButtons().filter(b=>b.classList.contains('primary')).map(b=>b.id).join()==='viewAnalysisResults'&&$('cpAgent')&&!$('cpAgent').classList.contains('primary'),'Saved results become the primary action; copy stays secondary');
  S.analysisRequest={state:'error',error:'synthetic read failure',handoff:'SYNTHETIC RAW REQUEST'};renderAgentPrompt();
  assert(visibleButtons().filter(b=>b.classList.contains('primary')).map(b=>b.id).join()==='checkAnalysisResults'&&$('checkAnalysisResults').onclick===checkAnalysisResults,'A failed read has one primary retry that only reads results');
  assert(!visibleButtons().some(b=>b.dataset.analysisTask)&&!visibleText(pane).includes('SYNTHETIC RAW REQUEST')&&![...pane.querySelectorAll('details:not(#chatRequest)')].some(d=>d.open),'Raw request and other analyses stay collapsed on error');
  assert($('cpAgent')&&!$('cpAgent').classList.contains('primary')&&pane.querySelectorAll('#checkAnalysisResults').length===1,'Copy stays secondary and IDs are unique');
  S.analysisRequest=null;renderAgentPrompt();$('chatRequest').open=true;assert(visibleButtons().some(b=>b.dataset.analysisTask==='analysis_plan'&&b.classList.contains('primary')),'Without a request, the primary action and copy flow are visible');
  renderSettings();assert(document.getElementById($('settings-dialog').getAttribute('aria-labelledby')),'Settings dialog keeps an accessible title');assert(!visibleText($('settings-dialog')).includes(tr('각 레포의 Git 작성자 이메일로 커밋을 찾습니다.')),'Settings implementation detail is collapsed');assert($('sinceTime')&&$('saveSt'),'Comparison settings remain editable');
  editProject(true);assert(!visibleText($('project-dialog')).includes(tr('한 서비스에 화면, 서버, 작업 프로그램을 함께 연결할 수 있다.')),'Repeated project tutorial is collapsed');assert($('saveProject')&&$('addRepository'),'Registration actions remain available');$('project-dialog').close();
  S.agentPurpose='connection';S.connectionDiagnostic={feature:'detail',challenge:'synthetic',fresh_server:{state:'ready'},registration:{state:'not_inspected'},connection:{state:'not_verified'},app:{app_version:'test',python:'/synthetic/python3',server:'/synthetic/mcp_server.py'},handoff:'Synthetic repair'};
  renderConnectionDiagnostic();text=visibleText(pane);assert(!text.includes('/synthetic/mcp_server.py'),'Diagnostic paths are collapsed');assert(text.includes(connectionMessage('not_verified')),'Actual connection is not falsely verified');assert($('copyConnectionRequest')&&$('checkCurrentConnection'),'Recovery actions stay visible');
  S.connectionDiagnostic.fresh_server.state='missing_runtime';renderConnectionDiagnostic();assert(visibleText(pane).includes(connectionMessage('missing_runtime')),'A broken app runtime remains visible');assert(!$('copyConnectionRequest'),'Broken runtime is not offered as a repair target');
 }
 assert(S.changes===changes&&S.chi===3&&JSON.stringify(S.settings)===settings,'Presentation keeps change history, selected comparison and settings');
 document.body.dataset.clarity='passed';
}catch(error){document.body.dataset.clarity='failed';const pre=document.createElement('pre');pre.textContent=error.stack;document.body.append(pre);}
'''
  with tempfile.TemporaryDirectory() as tmp:
   page=re.sub(r'<script>.*?</script>',lambda m:'<script>'+bootstrap+script+checks+'</script>',source,count=1,flags=re.S)
   page=re.sub(r'<script src="[^\"]+"></script>','',page);target=Path(tmp)/'clarity.html';target.write_text(page)
   syntax=subprocess.run(['/opt/homebrew/bin/node','--check'],input=bootstrap+script+checks,capture_output=True,text=True);self.assertEqual(syntax.returncode,0,syntax.stderr)
   result=dump_dom(target.as_uri(),tmp+'/chrome',budget=3000)
   self.assertTrue('data-clarity="passed"' in result.stdout,str(re.findall(r'<pre>(.*?)</pre>',result.stdout,re.S))[-1800:])

class NativeLayout(unittest.TestCase):
 def test_inspector_stays_beside_the_map_in_webkit_after_its_content_changes(self):
  # Chrome re-matches main:has(#insp…) but WebKit (the macOS app) kept the stale one-column layout.
  import shutil,sys
  if sys.platform!='darwin' or not shutil.which('swiftc'):self.skipTest('macOS WebKit and swiftc are required')
  root=Path(__file__).resolve().parents[1]
  with tempfile.TemporaryDirectory() as tmp:
   tmp=Path(tmp);page=tmp/'page.html'
   links=''.join(f'<link rel="stylesheet" href="{(root/"ui"/n).as_uri()}">' for n in ('tokens.css','app.css'))
   page.write_text(f'<!doctype html><meta charset="utf-8">{links}<body><main><div id="map-area"><div id="map"></div></div><div id="insp"></div></main>')
   probe=compiled_probe('webkit_layout_probe.swift')
   rows=[json.loads(line) for line in subprocess.run([str(probe),str(page)],check=True,capture_output=True,text=True,timeout=60).stdout.split()]
  empty,content,hint,empty2,content2=rows
  for row in (content,content2):
   self.assertEqual(row['insp_y'],0,row);self.assertGreater(row['insp_x'],0,row);self.assertEqual(row['map_w']+row['insp_w'],1446,row)
  self.assertEqual(hint['insp_y'],0,hint);self.assertLess(hint['insp_w'],content['insp_w'],hint)
  for row in (empty,empty2):self.assertEqual((row['map_w'],row['insp_w']),(1446,0),row)

 def test_two_screen_columns_fit_beside_an_open_inspector_at_the_minimum_window(self):
  # The app window is never narrower than 960 (src-tauri/tauri.conf.json). With a screen selected, the map keeps
  # two whole columns beside the inspector; more columns scroll sideways and the map names them (syncMapMore).
  import shutil,sys
  if sys.platform!='darwin' or not shutil.which('swiftc'):self.skipTest('macOS WebKit and swiftc are required')
  root=Path(__file__).resolve().parents[1]
  with tempfile.TemporaryDirectory() as tmp:
   tmp=Path(tmp);page=tmp/'page.html'
   links=''.join(f'<link rel="stylesheet" href="{(root/"ui"/n).as_uri()}">' for n in ('tokens.css','app.css'))
   col='<div class="col"><h3>/@shop</h3><div class="card"><div class="nm">로그인</div></div></div>'
   page.write_text(f'<!doctype html><meta charset="utf-8">{links}<body><main><div id="map-area"><div class="seg light" id="subview"><button>기능 묶음</button></div><div id="map"><div class="cols">{col*2}</div></div></div><div id="insp"></div></main>')
   rows=[json.loads(line) for line in subprocess.run([str(compiled_probe('webkit_layout_probe.swift')),str(page),'960'],check=True,capture_output=True,text=True,timeout=60).stdout.split()]
  for row in (rows[1],rows[4]):
   self.assertEqual(row['insp_y'],0,row);self.assertGreater(row['map_y'],0,row)
   self.assertLessEqual(row['map_sw'],row['map_cw'],row)

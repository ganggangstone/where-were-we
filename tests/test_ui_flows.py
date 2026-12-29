"""User flows in the real UI with fictional bundles in headless Chrome. Native calls are faked; no AI or backend runs."""
import json,re,subprocess,tempfile,unittest
import support  # blocks real AI CLIs; drops an inherited WHERE_WERE_WE_SETTINGS
from pathlib import Path

from support import CHROME,ROOT,dump_dom,inline_assets
# Two fictional projects. First has web+api code with an arbitrary compared ref; Second has one code and no compared version.
BOOTSTRAP=r'''
window.calls=[];window.errors=[];
try{Object.defineProperty(navigator,'clipboard',{value:{writeText:async t=>{window.copied=t;}}});}catch{}
window.addEventListener('error',e=>window.errors.push(String(e.message)));
window.requestAnimationFrame=()=>0;
try{localStorage.setItem('where-were-we.release-auto','false');localStorage.setItem('where-were-we.language',new URLSearchParams(location.search).get('lang')||'ko');}catch{}
function fakeMap(prefix,commit,withNew){
 const route={file:'api/app/items.py',function:'save_item',method:'POST',path:'/items',line:3,tables:['api::items'],externals:[],mounted:true,inputs:[],services:[],tests:['api/tests/test_items.py'],repository:'api',source_file:'app/items.py'};
 const screen=(path,heading)=>({path,heading,file:'web/src/'+heading+'.tsx',line:1,redirect:false,repository:'web',source_path:path.split('::')[1],
  actions:[{kind:'api',label:'Save',api_functions:['saveItem'],file:'web/src/'+heading+'.tsx',line:4,calls:[]}],api_functions:[{name:'saveItem',file:'web/src/api.ts'}]});
 const screens=[screen('web::/items',prefix+' list'),...(withNew?[screen('web::/items/new',prefix+' new')]:[])];
 return {repo:'/fictional',ref:'HEAD',commit,multi_repo:true,repositories:[{id:'web',path:'/fictional/web'},{id:'api',path:'/fictional/api'}],screens,
  api_functions:[{name:'saveItem',file:'web/src/api.ts',calls:[{method:'POST',path:'/items',line:2,backend:[{file:route.file,line:route.line}]}]}],
  backend_routes:[route],backend_routes_without_screen:[],unresolved_calls:[],models:{'api/app/models.py':'api::items'},file_screens:{},
  connection_candidates:[{repository:'web',method:'GET',path:'/health',targets:[{repository:'api'}]}]};
}
function fakeBundle(name){
 const two=name==='First';
 const repos=two?[{id:'web',name:'Web screens',refs:{dev:'HEAD',main:'v1.0'},collected:true,commits:{dev:'aaaaaaaa1111',main:'bbbbbbbb2222'},last_success:'2026-10-01T00:00:00Z',api_targets:[],layout:{}},
   {id:'api',name:'API server',refs:{dev:'HEAD',main:'v1.0'},collected:true,commits:{dev:'cccccccc3333',main:'dddddddd4444'},last_success:'2026-10-01T00:00:00Z',api_targets:[],layout:{}}]
  :[{id:'web',name:'Second web',refs:{dev:'origin/release',main:null},collected:true,commits:{dev:'eeeeeeee5555'},api_targets:[],layout:{}}];
 const system={written:'fictional',checked:'aaaaaaaa',nodes:[{id:'api::worker',name:name+' Worker',what:'Processes items',kind:'program',uses:[],ev:[],unknown:[],code:['api']}],externals:[],links:[],others:[],unknown:[]};
 const details={groups:null,flows:{routes:{}},system,'system.ai':null,jobs:{nodes:{}}};
 return {project:{name,repositories:repos,shared_data:[],selected:''},dev:fakeMap(name,'aaaaaaaa1111',true),main:two?fakeMap(name,'bbbbbbbb2222',false):null,
  status:{open_prs:[{number:42,title:'Item form',url:'https://example.invalid/pull/42',screens:['web::/items'],files:['web/src/x.tsx'],repository:'web',updated_at:'2026-10-01T00:00:00Z'}],merged_prs:[],branches:[],worktrees:[],issues:[]},
  groups:null,flows:{routes:{}},system,jobs:{nodes:{}},changes:{last_refresh:'2026-10-01T00:00:00Z',entries:[]},briefings:{},branch_details:{dev:details,main:details}};
}
window.__TAURI__={core:{invoke:async(command,args)=>{
 window.calls.push({command,args});
 if(command==='analysis_request' && window.holdAnalysis)await window.holdAnalysis;
 if(command==='refresh' && window.holdRefresh)await window.holdRefresh;
 if(command==='read_project' && window.holdRead && args.repository===window.holdRead.repository)await window.holdRead.promise;
 if(command==='refresh' && window.failRefresh)throw Error('web: FAILED: fictional collection error');
 if(command==='refresh')return window.refreshOutput || 'Fictional refresh';
 if(command==='setup_prompt' && window.holdSetup)await window.holdSetup;
 if(command==='setup_prompt')return 'Fictional setup '+args.lang;
 if(command==='connection_diagnose'){if(window.holdDiagnose)await window.holdDiagnose;return JSON.stringify({challenge:'challenge-'+(window.calls.filter(c=>c.command==='connection_diagnose').length),feature:args.feature,handoff:'Fictional repair '+args.lang,fresh_server:{state:'ready'},registration:{state:'not_inspected'},connection:{state:'not_verified'}});}
 if(command==='connection_status' && window.holdStatus)await window.holdStatus;
 if(command==='connection_status')return JSON.stringify(window.liveConnection||{state:'not_verified'});
 if(command==='save_project' && window.githubFail)throw Error(window.githubFail);
 if(command==='github_logins' && window.loginsFail)throw Error(window.loginsFail);
 if(command==='read_settings' && new URLSearchParams(location.search).get('settingsFail'))throw Error('fictional settings read failure');
 if(command==='save_project'){if(window.failSave)throw Error('fictional save failure');(window.savedProjects??=[]).push(args.project);return args.configuration;}
 if(command==='list_projects' && new URLSearchParams(location.search).get('listFail'))throw Error('fictional list failure');
 if(command==='list_projects')return new URLSearchParams(location.search).get('empty')?(window.savedProjects||[]):['First','Second',...(window.extraProjects||[])];
 if(command==='read_project' && window.failRead)throw Error('fictional read failure');
 if(command==='read_configuration'){if(window.failConfig)throw Error('fictional configuration failure');return JSON.stringify({version:1,repositories:fakeBundle(args.project).project.repositories.map(r=>({id:r.id,name:r.name,path:'/fictional/wrong/'+r.id,refs:r.refs,layout:{},api_targets:[]})),shared_data:[]});}
 if(command==='read_project'){const b=window.configuredBundle?.project.name===args.project?structuredClone(window.configuredBundle):fakeBundle(args.project);if(window.noMap){b.dev=null;b.main=null;}if(window.mutateBundle)window.mutateBundle(b);return JSON.stringify(b);}
 if(command==='read_settings')return JSON.stringify({open_refresh:false,since:'last_refresh',since_time:''});
 if(command==='app_version')return '0.0.0';
 if(command==='save_settings')return args.json;
 if(command==='app_update_status')return null;
 if(command==='control_poll')return null;
 if(command==='control_focus')return null;
 if(command==='analysis_run_status' && args.view==='units' && window.unitBoard)return JSON.stringify(window.unitBoard);
 if(command==='analysis_run_status')return JSON.stringify(window.runningAnalysis || null);
 if(command==='analysis_providers' && window.holdProviders)await window.holdProviders;
 if(command==='analysis_providers' && window.appAnalysisFixture)return JSON.stringify({providers:[{id:'claude',available:true,authenticated:true,account:{email:'fictional@example.invalid'}}]});
 if(command==='analysis_run_start' && window.appAnalysisFixture)return window.completeAppAnalysis ? JSON.stringify({...args.scope,id:'fixture-'+calls.length,state:'completed',completed_tasks:[{task:args.scope.intent.task}],tasks:[]}) : 'null';
 if(command==='analysis_plan'){if(window.holdPlan)await window.holdPlan;if(window.failPlan)throw Error('fictional plan failure');return JSON.stringify(window.planResult||{tasks:[],blocked:[],requirements:[],handoff:'',up_to_date:true});}
 if(['analysis_request','make_system','suggest_groups'].includes(command))return JSON.stringify({handoff:'Analyze '+args.repository,commit:'aaaaaaaa1111',record_arguments:{repository:args.repository},result_before:command==='analysis_request'?[{task:'analysis',before:null},{task:'system',before:null}]:[{task:'analysis',before:null}]});
 throw Error('Unexpected native action '+command);
}}};
'''
PRELUDE=r'''
window.flowCheck=(async()=>{
 const assert=(v,m)=>{if(!v)throw Error(m);};
 for(let i=0;i<100 && !window.appControlReady;i++)await new Promise(r=>setTimeout(r,20));
 const empty=new URLSearchParams(location.search).get('empty');
 assert(empty || S.project==='First','Fixture project loaded');
 const pane=()=>$('insp').innerText,main=()=>$('map').innerText;
 const wait=(ms=20)=>new Promise(r=>setTimeout(r,ms));
 const outside=el=>{const c=el.cloneNode(true);c.querySelectorAll('details').forEach(d=>d.remove());document.body.append(c);const t=c.innerText;c.remove();return t;};
'''
POSTLUDE=r'''
 assert(!window.errors.length,'Uncaught errors: '+window.errors.join(' | '));
 document.body.dataset.flow='passed';
})().catch(error=>{document.body.dataset.flow='failed';const pre=document.createElement('pre');pre.id='flow-error';pre.textContent=error.stack+' errors:'+window.errors.join(' | ');document.body.append(pre);});
'''

def page(checks,lang='ko',query=''):
    """Return the passed/failed marker and error text after the real index.html, connection.js and control.js run."""
    source=(ROOT/'ui/index.html').read_text()
    html=inline_assets(source.replace('<script>','<script>'+BOOTSTRAP,1))
    html=html.replace('</body>','<script>'+PRELUDE+checks+POSTLUDE+'</script></body>')
    with tempfile.TemporaryDirectory() as tmp:
        target=Path(tmp)/'flow.html';target.write_text(html)
        result=dump_dom(target.as_uri()+'?lang='+lang+query,tmp+'/chrome',budget=6000,window='1280,900',timeout=40)
    error=re.findall(r'<pre id="flow-error">(.*?)</pre>',result.stdout,re.S)
    return 'data-flow="passed"' in result.stdout,(error or [result.stdout[-1500:]])[-1][-2000:]

def assert_both_languages(test,checks,query=''):
    """Run the same checks in the ko and en UI, asserting each language as its own subtest."""
    for lang in ('ko','en'):
        with test.subTest(lang=lang):
            ok,error=page(checks,lang,query);test.assertTrue(ok,error)

# Saved AI results as the stored project reports them; analyzeAll() makes the next read_project return them.
ANALYZED=r"""
 const saved=(r,lang,over={})=>({version:'v1',commit:r.commits.dev,language:lang,stale:false,configuration:'c',...over});
 const analyzeAll=(lang=S.lang,over={},only=null,parts=['analysis','system'])=>{window.mutateBundle=b=>{for(const r of b.project.repositories){if(only&&!only.includes(r.id))continue;r.results={dev:Object.fromEntries(parts.map(k=>[k,saved(r,lang,over)])),main:{}};}};};
 const reads=()=>window.calls.filter(c=>c.command==='read_project').length;
 const analysisRail=()=>$('guide').querySelector('.guide-rail li:nth-child(4) .chip.ok');
 const awaitRequest=()=>{G.copied=true;G.await={lang:S.lang,base:S.project,project:S.project,branch:S.branch};};
 const finishReading=async()=>{await guideReadSaved(true);for(let i=0;i<50 && G.reading;i++)await wait();await wait(20);};
 const openAnalysisStep=async()=>{await loadProject('First');$('guideOpen').click();G.step=3;renderGuide();};
"""

ESCAPE_DRIVER=r'''
import {spawn} from 'node:child_process';import fs from 'node:fs';import os from 'node:os';import path from 'node:path';
const dir=fs.mkdtempSync(path.join(os.tmpdir(),'ww-escape-'));
const chrome=spawn('CHROME',['--headless','--disable-gpu','--no-first-run','--disable-background-networking','--remote-debugging-port=0','--user-data-dir='+dir,'PAGE?empty=1']);
const delay=ms=>new Promise(r=>setTimeout(r,ms));let ws;
try{
 for(let i=0;i<200&&!fs.existsSync(dir+'/DevToolsActivePort');i++)await delay(50);
 const port=fs.readFileSync(dir+'/DevToolsActivePort','utf8').split('\n')[0];
 const tabs=await(await fetch('http://localhost:'+port+'/json')).json();
 ws=new WebSocket(tabs.find(t=>t.type==='page').webSocketDebuggerUrl);await new Promise(r=>ws.onopen=r);
 let seq=0;const jobs=new Map();ws.onmessage=e=>{const m=JSON.parse(e.data);if(m.id){jobs.get(m.id)?.(m);jobs.delete(m.id);}};
 const call=(method,params={})=>new Promise(r=>{const id=++seq;jobs.set(id,r);ws.send(JSON.stringify({id,method,params}));});
 const run=async expression=>{const r=await call('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});if(r.result.exceptionDetails)throw Error(JSON.stringify(r.result.exceptionDetails));return r.result.result.value;};
 const escape=async()=>{await call('Input.dispatchKeyEvent',{type:'keyDown',key:'Escape',code:'Escape',windowsVirtualKeyCode:27});await call('Input.dispatchKeyEvent',{type:'keyUp',key:'Escape',code:'Escape',windowsVirtualKeyCode:27});await delay(100);};
 const state=()=>run('({guide:$("guide").open,project:$("project-dialog").open,marker:guideMarker(),step:G.step})');
 await run('(async()=>{while(!window.appControlReady)await new Promise(r=>setTimeout(r,20));guideStep(2);$("guideCreate").click();$("projectName").focus();})()');
 await escape();const editor=await state();
 await run('(()=>{const s=document.createElement("input");s.id="probeInput";$("guide").querySelector(".guide-step").append(s);s.focus();})()');
 await escape();const input=await state();
 await run('$("guideTitle").focus()');await escape();const guide=await state();
 console.log(JSON.stringify({editor,input,guide}));
}finally{ws?.close();chrome.kill();}
'''

class Guide(unittest.TestCase):
    """The full-window first-run guide driven through its real buttons."""
    def setUp(self):
        if not CHROME.exists():self.skipTest('Chrome is required')
    def check(self,checks,query=''):assert_both_languages(self,checks,query)

    def test_agent_registration_keeps_guide_and_shows_each_code_without_claiming_empty_map_ready(self):
        self.check(r"""
 $('guideNext').click();
 const configuration={repositories:[{id:'web',name:'Lumen Web',path:'/fictional/web',refs:{dev:'HEAD',main:null},layout:{},api_targets:[]},{id:'api',name:'Lumen API',path:'/fictional/api',refs:{dev:'HEAD',main:null},layout:{},api_targets:[]}],shared_data:[]};
 window.configuredBundle=fakeBundle('Lumen');window.configuredBundle.project.repositories=configuration.repositories.map(r=>({...r,collected:false,commits:{}}));
 window.configuredBundle.dev={...fakeMap('Lumen','',false),screens:[],backend_routes:[]};window.configuredBundle.main=null;
 const result=await applyAppCommand({action:'configure',arguments:{project:'Lumen',configuration}});await wait();
 assert(result.ok && $('guide').open && G.step===1,'Confirmed agent registration leaves guide available');
 assert(!window.calls.some(c=>c.command==='refresh'),'Existing local configure does not implicitly move the baseline');
 $('guideLater').click();
 assert($('guideProjectState').textContent.includes('Lumen') && $('guide').textContent.includes('Lumen Web') && $('guide').textContent.includes('Lumen API'),'Shows the service and both saved code connections');
 $('guideNext').click();assert(!$('guideFinish') && $('guideRefresh'),'An empty composed map is not reported ready');
""",query='&empty=1')

    def test_empty_workspace_offers_agent_handoff_after_guide_is_closed(self):
        self.check(r"""
 $('guideSkip').click();assert($('startWithAI') && $('startProject'),'Both methods remain reachable');
 $('startWithAI').click();assert($('guide').open && $('guideCopySetup') && !$('project-dialog').open,'Default path goes straight to the AI request');
""",query='&empty=1')

    def test_agent_reconfiguring_another_saved_service_does_not_refresh_its_existing_code(self):
        self.check(r"""
 const bundle=fakeBundle('Second');bundle.project.repositories[0].url='https://github.com/example/lumen-web.git';
 bundle.project.repositories[0].collected=true;window.configuredBundle=bundle;
 const configuration={repositories:structuredClone(bundle.project.repositories),shared_data:[]};
 assert(S.project==='First','A different service is selected');
 const result=await applyAppCommand({action:'configure',arguments:{project:'Second',configuration}});await wait();
 assert(result.ok && S.project==='Second','Existing target service was configured');
 assert(!window.calls.some(c=>c.command==='refresh'),'Saving existing code must not move its comparison baseline');
""")

    def test_first_action_hands_service_connection_to_agent_before_manual_project_setup(self):
        self.check(r"""
 $('guideNext').click();
 assert($('guideCopySetup'),'First action copies the service connection request');
 assert(!$('projectName') && !$('guideProjectState'),'No project form or project checkpoint before agent handoff');
 assert($('guideCreate') && !$('guideCreate').classList.contains('primary'),'Manual setup is secondary');
 $('guideCopySetup').click();await wait();
 assert(window.calls.some(c=>c.command==='setup_prompt' && c.args.onboarding===true),'Use the onboarding-specific request');
 assert(!window.calls.some(c=>['save_project','refresh'].includes(c.command)),'Copy does not register or collect code');
 $('guideLater').click();
 assert($('guideProjectState') && !$('guideCopySetup'),'Check connected service after handoff');
""",query='&empty=1')

    def test_new_install_opens_the_guide_and_skip_is_remembered_and_reopenable(self):
        self.check(r"""
 const g=$('guide');assert(g.open,'A new install with no projects opens the guide');
 assert(g.querySelector('[aria-current="step"]').textContent.includes(tr('시작')),'Current step is announced');
 assert(document.activeElement===$('guideTitle'),'Focus moves into the guide');
 $('q').focus();assert(document.activeElement!==$('q'),'Workspace behind the guide is not reachable');
 $('guideNext').click();assert(g.querySelector('[aria-current=step]')===g.querySelector('.guide-rail li:nth-child(2)'),'Visible progress');
 $('guideBack').click();assert(document.activeElement===$('guideTitle') && g.querySelector('[aria-current=step]')===g.querySelector('.guide-rail li'),'Back returns and keeps focus');
 $('guideSkip').click();assert(!g.open && guideMarker()==='skipped','Skip closes and is remembered');
 assert(localStorage.getItem('where-were-we.onboarding')==='skipped','Marker is stored per install');
 $('guideOpen').click();assert(g.open && G.step===0,'Menu reopens the guide');
 closeGuide('done');assert(guideMarker()==='done','Completion is recorded');
 assert(!window.calls.some(c=>['refresh','save_project'].includes(c.command)),'Opening and closing changes nothing');
""",query='&empty=1')

    def test_existing_users_keep_their_workspace_and_reopening_changes_nothing(self):
        self.check(r"""
 assert(!$('guide').open,'Existing projects do not open the guide');
 $('view').querySelector('[data-v=sys]').click();const before=JSON.stringify([S.project,S.repository,S.view,S.branch,S.chi,S.settings]),calls=window.calls.length;
 $('guideOpen').click();assert($('guide').open,'Menu opens the guide');
 assert($('guideProjectState')===null && G.step===0,'Starts at the first step');
 $('guideNext').click();$('guideLater').click();assert($('guideProjectState').textContent.includes('First'),'Shows the current project as saved');
 $('guideNext').click();
 assert($('guideMapState').textContent.includes(tr('기본 지도를 만들었다. 첫 AI 분석은 아직 없다.')),'Existing basic map is ready but not analyzed');
 $('guideSkip').click();await wait();
 assert(JSON.stringify([S.project,S.repository,S.view,S.branch,S.chi,S.settings])===before,'Project, code, view, history and settings are preserved');
 assert(!window.calls.slice(calls).some(c=>['refresh','read_project','save_project','analysis_request'].includes(c.command)),'No implicit refresh or reload');
 assert(document.activeElement===$('menuButton'),'Focus returns to the menu');
""")

    def test_project_step_reports_cancel_failure_and_multi_code_success_honestly(self):
        self.check(r"""
 $('guideNext').click();$('guideLater').click();$('guideCreate').click();const d=$('project-dialog');assert(d.open && $('guide').open,'Existing editor opens above the guide');
 d.close();await wait();assert($('guide').open && $('guideProjectState').textContent.includes(tr('아직 연결한 서비스가 없다. AI 채팅에서 연결을 마치면 여기에 지도가 나온다.')),'Cancel leaves no saved project and keeps the guide');
 $('guideCreate').click();$('projectName').value='Lumen';$('addRepository').click();
 const paths=[...d.querySelectorAll('[data-field="path"]')];assert(paths.length===2,'Two code rows');paths[0].value='/fictional/web';paths[1].value='/fictional/api';
 window.failSave=true;$('saveProject').click();await wait(60);
 assert(d.open && $('projectError').textContent && !S.project,'A failed save stays open with its error');
 d.close();await wait();assert(!$('guide').querySelector('.guide-rail li:nth-child(3) .chip'),'Failed save is not marked done');
 window.failSave=false;$('guideCreate').click();$('projectName').value='Lumen';$('addRepository').click();
 [...d.querySelectorAll('[data-field="path"]')].forEach((input,i)=>input.value=['/fictional/web','/fictional/api'][i]);
 $('saveProject').click();for(let i=0;i<50 && S.project!=='Lumen';i++)await wait();await wait();
 const saved=window.calls.filter(c=>c.command==='save_project');assert(JSON.parse(saved.at(-1).args.configuration).repositories.length===2,'One project holds both code folders');
 assert(!d.open && $('guideProjectState').textContent.includes('Lumen'),'Saved project is reported');
 assert($('guide').querySelector('.guide-rail li:nth-child(3) .chip.ok'),'Rail marks the saved project');
 assert(!window.calls.some(c=>c.command==='refresh'),'Local folders are not collected without an explicit refresh');
""",query='&empty=1')

    def test_agent_step_is_verified_only_by_the_live_connection_and_keeps_its_challenge_across_languages(self):
        self.check(r"""
 $('guideNext').click();
 $('guideCopySetup').click();await wait();assert(window.copied==='Fictional setup '+S.lang,'Setup instructions follow the app language');
 assert($('guideCopyState').textContent,'Copy is acknowledged');
 assert(!$('guide').querySelector('.guide-rail li:nth-child(2) .chip'),'Copying does not verify the agent');
 $('guideDiagnose').click();await wait(60);
 assert($('guideConnection').textContent.includes(connectionMessage('not_verified')),'A fresh diagnostic is not verified');
 assert(!$('guideLater').className.includes('primary') && $('guideLater').className.includes('quiet'),'Next is not highlighted before verification');
 assert($('guide').querySelectorAll('.guide-step .btn.primary').length===1 && $('guide-copyConnectionRequest').classList.contains('primary'),'One main action: copy the repair request first');
 assert(!$('guideConnection').querySelector('h2') && $('guide-copyConnectionRequest') && $('guide-runConnectionDiagnostic'),'No nested title; repair and rerun stay available');
 const challenge=G.connection.challenge;assert(challenge,'Diagnostic prepared a challenge');
 assert(!S.agentPrompt && $('insp').textContent.indexOf(tr('연결 진단'))<0,'The inspector is not taken over');
 const other=S.lang==='ko'?'en':'ko';$('guide').querySelector(`[data-guide-lang="${other}"]`).click();await wait();
 assert(S.lang===other && G.connection.challenge===challenge && $('guideCopyState').textContent,'Language change keeps the prepared challenge and copy state');
 $('guideCopySetup').click();await wait();assert(window.copied==='Fictional setup '+other,'Copy again uses the new language');
 window.liveConnection={state:'verified'};$('guide-checkCurrentConnection').click();await wait(60);
 assert($('guideConnection').textContent.includes(connectionMessage('verified')),'Live confirmation is shown');
 assert($('guide').querySelector('.guide-rail li:nth-child(2) .chip.ok') && $('guideLater').className.includes('primary'),'Only the live state marks the agent');
 assert(!$('guideConnection').querySelector('[id$="backToMap"]'),'Inspector-only controls stay out of the guide');
""",query='&empty=1')

    def test_late_diagnostic_after_skip_does_not_reopen_or_overwrite(self):
        self.check(r"""
 let release;window.holdDiagnose=new Promise(r=>release=r);
 $('guideNext').click();$('guideDiagnose').click();await wait();
 const inspector=$('insp').innerHTML;$('guideSkip').click();release();await wait(60);
 assert(!$('guide').open && $('insp').innerHTML===inspector && !S.agentPrompt,'A late result is dropped');
""",query='&empty=1')

    def test_first_map_needs_an_explicit_refresh_and_analysis_only_prepares(self):
        self.check(r"""
 window.noMap=true;await loadProject('First');$('guideOpen').click();G.step=3;renderGuide();
 assert($('guideMapState').textContent.includes(tr('아직 지도가 없다.')),'Missing map is reported');
 assert(!window.calls.some(c=>c.command==='refresh'),'No refresh before the user asks');
 window.noMap=false;$('guideRefresh').click();for(let i=0;i<50 && !$('guideFinish');i++)await wait();
 assert(window.calls.filter(c=>c.command==='refresh').length===1 && !$('guideRefresh') && $('guideAnalysis') && !$('guideFinish'),'One explicit refresh makes the basic map ready, not the first analysis');
 $('guideAnalysis').click();await wait();
 assert(!$('guide').open && !window.calls.some(c=>c.command==='analysis_request'),'Analysis opens the request panel without running');
 assert($('insp').textContent.includes(tr('분석하기')),'The existing analysis panel is shown');
""")

    def test_copy_step_discloses_ai_cost_before_copying(self):
        self.check(r"""
 $('guideNext').click();
 const step=$('guide').querySelector('.guide-step'),text=step.innerText;
 const cost=tr('분석은 확인한 뒤에 시작하며, 연결한 AI의 요금과 사용 한도를 따른다.'),button=tr('AI에 보낼 글 복사');
 assert(text.includes(cost),'Says the AI cost before copying');
 assert(text.indexOf(cost)<text.indexOf(button),'Cost is stated before the copy button');
 if(S.lang==='en')assert(!/[가-힣]/.test(text),'English step has no Korean: '+text);
 assert(!window.calls.some(c=>['refresh','analysis_plan','save_project'].includes(c.command)),'Reading the step runs nothing');
""",query='&empty=1')

    def test_last_stage_is_the_first_analysis_and_a_basic_map_alone_is_not_done(self):
        self.check(ANALYZED+r"""
 await openAnalysisStep();
 assert($('guideTitle').textContent===tr('첫 분석') && $('guide').querySelector('.guide-rail li:nth-child(4)').textContent.includes(tr('첫 분석')),'Last stage is the first analysis');
 assert(guideHasMap() && !$('guideFinish') && !analysisRail(),'A connected basic map is not a finished first run');
 assert($('guideMapState').textContent.includes(tr('기본 지도를 만들었다. 첫 AI 분석은 아직 없다.')),'Says the analysis is missing');
 assert(!$('guideReadNow') && $('guideAnalysis').classList.contains('primary') && $('guideRequest') && !$('guideRequest').classList.contains('primary'),'Before anything was copied the main action opens the analysis; the AI chat request is secondary and there is nothing to check yet');
 G.copied=true;renderGuide();
 assert($('guideReadNow') && !$('guideReadNow').classList.contains('primary') && $('guideAnalysis'),'After copying, results can be checked and the manual request stays reachable');
 const before=reads();analyzeAll();$('guideReadNow').click();for(let i=0;i<50 && !$('guideFinish');i++)await wait();
 assert(reads()===before+1 && $('guideFinish') && analysisRail(),'Saved current analysis for every code and no remaining plan finishes it');
 const asked=window.calls.filter(c=>c.command==='analysis_plan');
 assert(asked.length===1 && asked[0].args.project==='First' && asked[0].args.branch==='dev' && asked[0].args.lang===S.lang && !asked[0].args.repository,'The authoritative plan is read once for exactly this project, version and language');
 assert($('guide').querySelectorAll('li[data-guide-code]').length===2,'Each code is listed');
 if(S.lang==='en')assert(!/[가-힣]/.test($('guide').querySelector('.guide-step').innerText),'English step has no Korean');
 $('guideFinish').click();await wait();
 assert(!$('guide').open && S.view==='sys' && guideMarker()==='done','Result viewing opens the analyzed structure, not the basic map');
 assert(!window.calls.some(c=>['refresh','analysis_request','make_system'].includes(c.command)),'Viewing does not run anything');
""")

    def test_partial_stale_wrong_language_and_missing_system_never_look_complete(self):
        self.check(ANALYZED+r"""
 const other=S.lang==='ko'?'en':'ko',cases=[
  ['partial one code',()=>analyzeAll(S.lang,{},['web']),tr('일부 저장소의 분석만 저장했다.')],
  ['other language',()=>analyzeAll(other),tr('분석 결과를 다른 언어로 저장했다.')],
  ['stale',()=>analyzeAll(S.lang,{stale:true}),tr('이전 코드의 분석이다.')],
  ['old commit',()=>analyzeAll(S.lang,{commit:'ffffffff9999'}),tr('이전 코드의 분석이다.')],
  ['saved but plan unread',()=>analyzeAll(),tr('「결과 확인」에서 남은 분석을 볼 수 있다.')],
  ['empty commit',()=>analyzeAll(S.lang,{commit:''}),tr('이전 코드의 분석이다.')]];
 for(const [name,make,message] of cases){
  make();await openAnalysisStep();
  assert(!$('guideFinish') && !analysisRail(),name+': not finished');
  assert($('guideMapState').textContent.includes(message),name+': says why ('+$('guideMapState').textContent+')');
  assert($('guideAnalysis') && $('guideReadNow'),name+': recovery offered');
  if(S.lang==='en')assert(!/[가-힣]/.test($('guide').querySelector('.guide-step').innerText),name+': English');
  closeGuide();
 }
 window.mutateBundle=null;await loadProject('First');$('guideOpen').click();G.step=3;renderGuide();
 S.branch='main';renderGuide();assert(!$('guideFinish'),'Results saved for another version do not count');S.branch='dev';
""")

    def test_saved_results_are_read_when_the_app_regains_focus_only_while_awaiting_the_request(self):
        self.check(ANALYZED+r"""
 await openAnalysisStep();let n=reads();
 window.dispatchEvent(new Event('focus'));await wait(60);assert(reads()===n,'A guide that was never asked to wait reads nothing on focus');
 awaitRequest();analyzeAll();window.dispatchEvent(new Event('focus'));for(let i=0;i<50 && !$('guideFinish');i++)await wait();
 assert(reads()===n+1 && $('guideFinish'),'After the request was copied, focus reads the saved result');
 window.dispatchEvent(new Event('focus'));await wait(60);assert(reads()===n+1,'Nothing more is read once it is done');
 closeGuide();awaitRequest();window.mutateBundle=null;window.dispatchEvent(new Event('focus'));await wait(60);assert(reads()===n+1,'A closed guide reads nothing');
 const sent=window.calls.map(c=>c.command);
 assert(!sent.some(c=>['refresh','analysis_request','make_system','suggest_groups','briefing_request'].includes(c)),'Reading never starts a collection or analysis');
 assert(sent.filter(c=>c==='analysis_plan').length===1,'Only the one read-only plan check ran');
""")

    def test_reading_saved_results_never_overlaps_and_failures_are_shown_and_recoverable(self):
        self.check(ANALYZED+r"""
 await openAnalysisStep();awaitRequest();let release;window.holdRead={repository:'',promise:new Promise(r=>release=r)};const n=reads();
 for(let i=0;i<4;i++){window.dispatchEvent(new Event('focus'));guideReadSaved();}
 await wait(30);assert(reads()===n+1,'One read in flight; the rest are dropped');
 release();window.holdRead=null;await wait(60);
 window.failRead=true;window.dispatchEvent(new Event('focus'));await wait(60);
 assert($('guide').querySelector('.notice.fail') && !$('guideFinish') && !analysisRail(),'A failed read is shown, not treated as done');
 assert($('guide').querySelector('.notice.fail').textContent.includes(tr('저장한 결과를 읽지 못했다.')),'Says the read failed');
 window.failRead=false;analyzeAll();$('guideReadNow').click();for(let i=0;i<50 && !$('guideFinish');i++)await wait();
 assert($('guideFinish') && !$('guide').querySelector('.notice.fail'),'Reading again recovers');
""")

    def test_a_reopened_guide_can_read_again_once_the_previous_run_settles(self):
        self.check(ANALYZED+r"""
 await openAnalysisStep();awaitRequest();let release;window.holdRead={repository:'',promise:new Promise(r=>release=r)};
 window.dispatchEvent(new Event('focus'));await wait(30);closeGuide();openGuide();guideStep(3);
 assert($('guideReadNow').disabled,'The old read still holds the one-in-flight guard');
 release();window.holdRead=null;await wait(60);
 assert($('guide').open && G.step===3 && !$('guideReadNow').disabled,'Once the old read settles the reopened guide can read again');
 assert(!S.projectInfo.repositories[0].results,'The old read is still not applied');
""")

    def test_completion_needs_the_authoritative_plan_and_survives_no_failed_read(self):
        self.check(ANALYZED+r"""
 analyzeAll();await openAnalysisStep();awaitRequest();
 assert(!$('guideFinish') && !window.calls.some(c=>c.command==='analysis_plan'),'Saved results alone are not done, and opening the step asks nothing');
 window.planResult={tasks:[{repository:'web',task:'groups',target:'',commit:'aaaaaaaa1111'}],blocked:[],requirements:[],up_to_date:false};
 await finishReading();
 assert(!$('guideFinish') && !analysisRail() && $('guideMapState').textContent.includes(tr('첫 결과를 저장했다. 아직 남은 분석이 있다.')),'Remaining planned analysis is not complete');
 assert($('guide').querySelector('[data-plan]') && $('guideAnalysis'),'The remaining work is named and can be requested');
 window.planResult={tasks:[],blocked:[{repository:'api',task:'analysis',reason:'Refresh first'}],requirements:[],up_to_date:false};
 await finishReading();assert(!$('guideFinish'),'A blocked analysis is not complete');
 window.planResult=null;await finishReading();assert($('guideFinish') && analysisRail(),'No remaining and no blocked plan completes it');
 window.failRead=true;await finishReading();
 assert(!$('guideFinish') && !analysisRail() && $('guide').querySelector('.notice.fail'),'A failed current read withdraws completion');
 window.failRead=false;window.failPlan=true;await finishReading();
 assert(!$('guideFinish') && $('guide').querySelector('.notice.fail'),'A failed plan read is not completion');
 closeGuide();
""")

    def test_awaiting_is_bound_to_the_context_that_copied_the_request(self):
        self.check(ANALYZED+r"""
 await openAnalysisStep();awaitRequest();analyzeAll();let n=reads();
 const other=S.lang==='ko'?'en':'ko';setLanguage(other);window.dispatchEvent(new Event('focus'));await wait(60);
 assert(reads()===n,'A language change ends the wait');setLanguage(other==='ko'?'en':'ko');
 S.branch='main';window.dispatchEvent(new Event('focus'));await wait(60);assert(reads()===n,'Another version ends the wait');S.branch='dev';
 closeGuide();openGuide();G.step=3;renderGuide();window.dispatchEvent(new Event('focus'));await wait(60);assert(reads()===n,'Closing and reopening ends the wait');
 // a read still in flight when the guide closes or the language changes is dropped before it touches the app state
 awaitRequest();let release;window.holdRead={repository:'',promise:new Promise(r=>release=r)};
 window.dispatchEvent(new Event('focus'));await wait(30);closeGuide();release();window.holdRead=null;await wait(60);
 assert(!S.projectInfo.repositories[0].results,'A late read from a closed guide is not applied');
 openGuide();G.step=3;renderGuide();awaitRequest();window.holdRead={repository:'',promise:new Promise(r=>release=r)};
 window.dispatchEvent(new Event('focus'));await wait(30);setLanguage(S.lang==='ko'?'en':'ko');release();window.holdRead=null;await wait(60);
 assert(!S.projectInfo.repositories[0].results && !$('guide').querySelector('.notice.fail'),'A late read in another language is neither applied nor reported as a failure');
""")

    def test_copying_follows_the_request_to_the_first_analysis_without_clicking_through(self):
        self.check(ANALYZED+r"""
 $('guideNext').click();$('guideCopySetup').click();await wait();
 assert(G.step===1 && G.copied,'Copying alone stays on the copy step while no service exists');
 const configuration={repositories:[{id:'web',name:'Lumen Web',path:'/fictional/web',refs:{dev:'HEAD',main:null},layout:{},api_targets:[]}],shared_data:[]};
 window.configuredBundle=fakeBundle('Lumen');window.configuredBundle.project.repositories=configuration.repositories.map(r=>({...r,collected:true,commits:{dev:'aaaaaaaa1111'}}));
 const result=await applyAppCommand({action:'configure',arguments:{project:'Lumen',configuration}});await wait(60);
 assert(result.ok && G.step===3 && $('guideTitle').textContent===tr('첫 분석'),'The service the AI connected moves the guide to the first analysis by itself');
 assert($('guideMapState').textContent && !$('guideFinish'),'It waits for the saved analysis; a connection is not the result');
 guideStep(1);await wait();assert(G.step===1,'The user can still go back; it moves only once');
 guideStep(3);const reads0=reads();
 // the AI prepares the whole-project request, runs it, and the saved results arrive while the app is in the background
 await applyAppCommand({action:'prepare_analysis',arguments:{project:'Lumen',repository:'',branch:'dev',task:'all'}});
 analyzeAll();window.dispatchEvent(new Event('focus'));for(let i=0;i<60 && !$('guideFinish');i++)await wait();
 assert($('guideFinish') && reads()>reads0 && S.project==='Lumen','Returning to the app reads the saved analysis and the result becomes viewable');
 assert(!window.calls.some(c=>c.command==='refresh'),'Nothing was collected by the guide');
""",query='&empty=1')

    def test_result_view_opens_the_ai_proposal_and_the_manual_request_does_not_mark_the_guide_done(self):
        self.check(ANALYZED+r"""
 analyzeAll();const base=window.mutateBundle;
 window.mutateBundle=b=>{base(b);b.branch_details.dev['system.ai']={...b.system,source:'ai',nodes:b.system.nodes.map(n=>({...n,name:'Proposed Worker'}))};};
 await openAnalysisStep();await finishReading();$('guideFinish').click();await wait();
 assert(S.view==='sys' && S.showProposal && $('map').innerText.includes('Proposed Worker'),'The new AI structure is shown, not the older written one');
 openGuide();window.mutateBundle=null;await loadProject('First');G.step=3;renderGuide();localStorage.removeItem('where-were-we.onboarding');guideMemory=null;
 $('guideAnalysis').click();await wait();
 assert(!$('guide').open && guideMarker()===null,'Opening the manual request before any result does not record the guide as done');
""")

    def test_whole_project_decides_the_first_analysis_whatever_code_is_selected(self):
        self.check(ANALYZED+r"""
 analyzeAll(S.lang,{},['web']);await loadProject('First',false,'web');
 assert(S.repository==='web','One code is selected');$('guideOpen').click();G.step=3;renderGuide();awaitRequest();
 await finishReading();
 assert(S.repository==='web' && !$('guideFinish') && !analysisRail(),'The selected code being analyzed does not finish the project');
 const lines=[...$('guide').querySelectorAll('li[data-guide-code]')].map(li=>li.textContent);
 assert(lines.length===2 && lines.some(t=>t.includes('API server') && t.includes(tr('아직 분석 없음'))),'The unanalyzed code is named: '+lines.join(' / '));
 assert(window.calls.filter(c=>c.command==='analysis_plan').every(c=>!c.args.repository),'The plan is asked for the whole project');
 // an uncollected code also keeps the map from being ready, even while another code is selected
 const base=window.mutateBundle;window.mutateBundle=b=>{base(b);b.project.repositories[1].collected=false;b.project.repositories[1].commits={};};
 await finishReading();assert(!guideHasMap() && !$('guideFinish'),'An uncollected code is not hidden by the selection');
 analyzeAll();await finishReading();assert(S.repository==='web' && $('guideFinish') && analysisRail(),'All codes saved finishes it without changing the selection');
 // a code without the shown version is not eligible and cannot block it
 const all=window.mutateBundle;window.mutateBundle=b=>{all(b);const api=b.project.repositories[1];api.refs.dev=null;delete api.results;};
 await finishReading();assert($('guideFinish'),'A code that has no such version is skipped');
 closeGuide();
""")

    def test_reading_results_reports_the_actual_state_per_code_to_the_agent(self):
        self.check(ANALYZED+r"""
 const pin=(id,commit)=>({commit,configuration:'c'}),task=(repository,commit)=>({repository,task:'analysis',target:'',before:null,commit,configuration:'c'});
 const tasks=[task('web','aaaaaaaa1111'),task('api','cccccccc3333')],pins={web:pin('web','aaaaaaaa1111'),api:pin('api','cccccccc3333')};
 window.planResult={tasks,blocked:[],requirements:tasks,pins,up_to_date:false,handoff:'plan'};
 const prepared=await applyAppCommand({action:'prepare_analysis',arguments:{project:'First',repository:'',branch:'dev',task:'all'}});
 assert(prepared.output.prepared && !prepared.output.executed,'Preparing runs nothing');
 await wait();assert(window.calls.some(c=>c.command==='analysis_providers'),'A panel the AI opens also checks the Claude Code account');
 // only the web code is saved; the plan still lists the api code
 analyzeAll(S.lang,{},['web']);window.planResult={tasks:[tasks[1]],blocked:[],requirements:[],pins,up_to_date:false};
 const part=await applyAppCommand({action:'read_results',arguments:{}});
 assert(part.output.state==='partial' && part.output.scope.project==='First' && part.output.scope.repository==='' && part.output.scope.branch==='dev','Partial state and scope are returned');
 assert(part.output.codes.saved.join()==='web' && part.output.codes.waiting.join()==='api','Per-code saved and waiting are returned');
 assert(part.output.remaining.length===1 && part.output.remaining[0].repository==='api' && Array.isArray(part.output.blocked) && part.output.pins.web.commit==='aaaaaaaa1111','Remaining, blocked and pins are returned');
 window.planResult={tasks:[],blocked:[],requirements:[],pins,up_to_date:true};analyzeAll();
 const full=await applyAppCommand({action:'read_results',arguments:{}});
 assert(full.output.state==='saved' && full.output.codes.waiting.length===0 && full.output.codes.saved.length===2 && full.output.remaining.length===0,'Everything saved is reported as saved');
 window.failRead=true;let code=null;try{await applyAppCommand({action:'read_results',arguments:{}});}catch(e){code=e.code;}
 assert(code==='result_read_failed','A failed read is an error, not a saved state');window.failRead=false;
 S.analysisRequest=null;const none=await applyAppCommand({action:'read_results',arguments:{}});
 assert(none.output.state==='no_request' && none.output.scope.project==='First','Without a prepared request nothing is claimed');
""")

    def test_a_service_connected_only_on_its_main_version_is_awaited_on_that_version(self):
        self.check(ANALYZED+r"""
 $('guideNext').click();$('guideCopySetup').click();await wait();
 const repositories=[{id:'web',name:'Lumen Web',path:'/fictional/web',refs:{dev:null,main:'HEAD'},layout:{},api_targets:[]}];
 const bundle=fakeBundle('Lumen');bundle.project.repositories=repositories.map(r=>({...r,collected:true,commits:{main:'bbbbbbbb2222'}}));
 bundle.main=fakeMap('Lumen','bbbbbbbb2222',true);bundle.dev=null;window.configuredBundle=bundle;
 await applyAppCommand({action:'configure',arguments:{project:'Lumen',configuration:{repositories,shared_data:[]}}});await wait(60);
 assert(S.branch==='main' && G.step===3,'The guide follows the service to the version it was collected on');
 window.mutateBundle=b=>{for(const r of b.project.repositories)r.results={dev:{},main:{analysis:saved({...r,commits:{dev:r.commits.main}},S.lang),system:saved({...r,commits:{dev:r.commits.main}},S.lang)}};};
 const n=reads();window.dispatchEvent(new Event('focus'));for(let i=0;i<60 && !$('guideFinish');i++)await wait();
 assert(reads()>n && $('guideFinish'),'Saved results on that version are read without a manual click');
 S.branch='dev';n2=reads();window.dispatchEvent(new Event('focus'));await wait(60);
""".replace("S.branch='dev';n2=reads();window.dispatchEvent(new Event('focus'));await wait(60);\n","")+r"""
 closeGuide();
""",query='&empty=1')

    def test_a_finished_plan_is_not_reused_by_a_reopened_guide(self):
        self.check(ANALYZED+r"""
 analyzeAll();await openAnalysisStep();awaitRequest();await finishReading();
 assert($('guideFinish'),'Finished after reading');
 closeGuide();openGuide();G.step=3;renderGuide();
 assert(!$('guideFinish') && $('guideReadNow'),'A reopened guide must read the plan again before it can finish');
 window.failRead=true;awaitRequest();await finishReading();window.failRead=false;closeGuide();openGuide();G.step=3;renderGuide();
 assert(!$('guide').querySelector('.notice.fail'),'A new session does not inherit an old read failure');
""")

    def test_a_poll_runs_only_the_guarded_read(self):
        source=(ROOT/'ui/onboarding.js').read_text()
        self.assertEqual(source.count('setInterval('),1)
        self.assertIn('setInterval(guideReadSaved',source)
        self.assertNotIn('doRefresh',source[source.index('async function guideReadSaved'):source.index('function guideSync')])

    def test_blocked_storage_keeps_the_skip_for_the_session(self):
        self.check(r"""
 for(const store of ['localStorage','sessionStorage'])Object.defineProperty(window,store,{get(){throw Error('blocked');}});
 guideMemory=null;assert(guideMarker()===null,'Nothing stored yet');
 $('guideSkip').click();assert(!$('guide').open && guideMarker()==='skipped','Skip still holds without storage');
""",query='&empty=1')

    def test_finishing_reveals_the_analysis_and_agent_navigation_is_not_hidden_by_the_guide(self):
        self.check(ANALYZED+r"""
 analyzeAll();await openAnalysisStep();await finishReading();$('guideFinish').click();await wait();
 assert(!$('guide').open && S.view==='sys' && $('map').innerText.includes('First Worker'),'Opening the result shows the analyzed structure');
 $('guideOpen').click();const r=await applyAppCommand({action:'navigate',arguments:{project:'First',repository:'',branch:'dev',view:'sys'}});
 assert(!$('guide').open && S.view==='sys','Agent navigation closes the covering guide');
 assert(guideMarker()==='done','Agent navigation does not overwrite the recorded choice');
 $('guideOpen').click();localStorage.removeItem('where-were-we.onboarding');guideMemory=null;
 const target=controlTargets().find(t=>t.kind==='screen');
 await applyAppCommand({action:'select',arguments:{project:'First',repository:'',branch:'dev',revision:await controlRevision(),target:target.id}});
 assert(!$('guide').open && S.sel && guideMarker()===null,'Select closes the guide without marking it skipped or done');
 assert(S.view==='map' && S.sel===target.key,'Choosing a screen stays on the screen map with its requests');
 $('guideOpen').click();await applyAppCommand({action:'select',arguments:{project:'First',repository:'',branch:'dev',revision:'stale',target:target.id}}).catch(()=>{});
 assert($('guide').open,'A rejected select leaves the guide open');closeGuide();
""")

    def test_late_setup_prompt_and_duplicate_ids_do_not_leak_between_places(self):
        self.check(r"""
 await startConnectionDiagnostic('detail');assert($('liveConnectionState'),'Inspector diagnostic shown');
 $('guideOpen').click();$('guideNext').click();$('guideDiagnose').click();await wait(60);
 const ids=[...document.querySelectorAll('[id]')].map(e=>e.id);assert(new Set(ids).size===ids.length,'No duplicate IDs: '+ids.filter((x,i)=>ids.indexOf(x)!==i));
 assert(S.connectionDiagnostic!==G.connection && $('liveConnectionState').closest('#insp'),'Each place keeps its own report');
 let release;window.holdSetup=new Promise(r=>release=r);$('guideCopySetup').click();await wait();
 $('guideBack').click();release();await wait(60);
 assert(!G.copied && !G.setup && !window.copied && G.step===0,'A late setup prompt after leaving the step is dropped');
 window.holdSetup=new Promise(r=>release=r);$('guideNext').click();$('guideCopySetup').click();await wait();
 const other=S.lang==='ko'?'en':'ko';setLanguage(other);release();await wait(60);
 assert(!G.copied && !window.copied,'A late setup prompt from the previous language is not copied');
 window.holdSetup=null;$('guideCopySetup').click();await wait();assert(window.copied==='Fictional setup '+other,'Copy works after the switch');
 closeGuide();
""")

    def test_escape_on_the_project_editor_closes_only_the_editor(self):
        self.check(r"""
 $('guideNext').click();$('guideLater').click();$('guideCreate').click();const d=$('project-dialog');
 if(d.requestClose)d.requestClose();else d.close();await wait();
 assert(!d.open && $('guide').open && guideMarker()===null,'Closing the editor keeps the guide');
 if($('guide').requestClose){$('guide').requestClose();await wait();assert(!$('guide').open && guideMarker()==='skipped','Escape on the guide skips it');}
""",query='&empty=1')

    def test_late_copy_and_diagnostic_results_only_land_in_the_run_that_started_them(self):
        self.check(r"""
 const reset=()=>{closeGuide();window.holdSetup=null;window.holdDiagnose=null;G.setup=null;G.copied=false;G.connection=null;window.copied=null;};
 const clip=navigator.clipboard.writeText;
 // setup_prompt failure after close and reopen
 $('guideOpen').click();guideStep(1);let reject;window.holdSetup=new Promise((r,j)=>reject=j);$('guideCopySetup').click();await wait();
 closeGuide();openGuide();guideStep(1);reject(Error('old'));await wait(60);assert(!$('guideCopyState').textContent,'Old setup failure painted a new run');reset();
 // setup_prompt failure after a language switch
 $('guideOpen').click();guideStep(1);window.holdSetup=new Promise((r,j)=>reject=j);$('guideCopySetup').click();await wait();
 setLanguage(S.lang==='ko'?'en':'ko');await wait();reject(Error('old'));await wait(60);assert(!$('guideCopyState').textContent,'Old-language failure painted');setLanguage(S.lang==='ko'?'en':'ko');reset();
 // clipboard failure after leaving and returning to the step
 $('guideOpen').click();guideStep(1);navigator.clipboard.writeText=()=>new Promise((r,j)=>reject=j);$('guideCopySetup').click();await wait();
 guideStep(2);guideStep(1);reject(Error('old'));await wait(60);assert(!$('guideCopyState').textContent,'Old clipboard failure painted a new step');navigator.clipboard.writeText=clip;reset();
 // shared repair-request clipboard success after close and reopen
 $('guideOpen').click();guideStep(1);$('guideDiagnose').click();await wait(60);let release;navigator.clipboard.writeText=()=>new Promise(r=>release=r);
 $('guide-copyConnectionRequest').click();await wait();closeGuide();openGuide();guideStep(1);release();await wait(60);
 assert(!G.connection?.copied,'Old repair copy marked a new run');navigator.clipboard.writeText=clip;reset();
 // shared clipboard failure after a language switch keeps the challenge but paints nothing old
 $('guideOpen').click();guideStep(1);$('guideDiagnose').click();await wait(60);const challenge=G.connection.challenge;navigator.clipboard.writeText=()=>new Promise((r,j)=>reject=j);
 $('guide-copyConnectionRequest').click();await wait();setLanguage(S.lang==='ko'?'en':'ko');await wait();reject(Error('old'));await wait(60);
 assert(!$('guide-connectionCopyStatus').textContent && G.connection.challenge===challenge,'Old failure painted, or the challenge was lost');setLanguage(S.lang==='ko'?'en':'ko');navigator.clipboard.writeText=clip;reset();
 // a diagnostic finishing while on another step leaves a usable result
 $('guideOpen').click();guideStep(1);window.holdDiagnose=new Promise(r=>release=r);$('guideDiagnose').click();await wait();guideStep(2);release();await wait(60);guideStep(1);
 assert(G.connection && !G.connection.busy && !$('guide-runConnectionDiagnostic').disabled,'Diagnostic stuck busy after returning');reset();
 // a live check still running at close does not leave Check current connection disabled
 $('guideOpen').click();guideStep(1);$('guideDiagnose').click();await wait(60);window.holdStatus=new Promise(r=>release=r);window.liveConnection={state:'verified'};
 $('guide-checkCurrentConnection').click();await wait();closeGuide();openGuide();guideStep(1);release();await wait(60);
 assert(!G.connection.checking && !$('guide-checkCurrentConnection').disabled && G.connection.connection.state!=='verified','Check stuck, or a result from the closed run landed');window.liveConnection=null;reset();
""",query='&empty=1')

    def test_agent_navigation_is_blocked_while_the_project_editor_is_open_over_the_guide(self):
        self.check(r"""
 openGuide();guideStep(2);editProject(true);$('projectName').value='Draft';
 const before=[S.project,S.view];let code=null;
 try{await applyAppCommand({action:'navigate',arguments:{view:'sys'}});}catch(e){code=e.code;}
 assert(code==='guide_dialog_open' && $('project-dialog').open && $('guide').open && $('projectName').value==='Draft' && S.view===before[1],'Navigate is refused and the draft stays');
 code=null;try{await applyAppCommand({action:'select',arguments:{project:'First',repository:'',branch:'dev',revision:'x',target:'x'}});}catch(e){code=e.code;}
 assert(code==='guide_dialog_open','Select is refused before changing context');
 $('project-dialog').close();await applyAppCommand({action:'navigate',arguments:{project:'First',repository:'',branch:'dev',view:'sys'}});
 assert(!$('guide').open && S.view==='sys' && guideMarker()===null,'Guide alone still closes without a marker');
""")

    def test_one_trusted_escape_closes_only_the_top_editor(self):
        """Real key events through the Chrome DevTools protocol; node is only a driver, no new dependency."""
        import shutil
        node=shutil.which('node')
        if not node:self.skipTest('node is required for the DevTools driver')
        source=(ROOT/'ui/index.html').read_text().replace('<script>','<script>'+BOOTSTRAP,1)
        for name in ('tokens.css','app.css','vendor/dagre.min.js','connection.js','onboarding.js','control.js'):
            source=source.replace(f'"{name}"','"'+(ROOT/'ui'/name).as_uri()+'"')
        with tempfile.TemporaryDirectory() as tmp:
            html=Path(tmp)/'escape.html';html.write_text(source)
            driver=Path(tmp)/'escape.mjs';driver.write_text(ESCAPE_DRIVER.replace('PAGE',html.as_uri()).replace('CHROME',str(CHROME)))
            result=subprocess.run([node,str(driver)],capture_output=True,text=True,timeout=60)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
        steps=json.loads(result.stdout.strip().splitlines()[-1])
        self.assertEqual(steps['editor'],{'guide':True,'project':False,'marker':None,'step':2},steps)
        self.assertEqual(steps['input'],{'guide':True,'project':False,'marker':None,'step':2},steps)
        self.assertEqual(steps['guide'],{'guide':False,'project':False,'marker':'skipped','step':2},steps)

class Flows(unittest.TestCase):
    def setUp(self):
        if not CHROME.exists():self.skipTest('Chrome is required')
    def check(self,checks,query=''):assert_both_languages(self,checks,query)

    def test_one_code_names_drop_repeated_code_tags_and_steps_come_before_data_names(self):
        self.check(r'''
 window.mutateBundle=b=>{const groups={names:{},request_names:{},groups:[{name:'[web] Items',description:'',screens:['web::/items']},{name:'[web] More',description:'',screens:['web::/items/new']}]};
  for(const k of ['dev','main'])b.branch_details[k].groups=groups;b.groups=groups;
  b.flows={routes:{'api/app/items.py::save_item':{steps:[{lane:'서버',text:'Stores the item.',file:'api/app/items.py',line:4,quote:'x'}]}}};
  for(const k of ['dev','main'])if(b.branch_details[k].flows!==undefined)b.branch_details[k].flows=b.flows;};
 await loadProject('First');
 S.view='feat';render();
 assert(![...$('map').querySelectorAll('[data-feat] .nm')].some(n=>n.textContent.includes('[')),'Groups of one code drop the shared [code] tag');
 S.view='map';S.sel='web::/items';render();
 assert(!$('map').querySelector('[data-scr="web::/items"] .nm').textContent.includes('['),'Screens of one code drop the [code] tag');
 const row=$('insp').querySelector('[data-req]');assert(row && row.textContent.includes('['),'A request served by another code keeps its code name');
 S.open=row.dataset.req;render();const d=$('insp').querySelector('.detail');
 assert(d.querySelector('.step'),'Saved steps are drawn');assert(d.querySelector('.step').compareDocumentPosition(d.querySelector('.flowline')) & Node.DOCUMENT_POSITION_FOLLOWING,'Steps come before the input and data names');
''')

    def test_stale_steps_offer_the_same_steps_actions_again(self):
        self.check(r'''
 const api=S.projectInfo.repositories.find(r=>r.id==='api');
 S.maps.dev.backend_routes[0].flow={steps:[{lane:'서버',text:'Stores the item.',file:'api/app/items.py',line:4,quote:'x'}]};
 S.view='map';S.sel='web::/items';S.open=null;render();
 assert(!$('mk'),'Fresh steps leave nothing to press');
 api.results={dev:{steps:{'app/items.py::save_item':{stale:true}}}};render();
 assert($('mk') && $('mk').textContent===(S.lang==='en'?'Explain action steps · 1 server request':'동작 과정 알아보기 · 서버 요청 1개'),'Stale steps count as left: '+$('mk')?.textContent);
 document.querySelector('[data-req]').click();await wait();
 const again=document.querySelector('[data-mk]');
 assert(again && again.textContent===tr('다시 분석 요청') && $('insp').querySelector('.step'),'The stale request keeps its steps and offers re-analysis');
 if(S.lang==='en')assert(again.textContent==='Request re-analysis','English wording comes from the dictionary');
 again.click();await wait();
 assert(S.analysisChoice.task==='make_steps' && S.analysisChoice.targets[0].target==='@routes:["app/items.py::save_item"]','The existing steps action is reused');
''')

    def test_a_step_written_for_one_screen_shows_only_on_that_screen(self):
        self.check(r'''
 const server={lane:'서버',text:'Stores the item.',file:'api/app/items.py',line:4,quote:'x'};
 S.maps.dev.backend_routes[0].flow={steps:[{lane:'화면',text:'New form sends it.',file:'web/src/new.tsx',line:3,quote:'y',screen:'web::/items/new'},server]};
 const view=async path=>{S.agentPrompt=null;S.view='map';S.sel=path;S.open=null;S.step=-1;render();document.querySelector('[data-req]').click();await wait();
  return [...$('insp').querySelectorAll('.step')].map(x=>x.querySelector('.tx').textContent);};
 let shown=await view('web::/items/new');
 assert(shown.length===2 && shown[0]==='New form sends it.','The screen it was written for shows it first: '+shown);
 shown=await view('web::/items');
 assert(shown.length===2 && !shown.includes('New form sends it.') && shown[1]==='Stores the item.','Another screen gets the opening step instead: '+shown);
 $('next').click();$('next').click();assert(S.step===1 && $('insp').querySelector('.step-ctl').textContent.includes('2/2'),'The counter follows the shown steps');
 assert($('next').disabled,'Next cannot move past the shown steps');$('next').click();assert(S.step!==-1,'A disabled next keeps the last step');
 assert(!copyText(M(),M().screens.find(x=>x.path==='web::/items'),requests(M(),'web::/items')[0]).includes('New form sends it.'),'Copy follows the shown steps');
 setFocus('route|api/app/items.py::save_item');
''')

    def test_a_steps_task_opens_with_its_start_button_in_view(self):
        self.check(r'''
 window.appAnalysisFixture=true;
 window.unitBoard={repositories:[{repository:'',units:Array.from({length:60},(_,i)=>['route:/r'+i,'route','/r'+i,3,'pending','']),coverage:{tracked:60,in_units:60,indexed:60,excluded:{},truncated:false}}],totals:{units:60,saved:0,pending:60},calls:{rules:0,labeling:1,structure:0,unit:0,total:1}};
 S.view='map';S.sel='web::/items';render();$('insp').scrollTop=400;
 $('mk').click();await AnalysisRun.check();await wait();
 const start=$('startAppAnalysis'),box=$('insp').getBoundingClientRect();
 assert($('automaticAnalysis').open && start,'The steps task opens the section with its start');
 const at=start.getBoundingClientRect();assert(at.top>=box.top && at.bottom<=box.bottom,'The start is visible without scrolling: '+at.bottom+'/'+box.bottom);
 const board=$('insp').querySelector('.unit-board');assert(!board || ($('automaticAnalysis').compareDocumentPosition(board) & Node.DOCUMENT_POSITION_FOLLOWING),'The overview comes after the task');
 const chips=[...$('automaticAnalysis').querySelectorAll('.chips .chip')].map(c=>c.textContent);
 assert(chips[0]===connectionDisplayName('api') && chips.filter(c=>c.includes(connectionDisplayName('api'))).length===1,'The repository is named once in the row: '+chips);
 S.agentPrompt=null;render();$('analyzeMap').click();await AnalysisRun.check();await wait();
 assert(!$('automaticAnalysis')?.open,'The general open keeps the automatic section folded');
''')

    def test_unified_result_check_keeps_target_and_original_pins(self):
        self.check(r'''
 window.planResult={tasks:[{repository:'web',task:'groups',commit:'old',configuration:'layout-a'}],requirements:[],pins:{web:{commit:'old',configuration:'layout-a'}},blocked:[],handoff:'one request'};
 await requestAgentAction('analysis_plan',{repository:'web'});
 window.planResult={tasks:[],blocked:[],pins:{web:{commit:'new',configuration:'layout-a'}},up_to_date:true};
 await checkAnalysisResults();
 assert(S.analysisRequest.state==='stale','A newer code result is not the requested result');
 assert(calls.filter(c=>c.command==='analysis_plan').at(-1).args.repository==='web','Check only the originally requested code');
 window.planResult.pins.web.commit='old';await checkAnalysisResults();
 assert(S.analysisRequest.state==='saved','Original pinned results can complete');
 const request=S.analysisRequest;window.planResult.pins.web.commit='new';window.holdPlan=new Promise(r=>window.releasePlan=r);
 const checking=checkAnalysisResults();await wait();setLanguage(S.lang==='ko'?'en':'ko');
 window.releasePlan();await checking;
 assert(request.state==='saved' && !activeAnalysis(),'A language change does not apply the old request and does not leave it checking: '+request.state);
''')

    def test_failed_collection_does_not_prepare_or_overwrite_failure(self):
        self.check(r'''
 window.refreshOutput='web: FAILED: unavailable';
 await doRefresh();await wait();
 assert(!calls.some(c=>c.command==='analysis_plan'),'Failed collection does not prepare an analysis');
 assert($('notices').textContent.includes(tr('새 지도를 가져오지 못했다.')),'Keep the collection failure visible');
''')

    def test_a_failed_repository_shows_its_failure_once_in_its_own_row(self):
        self.check(r'''
 window.refreshOutput='web: FAILED: unavailable';window.mutateBundle=b=>{b.project.repositories[0].error='fictional fetch error';};
 await doRefresh();await wait();
 const message=tr('새 지도를 가져오지 못했다');
 assert(!$('status').textContent.includes(message) && !$('notices').textContent.includes(message),'The top banner repeats the repository failure: '+$('status').textContent+$('notices').textContent);
 assert(outside($('repository-bar')).split(message).length===2,'The failure shows once in the repository row: '+outside($('repository-bar')));
 const box=$('repository-bar').querySelector('.repository-notices .notice.fail');
 assert(box && box.querySelector('details').textContent.includes('fictional fetch error') && !box.querySelector('.notice-body').textContent.includes('fictional fetch error'),'The error details sit inside the repository failure notice');
 assert(!$('repository-bar').querySelector('.repository-detail').textContent.includes('fictional fetch error'),'The status fold does not repeat the original error');
 const again=box.querySelector('[data-refresh="web"]');assert(again && again.textContent===tr('다시 가져오기'),'The notice offers fetching that repository again');
 window.refreshOutput='Fictional refresh';window.mutateBundle=null;again.click();await wait(60);
 assert(calls.filter(c=>c.command==='refresh').at(-1).args.repository==='web' && S.repository==='','Fetching again refreshes only that repository and keeps the shown scope');
''')

    def test_a_screen_without_a_heading_shows_its_route_without_the_repository_prefix(self):
        self.check(r'''
 const m=M(),screen=(path,heading)=>({path:'/@web'+path,source_path:path,repository:'web',heading,file:'web/src/x.tsx',line:1,actions:[],api_functions:[]});
 m.screens=[screen('/fictional/log',null),screen('/a',null),screen('/a/b','Same'),screen('/abc','Same')];delete m._multiScreenRepos;delete m._heads;
 assert(label(m,'/@web/fictional/log')==='/fictional/log','A route name keeps the internal repository prefix: '+label(m,'/@web/fictional/log'));
 assert(label(m,'/@web/abc')==='Same · /abc','A repeated heading adds the internal route: '+label(m,'/@web/abc'));
''')

    def test_english_change_counts_and_repository_count_read_as_one_form(self):
        self.check(r'''
 if(S.lang==='en'){
  for(const key of ['새 화면 · 사라진 화면','생긴 서버 요청 · 사라진 서버 요청','새 길 · 끊긴 길'])assert(tr(key).startsWith('Added / removed '),'Change counts use different forms: '+tr(key));
  assert(3+tr('개 저장소 확인 필요')==='3 repositories to check' && !/[가-힣]/.test(tr('개 저장소 · 지도 준비됨')),'Repository count is not translated');
 }
''')

    def test_the_repository_selector_is_not_repeated_as_text_and_a_missing_branch_shows_no_empty_button(self):
        self.check(r'''
 const bar=()=>$('repository-bar').innerText;
 assert(bar().split(tr('모든 저장소')).length===2,'All repositories appears once, in the selector: '+bar());
 $('repository').value='web';$('repository').dispatchEvent(new Event('change'));for(let i=0;i<50 && S.repository!=='web';i++)await wait();await wait();
 assert(!bar().includes(tr('서버 연결 유지')),'No caption after choosing one repository');
 window.mutateBundle=b=>{b.main=null;b.project.repositories.forEach(r=>r.refs.main=null);};await loadProject('Second',false,'');await wait();
 const mainButton=$('branch').querySelector('[data-b="main"]');
 assert(mainButton.hidden && !bar().includes(tr('저장소 이름 없음')),'A project without that branch shows no empty branch button');
''')

    def test_manual_connection_leads_into_the_analysis_request_and_later_refreshes_stay_quiet(self):
        self.check(r'''
 window.planResult={tasks:[{repository:'web',task:'analysis',commit:'aaaaaaaa1111'}],blocked:[],requirements:[{repository:'web',task:'analysis',before:null,commit:'aaaaaaaa1111'}],handoff:'First request',up_to_date:false};
 // Outside the first-run guide (which has its own First analysis step), a GitHub address is collected on save and the prepared request opens by itself.
 if($('guide').open)closeGuide('skipped');editProject(true);$('projectName').value='Lumen';document.querySelector('[data-field="path"]').value='https://github.com/example/web';
 window.configuredBundle=null;$('saveProject').click();for(let i=0;i<80 && S.agentPurpose!=='analysis';i++)await wait();await wait();
 assert(S.project==='Lumen' && window.calls.some(c=>c.command==='refresh'),'GitHub code was collected on save');
 assert(S.agentPurpose==='analysis' && S.analysisRequest?.handoff==='First request' && pane().includes(tr('AI에 보낼 글 복사')),'The analysis request is shown right after connecting');
 assert(window.copied===undefined,'Nothing is copied or run by itself');
 // A local folder is not collected on save: the status names the next step, and that first refresh opens the request.
 S.agentPrompt=null;S.agentPurpose=null;render();
 window.mutateBundle=b=>{if(b.project.name==='Local'){b.project.repositories.forEach(r=>{r.collected=false;r.commits={};});b.dev=null;b.main=null;}};
 editProject(true);$('projectName').value='Local';document.querySelector('[data-field="path"]').value='/fictional/local';
 $('saveProject').click();for(let i=0;i<80 && S.project!=='Local';i++)await wait();await wait();
 assert($('status').textContent===tr('연결을 저장했다. 새로고침하면 첫 지도와 AI에 보낼 글이 준비된다.'),'Status says how the first map leads to the request: '+$('status').textContent);
 assert(S.agentPurpose!=='analysis','No request before the first map');
 // The plan now lists the first tasks of the code that was just added, under the id the editor gave it.
 window.planResult={...window.planResult,tasks:[{repository:S.openRequestFor.ids[0],task:'analysis',commit:'aaaaaaaa1111'}]};
 window.mutateBundle=null;await doRefresh();await wait();
 assert(S.agentPurpose==='analysis' && pane().includes(tr('AI에 보낼 글 복사')),'The first refresh of a new connection opens the request');
 S.agentPrompt=null;S.agentPurpose=null;render();await doRefresh();await wait();
 assert(S.agentPurpose!=='analysis' && S.analysisRequest?.handoff==='First request','Later refreshes prepare quietly as before');
''',query='&empty=1')

    def test_added_code_opens_the_request_only_when_its_own_first_tasks_appear(self):
        self.check(r'''
 if($('guide').open)closeGuide('skipped');
 // First already has web and api collected; a third local folder is added and is not collected on save.
 const extra={id:'extra',name:'Extra worker',refs:{dev:'HEAD',main:null},collected:false,commits:{},api_targets:[],layout:{}};
 window.mutateBundle=b=>{if(b.project.name==='First')b.project.repositories.push(structuredClone(extra));};
 editProject(false);$('addRepository').click();[...document.querySelectorAll('[data-field="path"]')].at(-1).value='/fictional/extra';
 window.planResult={tasks:[],blocked:[],requirements:[],handoff:'',up_to_date:true};
 $('saveProject').click();for(let i=0;i<80 && $('project-dialog').open;i++)await wait();await wait();
 assert(S.projectInfo.repositories.some(r=>r.id==='extra') && S.openRequestFor?.ids?.includes('extra'),'The added code is remembered: '+JSON.stringify(S.openRequestFor));
 assert($('status').textContent===tr('연결을 저장했다. 새로고침하면 첫 지도와 AI에 보낼 글이 준비된다.'),'The next step is named: '+$('status').textContent);
 // Refreshing only the already collected web code (up to date) must not use up the handoff.
 $('repository').value='web';$('repository').dispatchEvent(new Event('change'));for(let i=0;i<50 && S.repository!=='web';i++)await wait();await wait();
 S.agentPrompt=null;S.agentPurpose=null;render();await doRefresh();await wait();
 assert(S.agentPurpose!=='analysis' && S.openRequestFor?.ids?.includes('extra'),'An unrelated up-to-date refresh keeps the marker');
 // The refresh that collects the new code lists its first tasks: the request opens once.
 extra.collected=true;extra.commits={dev:'ffffffff6666'};
 window.planResult={tasks:[{repository:'extra',task:'analysis',commit:'ffffffff6666'}],blocked:[],requirements:[{repository:'extra',task:'analysis',before:null,commit:'ffffffff6666'}],handoff:'Extra request',up_to_date:false};
 $('repository').value='';$('repository').dispatchEvent(new Event('change'));for(let i=0;i<50 && S.repository!=='';i++)await wait();await wait();
 await doRefresh();await wait();
 assert(S.agentPurpose==='analysis' && S.analysisRequest?.handoff==='Extra request' && pane().includes(tr('AI에 보낼 글 복사')),'The new code\'s first tasks open the request');
 assert(!S.openRequestFor,'The marker is consumed once');
 S.agentPrompt=null;S.agentPurpose=null;render();await doRefresh();await wait();
 assert(S.agentPurpose!=='analysis','The next refresh stays quiet');
''')

    def test_stale_button_names_are_not_shown(self):
        self.check(r'''
 window.mutateBundle=b=>{b.project.repositories=[];b.dev=null;b.main=null;};await loadProject('Second',false,'');await wait();
 await doRefresh();assert($('notices').querySelector('[data-notice="refresh"] .notice-title').textContent===tr('연결한 저장소가 없다. 「연결한 저장소 수정」에서 GitHub 주소나 저장소 폴더를 추가할 수 있다.'),'No-code notice names the real button: '+$('notices').textContent);
 window.mutateBundle=null;await loadProject('Second',false,'');await wait();
 assert(!$('branch').querySelector('[data-b=main]').title && $('manageRepositories'),'An unconfigured version has no redundant tooltip and can still be set');
 const table=[...Object.keys(UI_EN),...Object.values(UI_EN)].join('\n');
 assert(!/저장소 연결에서|AI에게 알아보기에서|in Connect code|in Ask your AI/.test(table),'No stale button references remain in the dictionary');
''')

    def test_entry_actions_say_their_purpose_and_the_service_name_defaults_to_the_first_code(self):
        self.check(r'''
 if($('guide').open)closeGuide('skipped');
 // Both ways are available without starting analysis.
 assert(main().includes(tr('저장소 연결하기')) && !main().includes(tr('살펴볼 저장소 선택')),'Entry offers the two choices without a duplicate prompt: '+main());
 assert(!window.calls.some(c=>c.command==='analysis_run_start'),'Opening the app does not run AI');
 assert($('startWithAI').textContent===tr('AI에 연결 맡기기') && $('startProject').textContent===tr('저장소 위치를 직접 입력'),'The two ways name what each one does');
 assert($('newProject').title===tr('다른 서비스 추가'),'The header plus adds another service');
 $('startProject').click();const d=$('project-dialog');assert(d.open && d.querySelector('h2').textContent===tr('서비스 추가'),'The editor is about code to explore');
 assert($('projectName').closest('label')?.textContent.includes(tr('서비스 이름')),'The service name field has a label');
 assert($('saveProject').textContent===tr('저장'),'Saving is called saving');
 document.querySelector('[data-field="path"]').value='/fictional/lumen-web';
 $('saveProject').click();for(let i=0;i<80 && !S.project;i++)await wait();await wait();
 assert(S.project==='lumen-web' && window.savedProjects.includes('lumen-web'),'An empty service name falls back to the first code name: '+S.project);
 assert($('manageRepositories').textContent===tr('연결한 저장소 수정'),'The code bar button says add or edit code');
 $('manageRepositories').click();assert(d.querySelector('h2').textContent===tr('연결한 저장소') && !d.textContent.includes(tr('기본값: 첫 저장소 이름')),'Editing names the explored code without the default hint');d.close();
 assert($('analyzeMap').textContent.startsWith(tr('분석하기')),'The AI button says what the AI makes: '+$('analyzeMap').textContent);
 $('analyzeMap').click();assert(pane().includes(tr('분석하기')) && $('insp').querySelector('[data-analysis-task=analysis_plan]'),'The panel offers a message for the AI chat');
''',query='&empty=1')

    def test_dictionary_has_no_duplicate_interface_keys(self):
        source=(ROOT/'ui/index.html').read_text();table=source[source.index('const UI_EN = {'):source.index('const UI_PATTERN')]
        keys=re.findall(r'''(?:^|[{,\s])(?:'((?:[^'\\]|\\.)*)'|"((?:[^"\\]|\\.)*)")\s*:''',table)
        seen=[a or b for a,b in keys];duplicates=sorted({k for k in seen if seen.count(k)>1})
        self.assertGreater(len(seen),300);self.assertEqual(duplicates,[])

    def test_step_opening_sentence_reads_as_one_english_sentence(self):
        import shutil
        source=(ROOT/'ui/index.html').read_text()
        code=source[source.index('const UI_EN = {'):source.index('function ui(parts')]
        script=code+";const S={lang:'en'};console.log(tr('화면이 「List orders」 서버 요청을 보낸다'))"
        result=subprocess.run([shutil.which('node'),'-e',script],capture_output=True,text=True,timeout=60)
        self.assertEqual(result.stdout.strip(),'The screen sends the “List orders” server request',result.stderr)

    def test_new_analysis_texts_have_english_before_the_pattern_is_built(self):
        import shutil
        source=(ROOT/'ui/index.html').read_text();run=(ROOT/'ui/analysis-run.js').read_text()
        code=source[source.index('const UI_EN = {'):source.index('function ui(parts')]
        terms={'저장소':'Repository','브랜치':'Branch','서버 요청':'Server requests','서버 경로':'Server routes','외부 서비스':'External services','병합한 PR':'Merged PRs','열린 이슈':'Open issue','커밋':'Commit'}
        strings=[*terms,'관련 코드','근거','아직 서비스 구성이 없다.','예: 로그인 화면','코드를 읽지 못했다. 새로고침하면 다시 읽는다.','작업하던 AI가 앱에 연결됐다.','코드를 읽지 못했다. 새로고침하면 다시 읽는다.','아직 연결한 서비스가 없다. AI 채팅에서 연결을 마치면 여기에 지도가 나온다.','저장소 간 서버 요청 (베타)','이 서버 경로의 AI 설명 (베타)','분석하기','코드가 부름','같은 파일을 다른 버전으로 씀','읽기 규칙','읽은 언어 없음','JS/TS 상대 경로 import·재내보내기','이 저장소에서 화면을 찾지 못했다.','이 저장소에서 서버가 저장하는 데이터를 찾지 못했다.','이 저장소에 묶을 화면이 없다.','일부 설명에 쓰인 코드가 바뀌었다. 「분석하기」로 설명을 다시 만들 수 있다.','요청을 보냄','연결 설정에서 지정','코드에서 찾은 연결','가져다 씀','맨 위 폴더','AI 분석 전 기본 구조','화면을 주소별로 모았다. 「분석하기」를 누르면 하는 일별로 묶는다.']
        script=code+f";const S={{lang:'en'}};console.log(JSON.stringify({json.dumps(strings,ensure_ascii=False)}.map(tr)))"
        result=subprocess.run([shutil.which('node'),'-e',script],capture_output=True,text=True,timeout=60)
        self.assertEqual(result.returncode,0,result.stderr)
        rendered=dict(zip(strings,json.loads(result.stdout)))
        self.assertEqual({ko:rendered[ko] for ko in terms},terms)
        for ko,en in rendered.items():
            self.assertFalse(re.search('[가-힣]',en),(ko,en))
            self.assertNotEqual(ko,en)
        for ko,en in (('이름·설명 있음','Named and described'),('자세한 설명 있음','Detailed explanation'),('내장 읽기 규칙이 없는 언어는 먼저 읽기 규칙을 받아 연결을 읽는다.','Languages without built-in readers first get reading rules, then their connections are read.')):
            self.assertIn(f"'{ko}','{en}'",run)

    def test_halved_text_labels_are_translated_and_keep_the_plain_style(self):
        index=(ROOT/'ui/index.html').read_text();run=(ROOT/'ui/analysis-run.js').read_text()
        before=index[:index.index('const UI_PATTERN')]
        for key in ('베타','자동 분석','AI에 보낼 글','요금·한도: 연결한 AI'):
            self.assertTrue(f"'{key}':" in before or f'"{key}":' in before,key)
        pairs=re.findall(r"text\('((?:[^'\\]|\\.)*)','((?:[^'\\]|\\.)*)'\)",run)
        self.assertGreater(len(pairs),100)
        for ko,en in pairs:
            self.assertFalse(re.search('[가-힣]',en),en)
            self.assertTrue(ko and en,(ko,en))
        for source in (index,run):
            self.assertIsNone(re.search('해요|이에요|예요|할게요',source))

    def test_code_buttons_name_the_code_and_keep_the_existing_selection(self):
        self.check(r'''
 const bar=$('branch');assert(bar.getAttribute('aria-label')===tr('지도에 표시할 브랜치'),'Code selector has a plain label');
 assert(bar.previousElementSibling.textContent===tr('지도에 표시할 브랜치'),'Label is visible beside the buttons');
 assert(bar.querySelector('[data-b=dev]').textContent==='HEAD','First button names its actual ref');
 assert(bar.querySelector('[data-b=main]').textContent==='v1.0','Second button names its actual ref');
 S.projectInfo.repositories[1].refs.dev='origin/next';renderRepositories();
 assert($('branch').querySelector('[data-b=dev]').textContent==='HEAD · origin/next','Mixed code refs stay visible');
 assert($('branch').querySelector('[data-b=dev]').title.includes('API server: origin/next'),'Tooltip identifies each code');
 const changes=S.changes,settings=JSON.stringify(S.settings);
 $('branch').querySelector('[data-b=main]').click();
 assert(S.branch==='main'&&$('branch').querySelector('[data-b=main]').getAttribute('aria-pressed')==='true','Second code is selected');
 assert(S.changes===changes&&JSON.stringify(S.settings)===settings,'Viewing another code does not move the comparison start');
 assert(!window.calls.some(c=>c.command==='refresh'),'Selection does not collect again');
''')

    def test_switching_version_keeps_rendering_when_the_selected_screen_is_missing(self):
        self.check(r'''
 setFocus('screen|web::/items/new');assert(S.view==='focus','Connections of an analysis-only screen are open');
 document.querySelector('#branch [data-b=main]').click();
 assert(S.branch==='main','Compared version is selected');
 assert(!window.errors.length,'Switching versions must not throw: '+window.errors.join(' | '));
 assert(main().includes(tr('이 브랜치에 선택한 화면이 없다.')),'Explain that the selection is absent in this version');
 document.querySelector('#branch [data-b=dev]').click();assert(S.branch==='dev' && !window.errors.length,'Switch back');
''')

    def test_agent_navigation_to_another_project_updates_the_visible_project_name(self):
        self.check(r'''
 const result=await applyAppCommand({action:'navigate',arguments:{project:'Second',repository:'',branch:'dev',view:'sys'}});
 assert(result.state.project==='Second','Agent moved to Second');
 assert($('project').value==='Second','Header shows the project whose data is displayed');
 assert(main().includes('Second Worker'),'Second data is rendered');
''')

    def test_search_finds_items_from_every_view_and_reports_no_results(self):
        self.check(r'''
 for(const view of ['changes','sys','feat','focus']){
  S.view=view;S.focus=null;render();
  $('q').value='First Worker';$('q').dispatchEvent(new Event('input'));
  const hit=document.querySelector('[data-search-result]');
  assert(hit && hit.innerText.includes('First Worker'),'Search shows a result list in '+view);
  $('q').value='zz-no-such-thing';$('q').dispatchEvent(new Event('input'));
  assert(document.body.innerText.includes(tr('검색 결과가 없다.')),'Empty search is explicit in '+view);
 }
 $('q').value='First Worker';$('q').dispatchEvent(new Event('input'));
 document.querySelector('[data-search-result]').click();
 assert(S.view==='sys' && S.node==='api::worker','Choosing a result opens it');
 $('q').value='#42';$('q').dispatchEvent(new Event('input'));
 assert([...document.querySelectorAll('[data-search-result]')].some(x=>x.innerText.includes('First list')),'PR numbers find linked screens');
''')

    def test_reanalysis_server_only_detail_and_result_destinations(self):
        self.check(r'''
 window.appAnalysisFixture=true;window.completeAppAnalysis=true;
 S.projectInfo.repositories.find(r=>r.id==='api').github_collection={state:'unavailable',last_success_at:'2026-01-01T00:00:00Z'};
 S.projectInfo.repositories.find(r=>r.id==='api').analysis={dev:{stale:true}};renderRepositories();
 assert($('repository-bar').innerText.includes(tr('GitHub 작업 정보 미확인')) && $('repository-bar').innerText.includes(tr('최근 확인')),'Unavailable GitHub data remains separate from the local map status');
 document.querySelector('[data-reanalyze="api"]').click();await wait();
 assert(!$('startAppAnalysis') && S.analysisChoice?.target==='api','Stale repository button opens the board for that repository');
 let sent;
 S.agentPrompt=null;S.analysisChoice=null;
 const route={...M().backend_routes[0],file:'api/app/alone.py',function:'standalone',path:'/alone'};
 window.mutateBundle=b=>b.dev.backend_routes.push(route);
 M().backend_routes.push(route);delete M()._ru;
 setFocus('route|api/app/alone.py::standalone');
 const detailButton=document.querySelector('[data-mk]');assert(detailButton,'Server-only route has a details control');
 detailButton.click();await wait();await $('startAppAnalysis').onclick();await wait();
 sent=calls.filter(c=>c.command==='analysis_run_start').at(-1).args.scope;
 assert(sent.intent.targets[0].target==='@routes:["app/alone.py::standalone"]','Server-only route stays selected');
 await $('viewAppAnalysis').onclick();await wait();
 assert(S.view==='focus' && S.focus.id==='api/app/alone.py::standalone','Saved steps return to selected server context');
 openAnalysisPanel('briefing_request');await wait();await $('startAppAnalysis').onclick();await wait();
 await $('viewAppAnalysis').onclick();await wait();assert(S.view==='changes','Saved briefing opens changes');
''')

    def test_program_card_opens_while_app_analysis_is_running(self):
        self.check(r"""
 S.view='sys';S.node=null;render();
 window.runningAnalysis={id:'active',project:S.project,repository:S.repository,branch:S.branch,lang:S.lang,state:'running',intent:{task:'all',targets:[]}};
 openAnalysisPanel();await AnalysisRun.check();await wait();
 assert($('cancelAppAnalysis'),'In-progress analysis is visible');
 document.querySelector('.card[data-node="api::worker"]').click();
 assert(S.node==='api::worker' && $('makeProgramJobs') && !$('cancelAppAnalysis'),'Selected program details remain visible during analysis');
 await AnalysisRun.check();await wait();
 assert($('makeProgramJobs') && !$('cancelAppAnalysis'),'Polling keeps the selected program visible');
 assert(!calls.some(c=>['analysis_run_start','analysis_run_cancel'].includes(c.command)),'Browsing neither starts nor cancels analysis');
""")

    def test_full_analysis_board_appears_in_the_panel_and_reads_without_asking_the_model(self):
        self.check(r"""
 window.appAnalysisFixture=true;
 window.unitBoard={repositories:[{repository:'',units:[['route:/items','route','/items',3,'saved','new'],['folder:lib','folder','lib',9,'pending','']],coverage:{tracked:12,in_units:9,indexed:9,excluded:{secret:1},truncated:false}}],totals:{units:2,saved:1,pending:1},calls:{rules:0,labeling:1,structure:0,unit:0,total:1}};
 S.view='sys';render();openAnalysisPanel();await AnalysisRun.check();await wait();
 const L=(en,ko)=>S.lang==='en'?en:ko,panel=$('insp').innerHTML;
 assert(panel.includes('unit-board') && !panel.includes(L('Full code analysis','모든 저장소 분석')) && (panel.match(/<h[23]/g) || []).length===1,'The panel shows the board under one heading: '+panel.slice(0,200));
 assert($('startFullAnalysis') && panel.includes(L('No explanation','설명 없음')),'Queued units are labeled and the start needs a click');
 assert(!calls.some(c=>c.command==='analysis_run_start'),'Showing the board starts nothing');
 $('startFullAnalysis').click();await wait();
 const sent=calls.filter(c=>c.command==='analysis_run_start').at(-1).args.scope.intent;
 assert(sent.task==='full' && !('max_calls' in sent),'The click sends no call cap');
""")

    def test_on_demand_app_controls_keep_real_targets_and_translations(self):
        self.check(r'''
 // invoke is captured by the real UI, so update its test provider response through a fixture flag.
 window.appAnalysisFixture=true;
 S.sel='web::/items';S.view='map';render();
 $('mk').click();await wait();
 assert(S.analysisChoice.task==='make_steps' && S.analysisChoice.detailTarget==='web::/items','Screen action keeps target');
 assert(calls.filter(c=>c.command==='analysis_run_start').length===1,'One press of a detail control starts its run');
 let sent=calls.filter(c=>c.command==='analysis_run_start').at(-1).args.scope;
 assert(sent.intent.task==='steps' && sent.intent.targets.length===1,'One explicit detail task');
 assert(sent.intent.targets[0].repository==='api' && sent.intent.targets[0].target==='@routes:["app/items.py::save_item"]','Cross-repository server identity remains local');
 S.agentPrompt=null;S.view='sys';S.node='api::worker';render();
 assert($('makeProgramJobs').textContent===tr('이 프로그램이 하는 일 알아보기'),'Actual localized jobs control');
 if(S.lang==='en')assert($('makeProgramJobs').textContent==='Analyze this program’s jobs','English is registered before UI_PATTERN');
 $('makeProgramJobs').click();await wait();
 sent=calls.filter(c=>c.command==='analysis_run_start').at(-1).args.scope;
 assert(sent.intent.task==='jobs' && sent.intent.targets[0].repository==='api' && sent.intent.targets[0].target==='worker','Program ID is stripped exactly once');
 S.agentPrompt=null;openAnalysisPanel();await wait();
 $('analysisTarget').value='*';$('analysisTarget').dispatchEvent(new Event('change'));
 await $('startAppAnalysis').onclick();await wait();
 sent=calls.filter(c=>c.command==='analysis_run_start').at(-1).args.scope;
 assert(sent.repository==='' && sent.intent.task==='overview','Initial overview covers all selected repositories');
 assert(S.node==='api::worker','Opening requests preserves selected program');
''')

    def test_all_code_analysis_asks_which_code_instead_of_failing(self):
        self.check(r'''
 assert(S.repository==='' && S.projectInfo.repositories.length===2,'All code is selected');
 $('analyzeMap').click();await new Promise(r=>setTimeout(r,0));
 assert(!$('status').textContent,'No selection error: '+$('status').textContent);
 const target=$('analysisTarget');assert(target,'Choose the code to analyze');
 assert(target.textContent.includes('Web screens') && target.textContent.includes('API server'),'Display names are used');
 target.value='web';target.dispatchEvent(new Event('change'));
 document.querySelector('[data-analysis-task="analysis_request"]').click();await new Promise(r=>setTimeout(r,20));
 assert(calls.some(c=>c.command==='analysis_request' && c.args.repository==='web'),'Request goes to the chosen code');
 assert(pane().includes(tr('AI에 보낼 글 복사')),'The prepared request is shown');
 S.view='sys';S.system=null;S.branchDetails=null;render();assert(!$('remakeSys') && $('analyzeMap').textContent.startsWith(tr('분석하기')),'The structure points to 분석하기 instead of its own button');$('analyzeMap').click();await new Promise(r=>setTimeout(r,20));
 assert(!$('status').textContent && !calls.some(c=>c.command==='analysis_plan'),'Contextual buttons open the panel without preparing a request');
 document.querySelector('[data-analysis-task="analysis_plan"]').click();await new Promise(r=>setTimeout(r,20));
 assert(!$('status').textContent && calls.some(c=>c.command==='analysis_plan' && c.args.repository===''),'Contextual buttons request all connected code without forcing a code choice');
 $('analysisTarget').value='*';$('analysisTarget').dispatchEvent(new Event('change'));
 document.querySelector('[data-analysis-task="make_system"]').click();await new Promise(r=>setTimeout(r,20));
 assert(['web','api'].every(id=>calls.some(c=>c.command==='make_system' && c.args.repository===id)),'Explicit re-analysis still prepares one request per code');
''')

    def test_every_request_button_prepares_one_unified_request(self):
        self.check(r'''
 const blocked=[{repository:'api',task:'analysis',reason:'Refresh after configuration changes first'}];
 const plan={tasks:[{repository:'web',task:'analysis',commit:'aaaaaaaa1111'},{repository:'web',task:'groups',commit:'aaaaaaaa1111'},{repository:'',task:'briefing',commit:'h'}],blocked,
  requirements:[{repository:'web',task:'analysis',before:null,commit:'aaaaaaaa1111'},{repository:'web',task:'groups',before:null,commit:'aaaaaaaa1111'},{repository:'',task:'briefing',before:null,commit:'h'}],handoff:'Unified handoff',up_to_date:false};
 window.planResult=plan;
 S.view='feat';render();assert(!$('regroup'),'Grouping has no button of its own');$('analyzeMap').click();await wait();
 assert(S.agentPurpose==='analysis' && !calls.some(c=>['analysis_plan','suggest_groups','analysis_run_start'].includes(c.command)),'Grouping opens the panel without preparing or starting analysis');
 document.querySelector('[data-analysis-task="analysis_plan"]').click();await wait();
 assert(calls.filter(c=>c.command==='analysis_plan').length===1 && !calls.some(c=>c.command==='suggest_groups'),'Grouping uses the unified request');
 assert(pane().includes(tr('AI에 보낼 글 복사')) && S.analysisRequest.handoff==='Unified handoff','One handoff is shown');
 assert(pane().includes(tr('요청할 분석: ')) && pane().includes(tr('AI에 맡기지 못한 분석: ')) && pane().includes(tr('설정이나 코드가 바뀌었다. 새로고침하면 다시 분석할 수 있다.')),'Queued, blocked and refresh-needed work is listed');
 assert($('insp').textContent.includes('Refresh after configuration changes first'),'The raw reason stays available');
 await $('cpAgent').onclick();assert(window.copied==='Unified handoff','Only an explicit copy writes the clipboard');
 window.planResult={tasks:[{repository:'web',task:'steps',target:'@routes:["app/items.py::save_item"]',commit:'aaaaaaaa1111'}],blocked,requirements:[],handoff:'x',up_to_date:false};
 await $('checkAnalysisResults').onclick();
 assert(S.analysisRequest.state==='partial' && pane().includes(tr('남은 분석: ')) && pane().includes(tr('동작 과정')),'Targets that appeared after the map was saved are still needed');
 window.planResult={tasks:[],blocked,requirements:[],handoff:'',up_to_date:false};
 await $('checkAnalysisResults').onclick();
 assert(S.analysisRequest.state==='partial' && S.analysisRequest.codes.waiting.includes('api') && pane().includes(tr('결과를 기다리는 저장소: ')),'A blocked code keeps the request partial');
 window.planResult={tasks:[],blocked:[],requirements:[],handoff:'',up_to_date:true};
 await $('checkAnalysisResults').onclick();
 assert(S.analysisRequest.state==='saved','Only nothing left completes it');
 assert(!calls.some(c=>c.command==='refresh'),'Checking results never refreshes');
 S.view='sys';render();$('analyzeMap').click();await wait();
 document.querySelector('[data-analysis-task="analysis_plan"]').click();await wait();
 assert(pane().includes(tr('최신 결과')) && !$('cpAgent'),'Nothing to do reports up to date without a copy step');
 $('analysisTarget').value='*';$('analysisTarget').dispatchEvent(new Event('change'));
 document.querySelector('[data-analysis-task="analysis_plan"]').click();await wait();
 assert(calls.filter(c=>c.command==='analysis_plan').every(c=>c.args.repository!=='*'),'The advanced selector never sends a wildcard to the plan');
''')

    def test_action_steps_use_the_unified_request_and_unknown_steps_settle(self):
        self.check(r'''
 window.planResult={tasks:[{repository:'api',task:'steps',target:'@routes:["app/items.py::save_item"]',commit:'cccccccc3333'}],blocked:[],requirements:[{repository:'api',task:'steps',before:null,commit:'cccccccc3333'}],handoff:'Steps handoff',up_to_date:false};
 S.view='screen';S.sel='web::/items';render();
 const mk=$('mk') || document.querySelector('[data-mk]');assert(mk,'A steps request is offered while steps are missing');
 mk.click();await wait();
 assert(S.agentPurpose==='analysis' && !calls.some(c=>['analysis_plan','make_steps'].includes(c.command)),'Steps open the panel without preparing a request');
 document.querySelector('[data-analysis-task="analysis_plan"]').click();await wait();
 assert(calls.some(c=>c.command==='analysis_plan') && !calls.some(c=>c.command==='make_steps'),'Steps use the unified request');
 S.agentPrompt=null;S.agentPurpose=null;S.maps.dev.backend_routes[0].flow={steps:[],unknown:'Fictional handler is generated'};render();
 assert(!$('mk'),'An explicit unknown is a finished analysis');
 document.querySelector('[data-req]').click();await wait();
 assert(document.body.textContent.includes('Fictional handler is generated') && !document.querySelector('[data-mk]'),'The reason is shown without another request button: '+S.open);
''')

    def test_refresh_prepares_the_request_quietly_and_never_applies_an_old_project(self):
        self.check(r'''
 window.planResult={tasks:[{repository:'web',task:'analysis',commit:'aaaaaaaa1111'}],blocked:[],requirements:[{repository:'web',task:'analysis',before:null,commit:'aaaaaaaa1111'}],handoff:'After refresh',up_to_date:false};
 S.agentPrompt=null;render();await doRefresh();await wait();
 assert(calls.filter(c=>c.command==='analysis_plan').length===1 && S.analysisRequest?.handoff==='After refresh','Refresh prepares the same unified request once');
 assert(window.copied===undefined && S.agentPurpose!=='analysis','No clipboard write and no panel opened');
 assert($('analyzeMap').innerText===tr('분석하기'),'A chat request prepared by refresh does not change the Analyze button');
 S.analysisRequest={...S.analysisRequest,copied:true,scope:{...S.analysisRequest.scope,project:'Second'},handoff:'Other project'};
 let before=calls.filter(c=>c.command==='analysis_plan').length;
 await applyAppCommand({id:'app-refresh-1',action:'refresh',arguments:{}});await wait();
 assert(calls.filter(c=>c.command==='analysis_plan').length===before+1 && S.analysisRequest.handoff==='After refresh','App-control refresh prepares it too; another project copied request does not block it');
 window.failPlan=true;S.analysisRequest=null;await doRefresh();await wait();
 assert($('notices').querySelector('[data-notice="prepare"]')?.textContent.startsWith(tr('새로고침을 마쳤다. AI에 보낼 글은 만들지 못했다.')) && !$('notices').querySelector('[data-notice="refresh"]') && !S.refreshFailure,'A preparation error is not a refresh failure');
 window.failPlan=false;S.analysisRequest=null;
 let release;window.holdPlan=new Promise(r=>release=r);
 $('analyzeMap').click();document.querySelector('[data-analysis-task="analysis_plan"]').click();await wait();
 $('project').value='Second';$('project').dispatchEvent(new Event('change'));await wait(60);
 release();window.holdPlan=null;await wait();
 assert(S.project==='Second' && !S.analysisRequest,'A request prepared for the previous project is discarded');
''')

    def test_prepared_analysis_can_be_reopened_after_browsing(self):
        self.check(r'''
 S.repository='web';S.projectInfo.repositories=S.projectInfo.repositories.slice(0,1);render();
 $('analyzeMap').click();document.querySelector('[data-analysis-task="analysis_request"]').click();await new Promise(r=>setTimeout(r,20));
 assert($('checkAnalysisResults'),'Result check is offered');
 document.querySelector('#view [data-v="sys"]').click();
 assert(!$('checkAnalysisResults'),'Browsing replaced the panel');
 assert(!$('analyzeMap').innerText.includes(tr('요청 준비됨')),'The chat request state stays off the Analyze button');
 $('analyzeMap').click();
 assert($('checkAnalysisResults') && pane().includes(tr('AI에 보낼 글 복사')),'The same request reopens with the result check');
''')

    def test_versions_show_the_configured_refs_instead_of_production_or_development(self):
        self.check(r'''
 const text=$('branch').innerText;
 assert(text.includes('HEAD') && text.includes('v1.0'),'Configured refs are shown: '+text);
 assert(!/운영|개발|Production|Development/.test(text),'No deployment wording: '+text);
 S.view='map';render();
 assert(!/운영|개발|Production|Development/.test(main()),'Map badges use version wording');
 await applyAppCommand({action:'navigate',arguments:{project:'Second',repository:'',branch:'dev',view:'map'}});
 assert($('branch').innerText.includes('origin/release'),'Single compared ref');
 assert(document.querySelector('#branch [data-b=main]').disabled,'A missing compared version cannot be chosen');
''')

    def test_every_screen_and_state_reads_in_one_language_with_consistent_terms(self):
        self.check(r'''
 const hangul=/[가-힣]/,visible=()=>[document.querySelector('header'),$('notices'),$('status'),$('repository-bar'),$('map'),$('insp'),...document.querySelectorAll('dialog[open]')].map(e=>{const c=e.cloneNode(true);c.querySelectorAll('[lang]').forEach(x=>x.remove());document.body.append(c);const t=c.innerText;c.remove();return t;}).join('\n');
 const checkText=(where)=>{const text=visible();
  if(S.lang==='en'){const line=text.split('\n').find(l=>hangul.test(l));assert(!line,'Korean in English UI at '+where+': '+line);}
  else{assert(!/레포|바깥 서비스|서버 주소|코드 기록/.test(text),'Use the agreed UI terms at '+where);}
 };
 $('menu').open=true;checkText('menu');$('menu').open=false;
 for(const view of ['sys','feat','map','focus','changes']){S.view=view;S.focus=null;S.sel=null;render();checkText(view);}
 S.view='map';render();document.querySelector('[data-scr="web::/items"]').click();checkText('screen inspector');
 document.querySelector('[data-req]').click();checkText('request detail');
 for(const sel of ['!orphans','!unres']){selectScreen(sel);checkText(sel);}
 setFocus('table|api::items');checkText('data focus');setFocus('screen|web::/items');checkText('screen focus');
 S.view='sys';render();document.querySelector('[data-node]').click();checkText('program');
 $('analyzeMap').click();checkText('analysis panel');
 $('q').value='Worker';$('q').dispatchEvent(new Event('input'));checkText('search');$('q').value='zz-none';$('q').dispatchEvent(new Event('input'));checkText('empty search');$('q').value='';$('q').dispatchEvent(new Event('input'));
 renderSettings();$('settings-dialog').showModal();checkText('settings');$('settings-dialog').close();
 editProject(false);checkText('code connections');$('project-dialog').close();
 editProject(true);checkText('new project');$('project-dialog').close();
 renderUpdates();$('release-dialog').showModal();checkText('updates');$('release-dialog').close();
''')

    def test_three_questions_lead_navigation_and_keep_the_five_views(self):
        self.check(r'''
 const top=[...document.querySelectorAll('#view button')].map(b=>b.dataset.v);
 assert(JSON.stringify(top)===JSON.stringify(['sys','work','changes']),'Three top views: '+top);
 document.querySelector('#view [data-v="work"]').click();
 assert(['feat','map','focus'].includes(S.view) && !$('subview').hidden,'What it does opens with its sub views');
 for(const v of ['feat','map','focus']){document.querySelector('#subview [data-v="'+v+'"]').click();assert(S.view===v,'Sub view '+v);}
 document.querySelector('#view [data-v="changes"]').click();assert($('subview').hidden,'Sub views only belong to What it does');
 document.querySelector('#view [data-v="work"]').click();assert(S.view==='focus','Returns to the last used sub view');
 assert(document.querySelector('#view [data-v="work"]').getAttribute('aria-pressed')==='true','Selected view is announced');
 assert($('menu').contains($('settings')) && $('menu').contains($('language')) && $('menu').contains($('updates')) && $('menu').contains($('agent')),'Rare tools live in the menu');
''')

    def test_map_items_work_from_the_keyboard(self):
        self.check(r'''
 S.view='map';render();
 const card=document.querySelector('[data-scr="web::/items"]');
 assert(card.tabIndex===0 && card.getAttribute('role')==='button','Cards are focusable buttons');
 card.focus();card.dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',bubbles:true}));
 assert(S.sel==='web::/items','Enter selects a screen');
 const row=document.querySelector('[data-req]');assert(row.tagName==='SUMMARY' && !row.hasAttribute('role'),'A request row is a native disclosure the browser opens from the keyboard');row.click();
 assert(S.open && row.isConnected===false && document.querySelector('details.req[open] > summary[data-req]'),'Opening a request draws it open');
 $('q').value='Worker';$('q').dispatchEvent(new Event('input'));
 $('q').dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',bubbles:true}));
 assert(S.view==='sys' && S.node==='api::worker','Enter in search opens the first result');
''')

    def test_every_clickable_item_has_press_feedback_and_links_are_tabbable(self):
        # headless cannot hold :active, so check that each rendered clickable item matches a press rule from app.css with :active removed
        css=re.sub(r'/\*.*?\*/','',(ROOT/'ui/app.css').read_text(),flags=re.S)
        pressed=[sel.strip().replace(':active','') for sels,body in re.findall(r'([^{}]+)\{([^}]*)\}',css)
                 if 'transform:var(--press)' in body or 'background:var(--color-bg-control)' in body
                 for sel in re.split(r',(?![^(]*\))',sels) if ':active' in sel]
        self.assertTrue(pressed)
        self.check('const PRESSED='+repr(pressed)+';'+r'''
 const need=(sel,what)=>{const el=document.querySelector(sel);assert(el,what+' is rendered');assert(PRESSED.some(s=>el.matches(s)),what+' has press feedback');return el;};
 S.view='map';render();
 need('.card[data-scr]','Screen card').click();
 need('.row[data-req]','Request row').click();
 const link=document.querySelector('a.lnk[data-url]');assert(link,'Code link is rendered');
 assert(link.tabIndex===0 && link.getAttribute('role')==='link','Code link without href is reachable with Tab');
 const sent=window.calls.length;link.focus();link.dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',bubbles:true}));
 assert(window.calls.slice(sent).some(c=>c.command==='open_url' && c.args.url.startsWith('zed://')),'Enter on the code link opens it');
 need('.chip.click[data-f]','Data pill').click();
 need('.card[data-f]','Focus card');
 const a=document.createElement('a');a.href='https://example.invalid';a.dataset.url='x';document.body.append(a);keyboardTargets();
 assert(!a.hasAttribute('role') && a.tabIndex===0,'Links with href keep native semantics');a.remove();
''')

    def test_first_run_offers_the_next_step(self):
        self.check(r'''
 assert(!S.project,'No project exists');
 const start=$('startProject');assert(start && $('startWithAI') && main().includes(tr('저장소 위치를 직접 입력')),'Empty app offers AI handoff and a manual alternative');
 start.click();assert($('project-dialog').open,'Start opens project creation');
''',query='&empty=1')

    def test_unlinked_code_and_candidates_lead_to_the_connection_setting(self):
        self.check(r'''
 assert($('linkCode'),'Two codes without server connections are pointed out');
 $('linkCode').click();assert($('project-dialog').open,'Opens code connections');
 const box=document.querySelector('[data-repository-row="0"] [data-api-target]');
 assert(box && box.offsetParent!==null,'Server choice is visible without opening advanced options');
 $('project-dialog').close();
 $('reviewCandidates').click();
 const confirm=document.querySelector('[data-confirm-link]');assert(confirm,'Candidates can be confirmed');
 const h=[...$('insp').querySelectorAll('h2,h4')];assert(h[0].tagName==='H2','Title comes before sub headings');
 confirm.click();assert($('project-dialog').open && document.querySelector('[data-repository-row="0"] [data-api-target][value="api"]').checked,'Confirming pre-checks the server');
''')

    def test_names_proposals_history_settings_and_recovery_paths(self):
        self.check(r'''
 S.view='map';render();
 assert(!/\[(web|api)\]/.test(main()) && main().includes('First list') && !main().includes('First list [Web screens]'),'Screens never show the internal ID and drop the code name when only one code has screens');
 document.querySelector('[data-scr="web::/items"]').click();
 assert(!pane().includes('· web') && pane().includes('Web screens'),'Inspector uses the display name');
 const reqRow=document.querySelector('[data-req]');assert(reqRow.innerText.includes(tr('테스트 연결 ')+'1'),'Tests are named, not a colour dot');
 const proposal={...S.system,nodes:[{...S.system.nodes[0],name:'Proposed worker'}]};
 S.branchDetails.dev['system.ai']=proposal;S.view='sys';render();
 assert(main().includes('First Worker') && !main().includes('Proposed worker'),'Written structure stays the default');
 document.querySelector('[data-proposal="1"]').click();
 assert(main().includes('Proposed worker') && main().includes(tr('AI 제안 · 기존 서비스 구성은 그대로')),'The AI proposal is viewable and labelled');
 document.querySelector('[data-proposal="0"]').click();assert(main().includes('First Worker'),'Back to the written structure');
 S.changes={last_refresh:'2026-10-01T00:00:00Z',entries:Array.from({length:14},(_,i)=>({at:'2026-09-'+String(10+i).padStart(2,'0')+'T00:00:00Z',since:'2026-09-01T00:00:00Z',repository:'api',branches:{},prs:[]}))};
 S.view='changes';render();
 assert($('olderChanges') && main().includes('API server'),'Older records are reachable and named');
 $('olderChanges').value='13';$('olderChanges').dispatchEvent(new Event('change'));assert(S.chi===13,'Choosing an older record');
 let refreshed=0;const original=doRefresh;doRefresh=async()=>{refreshed++;};
 renderSettings();$('settings-dialog').showModal();await $('saveRefresh').onclick();
 assert(refreshed===1 && !$('settings-dialog').open,'Save and refresh in one step');doRefresh=original;
 U.latest={version:'9.9.9',newer:true,notes:'',url:''};renderUpdates();
 assert(!$('startBannerUpdate'),'The banner never starts an update directly');
 $('viewRelease').click();assert($('release-dialog').open && $('installUpdate'),'The update starts from the dialog that explains the restart');$('release-dialog').close();
 U.latest={version:'9.9.9',newer:true,notes:'### 한국어\n\n- **굵게** 첫째 <img data-injected src=x onerror="document.body.dataset.injected=1">\n- 둘째\n\n이어진\n문단',url:''};renderUpdates();
 const notes=$('release-dialog').querySelector('.notes');
 assert(notes && notes.querySelector('h4')?.textContent==='한국어' && notes.querySelectorAll('li').length===2 && notes.querySelector('li b')?.textContent==='굵게' && notes.querySelector('p')?.textContent==='이어진 문단','Release notes show headings, lists and bold instead of Markdown text');
 assert(!notes.textContent.includes('###') && !notes.textContent.includes('**') && !notes.querySelector('img') && notes.textContent.includes('<img'),'Release notes stay escaped text');
 U.current='9.9.9';U.checked=true;U.failed=false;U.latest={version:'9.9.9',newer:false,notes:'',url:''};U.job={stage:'completed'};renderUpdates();
 const dialogText=$('release-dialog').textContent;
 assert(dialogText.includes(tr('새 버전을 설치했다.')) && !dialogText.includes(tr('지금 쓰는 버전이 최신이다.')),'A finished update is not also reported as no update');
 U.job=null;renderUpdates();assert($('release-dialog').textContent.includes(tr('지금 쓰는 버전이 최신이다.')),'Without a finished update the check result stays');
 S.agentPurpose='connection';S.agentPrompt='connection';S.connectionDiagnostic={feature:'detail',challenge:'x',fresh_server:{state:'ready'},registration:{state:'matches_app'},connection:{state:'verified'},handoff:'repair'};
 renderConnectionDiagnostic();assert($('backToMap') && $('copyConnectionRequest').className.includes('quiet'),'A verified connection leads back to the map');
 $('backToMap').click();assert(!$('backToMap') && S.agentPrompt===null,'Back to the map');
''')

    def test_analysis_code_choice_follows_the_current_project_and_code_scope(self):
        self.check(r'''
 const fb=fakeBundle;fakeBundle=n=>{const b=fb(n);if(n==='Second')b.project.repositories=[{...b.project.repositories[0],id:'web',name:'Second web'},{id:'pay',name:'Pay API',refs:{dev:'origin/release'},collected:true,commits:{dev:'eeeeeeee5555'},api_targets:[],layout:{}}];return b;};
 const choose=id=>{$('analyzeMap').click();$('analysisTarget').value=id;$('analysisTarget').dispatchEvent(new Event('change'));};
 choose('web');
 await applyAppCommand({action:'navigate',arguments:{project:'Second',repository:'',branch:'dev',view:'sys'}});
 $('analyzeMap').click();
 assert($('analysisTarget').value==='','A code chosen in another project is not carried over');
 assert(document.querySelector('[data-analysis-task="analysis_request"]').disabled,'Nothing can be requested before choosing a code here');
 calls.length=0;
 const prepared=await applyAppCommand({action:'prepare_analysis',arguments:{task:'analysis'}}).catch(e=>e.code);
 assert(prepared==='analysis_request_failed' && !calls.some(c=>c.command==='analysis_request'),'No request is sent with the previous project code');
 await applyAppCommand({action:'navigate',arguments:{project:'First',repository:'',branch:'dev',view:'sys'}});
 choose('web');await loadProject('First',false,'api');await loadProject('First',false,'');$('analyzeMap').click();
 assert($('analysisTarget').value==='','Changing the code scope clears the choice');
 choose('api');S.projectInfo.repositories=S.projectInfo.repositories.filter(r=>r.id!=='api');S.projectInfo.repositories.push({id:'ops',name:'Ops'});$('analyzeMap').click();
 assert($('analysisTarget').value==='' && document.querySelector('[data-analysis-task="analysis_request"]').disabled,'A code that is no longer connected cannot stay chosen');
''')

    def test_code_chips_show_why_they_need_attention_and_how_to_reanalyze(self):
        self.check(r'''
 const r=S.projectInfo.repositories;r[0].analysis={dev:{stale:true,unknown:['auth flow unread']}};render();
 const chips=$('repository-bar').querySelector('.chips');
 assert(chips.innerText.includes(tr('코드가 바뀌어 다시 분석해야 한다.')),'Stale analysis is named on the chip: '+chips.innerText);
 assert(chips.innerText.includes(tr('모르는 것 ')+'1') && chips.innerHTML.includes('auth flow unread'),'Unknowns are counted on the chip and listed in its tooltip');
 const again=document.querySelector('[data-reanalyze="web"]');
 assert(again && outside($('repository-bar')).includes(again.innerText),'The re-analysis action is outside the folded details');
 again.click();
 assert($('analysisTarget').value==='web' && document.querySelector('[data-analysis-task="analysis_request"]').className.includes('primary'),'It opens code analysis for that code');
''')

    def test_registration_problems_stay_visible_in_connection_diagnostics(self):
        self.check(r'''
 S.agentPurpose='connection';S.agentPrompt='connection';
 S.connectionDiagnostic={feature:'detail',challenge:'x',fresh_server:{state:'ready'},registration:{state:'app_moved_or_missing',command:'/old/python',server:'/old/mcp_server.py'},connection:{state:'different_server',missing:['impact']},handoff:'repair'};
 renderConnectionDiagnostic();
 assert(outside($('insp')).includes(connectionMessage('app_moved_or_missing')),'The registered path problem is not folded away');
 assert(outside($('insp')).includes(tr('AI 연결에 필요한 도구가 빠졌다.')),'Missing capability is not folded away');
 assert([...$('insp').querySelectorAll('details')].some(d=>d.textContent.includes('impact')),'Actual tool names stay in details');
 S.connectionDiagnostic={feature:'detail',challenge:'x',fresh_server:{state:'ready'},registration:{state:'different_path',command:'/a',server:'/b/mcp_server.py'},connection:{state:'verified'},handoff:'repair'};
 renderConnectionDiagnostic();
 assert(outside($('insp')).includes(connectionMessage('different_path')),'A different registered path is shown even when the live connection works');
 S.connectionDiagnostic.registration={state:'matches_app'};renderConnectionDiagnostic();
 assert($('registeredConnectionState').getAttribute('role')==='status' && !$('insp').querySelector('[role=alert]'),'Matching registration is a status, not a warning');
''')

    def test_program_detail_titles_cited_code_and_lists_its_folders(self):
        self.check(r'''
 const pm=M();const pn={id:'api::p9',name:'Worker',kind:'program',origin:'repo',what:'Runs jobs',code:['api/jobs'],uses:[],unknown:[],ev:[{file:'api/jobs/run.py',line:3,quote:'def run():',ok:true}]};
 S.system={...S.system,nodes:[...S.system.nodes,pn]};S.node='api::p9';
 let ph=sysInspector(pm);
 assert(ph.includes(tr('관련 코드')) && !ph.includes('<h4>'+tr('근거')+'</h4>') && ph.includes('def run():') && ph.includes('run.py:3'),'Cited program code is titled related code with its quoted line');
 assert(ph.includes(tr('코드가 들어 있는 저장소')) && ph.includes('jobs/'),'The code folders of the program are listed');
 pn.ev=[{file:'api/jobs/run.py',line:3,quote:'import x',ok:true,origin:'local_link'}];ph=sysInspector(pm);
 assert(ph.includes('<h4>'+tr('근거')+'</h4>'),'A local import line is titled evidence');
 const po={...pm,repositories:[pm.repositories?.[0] || {id:'api'}]};
 assert(!/data-url[^>]*>[^<]*: run\.py/.test(zed(po,'api/jobs/run.py',3)),'One code shows no code-name prefix');
 if(typeof AnalysisRun!=='undefined'){const ob=AnalysisRun.boardHtml;AnalysisRun.boardHtml=()=>'<div id="fakeBoard">board</div>';S.chatRequestOpen=undefined;S.agentPurpose='analysis';S.analysisRequest={state:'prepared'};S.agentPrompt='request';renderAgentPrompt();
  assert($('fakeBoard') && $('fakeBoard').checkVisibility() && !$('chatRequest').open && ($('fakeBoard').compareDocumentPosition($('chatRequest')) & Node.DOCUMENT_POSITION_FOLLOWING),'The board shows first without expanding and the chat request stays collapsed below');
  AnalysisRun.boardHtml=ob;S.agentPrompt=null;}
 S.view='focus';render();
 const pe=document.querySelector('[data-empty-reason]');
 assert(!S.dataModels?.length || pe===null || !/해요/.test(pe.textContent),'Empty reasons are plain sentences');
''')

    def test_app_generated_text_is_localized_but_user_data_is_not(self):
        self.check(r'''
 const links=[{from:'api::worker',to:'web::repository',label:'Configured API destination',sure:'doc',ev:[]},{from:'web::repository',to:'api::worker',label:'Configured API destination',sure:'code',ev:[{file:'x',line:1}]}];
 S.branchDetails.dev.system={...S.system,nodes:[...S.system.nodes,{id:'web::repository',name:'[Web screens] Web screens',kind:'repository',origin:'repo',what:'Repository · 3 screens',uses:[],ev:[],unknown:[]},{id:'web::copy',name:'Copy',kind:'program',what:'Repository · 9 screens',uses:[],ev:[],unknown:[]}],links};
 S.view='sys';S.sysLinesOpen=true;render();
 const text=main();
 if(S.lang==='ko'){assert(!text.includes('Repository · 3 screens') && text.includes('저장소 · 화면 3개'),'The generated code box is described in Korean');
  assert(text.includes('Configured API destination') && text.includes('요청을 보냄') && text.includes('연결 설정에서 지정'),'Only the generated connection label is translated and says it comes from the connection settings');}
 else assert(text.includes('Repository · screens: 3'),'The generated code box is described in English');
 assert(text.includes('Repository · 9 screens'),'User or AI written text is not rewritten');
 $('q').value=tr('요청을 보냄');$('q').dispatchEvent(new Event('input'));
 assert(document.querySelector('[data-search-result]'),'Search finds the translated connection label');
 $('q').value='';$('q').dispatchEvent(new Event('input'));
 S.changes={last_refresh:'2026-10-01T00:00:00Z',entries:[{at:'2026-10-01T00:00:00Z',since:'2026-09-24T00:00:00Z',repository:'web',branches:{},prs:[
  {number:7,title:'Docs',url:'https://example.invalid/7',base:'dev',kinds:[],screens:[],groups:['배포·CI'],programs:[],issues:[],files:1,author:'a',merged_at:'2026-10-01T00:00:00Z'},
  {number:8,title:'Items',url:'https://example.invalid/8',base:'dev',kinds:[],screens:[],groups:[],programs:['[api] Worker'],issues:[],files:1,author:'a',merged_at:'2026-10-01T00:00:00Z'}]}]};
 S.view='changes';S.listsOpen=true;render();
 assert(main().includes('[API server] Worker') && !main().includes('[api]'),'PR group names use code display names');
 if(S.lang==='en')assert(!/[가-힣]/.test(main()),'App-made PR places are translated: '+(main().split('\n').find(l=>/[가-힣]/.test(l))));
''')

    def test_branches_ahead_name_the_analyzed_version_instead_of_development(self):
        self.check(r'''
 S.status.branches=[{name:'feature/items',ahead_of_dev:3,author:'alice',age_days:2,screens:['web::/items']}];
 S.view='map';render();document.querySelector('[data-scr="web::/items"]').click();
 $('insp').querySelectorAll('details').forEach(d=>d.open=true);const line=[...$('insp').querySelectorAll('.row')].find(r=>r.innerText.includes('feature/items'))?.innerText || '';
 assert(line && !/개발|[Dd]evelopment/.test(line),'No development wording: '+line);
 assert(line.includes(versionName('dev')) && line.includes('3'),'The analyzed version is named: '+line);
''')

    def test_search_shows_data_by_display_and_code_names_without_changing_ids(self):
        self.check(r'''
 for(const query of ['API server','items · API','api::items']){
  $('q').value=query;$('q').dispatchEvent(new Event('input'));
  const hit=[...document.querySelectorAll('[data-search-result]')].map((el,i)=>[el,S._search[i]]).find(([,t])=>t.kind==='data');
  assert(hit,'Data is found by '+query);
  assert(hit[0].querySelector('.t').innerText==='items · API server','Data shows its display name: '+hit[0].innerText);
 }
 assert(controlTargets().some(t=>t.id==='data:api::items' && t.key==='api::items'),'App control IDs stay the same');
''')

    def test_request_names_are_not_cut_off_by_badges(self):
        self.check(r'''
 M().screens[0].actions[0].label='Cancel the reservation for the selected item';S.status.open_prs[0].files=['api/app/items.py'];
 S.view='map';render();document.querySelector('[data-scr="web::/items"]').click();
 const row=document.querySelector('[data-req]'),name=row.querySelector('.t');
 assert(row.querySelectorAll('.chip').length>=2,'The row has badges');
 assert(name.scrollWidth<=name.clientWidth+1,'The request name is fully visible at 1280: '+name.scrollWidth+'>'+name.clientWidth);
''')

    def test_python_import_graph_exposes_pinned_evidence_and_unknown_coverage(self):
        self.check(r'''
 const commit='ab'.repeat(20),origin='web',target='core/<index>.py',entry='entry.py';
 const many=Array.from({length:10},(_,i)=>({kind:'function',name:'work_'+i,line:i+1}));
 const index={repository:origin,commit,coverage:{candidate_files:3,indexed_files:2,skipped_files:1,unsupported_files:7,unresolved_imports:4,truncated:true},
  files:[{file:target,declarations:many},{file:entry,declarations:[]}],imports:[{file:entry,target,line:2}]};
 M().structure_indexes=[index,{...index,repository:'api',files:[],imports:[],coverage:{...index.coverage,indexed_files:0}}];
 S.view='sys';render();$('detailLists').open=true;$('moduleDetails').open=true;await wait();
 const graph=()=>$('moduleGraph'),label=(s)=>graph().innerText.includes(tr(s));
 assert($('moduleFile').value===entry && label('모듈 연결 (베타)') && graph().innerText.includes(commit.slice(0,12)),'A connected source and its pinned commit appear first');
 assert(['확인한 파일','건너뛴 파일','미지원 파일','대상 미확인 import','분석 한도 도달'].every(label),'Partial coverage and unresolved relationships are explicit');
 assert(graph().querySelector('a').textContent===entry+':2' && !graph().querySelector('index'),'Edge has a literal source coordinate and escaped target path');
 graph().querySelector('[data-module-neighbor]').click();
 assert($('moduleFile').value===target && graph().querySelector('[data-module-neighbor]').dataset.moduleNeighbor===entry,'Navigate through the edge in both directions');
 graph().querySelector('[data-module-page="declarations"]:not(:disabled)').click();
 assert(graph().innerText.includes('work_9') && !graph().innerText.includes('work_0'),'All declarations remain reachable');
 const sourceLink=[...graph().querySelectorAll('a[data-url]')].find(a=>a.textContent===target+':10');
 assert(sourceLink.dataset.url.includes('%3Cindex%3E.py:10'),'Working-copy evidence paths are URL encoded');
 $('moduleRepository').value='api';$('moduleRepository').dispatchEvent(new Event('change'));
 assert(!$('moduleFile') && label('확인한 파일'),'A repository without parsed files shows coverage only');
 assert(label('로컬 Python import'),'Old snapshots retain their original Python-only coverage');
 const mixed={...index,files:[{file:'app.js',language:'javascript',declarations:[]},{file:'types.ts',language:'typescript',declarations:[{name:'Task',kind:'interface',line:2}]}],imports:[{file:'app.js',line:1,target:'types.ts'}],
  coverage:{...index.coverage,candidate_files:2,indexed_files:2,languages:{javascript:{candidate_files:1,indexed_files:1},typescript:{candidate_files:1,indexed_files:1},python:{candidate_files:0,indexed_files:0},html:{candidate_files:3,indexed_files:3},ruby:{candidate_files:2,indexed_files:2}}}};
 mixed.service_flow={connections:[{method:'GET',path:'/users',client:{file:'app.js',line:3},evidence:[{file:'app.js',line:1}],server:{file:'server.py',line:8,function:''},mounts:[{file:'server.py',line:2}]},
  {basis:'declared_defaults',evidence:[{file:'settings.py',line:18}],method:'POST',path:'/jobs',client:{file:'app.js',line:4},server:{file:'server.py',line:10,function:'jobs'},mounts:[]},{basis:'path_template',method:'PATCH',path:'/jobs/{id}',server_path:'/jobs/:id',data_steps:[{operation:'write',model:'Job',file:'server.js',line:14,evidence:[{file:'server.js',line:14},{file:'server.js',line:15}]}],actions:[{element:'input',event:'onChange',handler:'toggle',file:'App.jsx',line:17,handler_line:5,import_line:1,call_line:7,client_definition:{file:'app.js',line:3}},{element:'button',event:'onClick',handler:'save',label:'Save <entry>',label_source:{file:'App.jsx',line:25},file:'App.jsx',line:26,handler_line:20,call_line:21,import_line:1,client_definition:{file:'app.js',line:3}}],client:{file:'app.js',line:5},server:{file:'server.js',line:11,function:'update'},mounts:[]}],coverage:{requests:4,routes:2,unresolved_requests:1}};
 M().structure_indexes=[mixed];render();$('moduleDetails').open=true;await wait();
 const http=()=>graph().querySelector('[data-http-flow]');
 assert($('flowFeature').options[0].textContent==='GET /users','Anonymous callbacks retain their verified HTTP identity');
 assert($('flowFeature').selectedOptions[0].textContent.includes('toggle') && $('httpConnection').value==='2','Proven UI actions come first');
 $('flowFeature').value='2.1';$('flowFeature').dispatchEvent(new Event('change'));
 const named=http().querySelector('[data-flow-actions] details');named.open=true;
 assert(named.querySelector('summary').textContent==='Save <entry>' && named.innerText.includes('App.jsx:25') && !named.querySelector('entry') && !named.innerText.includes('toggle'),'A proven label is escaped and links to its own source, with only the selected action visible');
 $('httpConnection').value='0';$('httpConnection').dispatchEvent(new Event('change'));
 assert(http().innerText.includes('GET /users') && http().innerText.includes('app.js:3') && http().innerText.includes('server.py:8') && http().innerText.includes('server.py:2'),'Matched HTTP flow exposes client, mount and handler evidence');
 assert(http().innerText.includes(tr('주소 선언')) && http().innerText.includes('app.js:1') && http().innerText.includes(tr('고정 fetch 주소 · 서버 경로 대조')) && !http().innerText.includes(tr('설정·클라이언트 기본값에서 일치')),'Literal match shows its basis');
 assert(!http().querySelector('[data-flow-storage]'),'Older snapshots never imply data access');
 assert(!http().querySelector('[data-flow-actions]'),'Older links without UI evidence show no action');
 assert(http().compareDocumentPosition(graph().querySelector('.module-neighbors:not(.http-flow)')) & Node.DOCUMENT_POSITION_FOLLOWING,'HTTP flow precedes module connections');
 $('httpConnection').value='1';$('httpConnection').dispatchEvent(new Event('change'));
 assert(http().innerText.includes(tr('설정·클라이언트 기본값에서 일치')) && http().innerText.includes('settings.py:18') && !http().innerText.includes(tr('고정 fetch 주소 · 서버 경로 대조')),'Default-based link shows its condition and evidence');
 assert(http().innerText.includes('server.py:10') && !http().innerText.includes('server.py:8') && http().innerText.includes(tr('대상 미확인 요청')+' 1'),'Changing the selected flow refreshes all evidence without hiding unresolved requests');
 $('flowFeature').value='2.0';$('flowFeature').dispatchEvent(new Event('change'));assert($('httpConnection').value==='2','Feature and endpoint selections agree');
 assert(http().innerText.includes(tr('매개변수가 한 경로 구간일 때 일치')) && http().innerText.includes('PATCH /jobs/{id}') && http().innerText.includes('/jobs/:id'),'Template match exposes its condition and both path forms');
 const storage=http().querySelector('[data-flow-storage]');assert(storage.innerText.includes(tr('모델 쓰기')) && storage.innerText.includes('Job') && [...storage.querySelectorAll('a')].map(a=>a.textContent).join(',')==='server.js:14,server.js:15','Server data access follows the handler with distinct citations');
 const action=http().querySelector('[data-flow-actions] details');action.open=true;
 assert([tr('입력 변경'),'toggle','input.onChange','App.jsx:17','App.jsx:5','App.jsx:1','App.jsx:7','app.js:3'].every(value=>action.innerText.includes(value)),'Event and intermediate call references lead into the selected request');
 assert(graph().innerText.includes('JavaScript 1/1') && graph().innerText.includes('TypeScript 1/1') && label('JS/TS 상대 경로 import·재내보내기') && !graph().innerText.includes('Python import'),'Mixed-language coverage names only languages present');
 const scopeHead=[...graph().querySelector('[data-module-coverage]').childNodes].filter(n=>n.nodeType===3).map(n=>n.textContent).join('');
 assert(scopeHead.includes('HTML') && scopeHead.includes('Ruby'),'The scope line names every language that was read, built-in or rule-read');
 assert(graph().innerText.includes('Ruby 2/2') && graph().innerText.includes('Ruby '+tr('읽기 규칙')),'A rule-read language is counted and named in the scope');
 assert(graph().querySelector('.module-neighbors').compareDocumentPosition(graph().querySelector('[data-module-coverage]')) & Node.DOCUMENT_POSITION_FOLLOWING,'Connections precede coverage detail');
 graph().querySelector('[data-module-neighbor]').click();assert(label('인터페이스') && $('moduleFile').value==='types.ts','Static JS to TS connection and TypeScript declaration');
 mixed.service_flow.feature_groups=[{resource:'/jobs',connection_indexes:[1,2]},{resource:'/users',connection_indexes:[0]}];render();$('moduleDetails').open=false;await wait();
 assert(!$('httpConnection') && !$('moduleDetails').open && graph().innerText.includes('/jobs'),'Refresh-only resource summaries precede collapsed details');
 graph().querySelector('[data-local-resource="/jobs"]').click();assert($('httpConnection').value==='2','Opening a resource selects its first evidenced UI action');
 $('httpConnection').value='0';$('httpConnection').dispatchEvent(new Event('change'));assert(graph().querySelector('[data-local-resource="/users"]').getAttribute('aria-pressed')==='true','Endpoint navigation switches resource and retains evidence');
 assert(!window.calls.some(c=>c.command==='analysis_run_start'),'Opening and navigating the structure never executes a model');
''')

    def test_what_it_does_shows_local_api_and_cli_evidence_without_screens(self):
        self.check(r'''
 window.mutateBundle=b=>{
   b.dev.screens=[];
   b.dev.structure_indexes=[{repository:'web',commit:'aaaaaaaa1111',files:[],imports:[],coverage:{indexed_files:0,candidate_files:0},
     cli_entries:Array.from({length:13},(_,i)=>({command:'tool-'+i,kind:'npm_bin',file:'package.json',line:4,target:'bin/task.js'})),
     service_flow:{connections:[],feature_groups:[],registered_routes:[{method:'GET',path:'/items',server:{file:'api.py',line:8,function:'list_items'}}],
       registered_route_groups:[{resource:'/items',registered_route_indexes:[0]}],coverage:{routes:1,requests:0}}}];
 };
 await doRefresh();S.workView=null;document.querySelector('#view [data-v="work"]').click();
 const graph=()=>$('map').querySelector('[data-work-features]');
 assert(S.view==='feat' && graph() && !$('regroup'),'What it does starts from verified local features without empty screen grouping');
 assert(!graph().querySelector('#registeredRoutes')?.open,'The route list starts closed');graph().querySelector('#registeredRoutes').open=true;
 assert(graph().querySelector('[data-registered-route]').innerText.replace(/\s+/g,' ').includes('GET /items') && graph().innerText.includes('tool-0'),'Current map includes both locally registered API and command');
 assert(graph().innerText.includes('list_items') && graph().innerHTML.includes('api.py:8'),'Handler and evidence can be inspected in place');
 graph().querySelector('[data-cli-page="1"]').click();
 assert(graph().innerText.includes('tool-12') && !$('moduleFile'),'CLI paging keeps the feature-only view');
 assert(!window.calls.some(c=>c.command==='analysis_run_start'),'Browsing evidenced features costs no AI call');
''')

    def test_repository_inventory_is_available_without_an_ai_structure(self):
        self.check(r'''
 S.branchDetails=null;S.system=null;S.proposal=null;S.view='sys';
 M().inventories=[{repository:'web',commit:'aaaaaaaa1111',files:2,directories:[['',1],['<sample>',1]]}];render();
 const box=$('map').querySelector('[data-inventory]');
 assert(box.querySelector('summary').textContent.includes(tr('Git 추적 파일')+' · 2'),'Tracked file count is visible');
 box.querySelector('summary').click();render();
 const expanded=$('map').querySelector('details[data-inventory][open]');assert(expanded,'Opening survives a renderer update');
 assert(expanded.innerText.includes('aaaaaaaa1111') && expanded.innerText.includes(tr('루트 디렉터리')),'The tree is pinned and root files are counted');
 assert(expanded.innerText.includes('<sample>') && !expanded.querySelector('sample'),'Names are escaped');
 assert(!window.calls.some(c=>c.command==='analysis_run_start'),'Inventory needs no model turn');
''')

    def test_code_expressions_are_not_button_text(self):
        self.check(r'''
 assert(!uiText(':') && !uiText("on ? 'Stop' : 'Start'") && !uiText('() => go()') && uiText('저장') && uiText('Save draft'),'Only screen text names a request');
''')

    def test_program_role_comes_from_screen_and_route_files_inside_its_code_folders(self):
        self.check(r'''
 const m={screens:[{repository:'web',source_file:'apps/shop/page.tsx'}],backend_routes:[{repository:'web',source_file:'apps/shop/api.py'},{repository:'api',source_file:'srv/items.py'}]};
 const n=(repository,code)=>({kind:'program',repository,code});
 assert(programRole(n('web',['apps/shop/']),m)==='screen','Screens in its folder make it a screen program');
 assert(programRole(n('api',['srv']),m)==='route','Only routes make it a route program');
 assert(programRole(n('api',['jobs']),m)==='back' && programRole(n('api',[]),m)==='back','Neither makes it a background program');
 assert(programRole(n('web',['srv']),m)==='back','A folder of the same name in another repository does not count');
 assert(programRole(n('web',['apps/sh']),m)==='back','A folder prefix must end at a slash');
 assert(programRole(n('api',['.']),m)==='route','The repository root covers every file of that repository');
''')

    def test_ai_structure_is_a_blueprint_of_role_bands(self):
        self.check(r'''
 S.branchDetails=null;S.proposal=null;S.view='sys';S.node=null;
 const node=(id,kind,name,code=[],uses=[])=>({id,repository:id.split('::')[0],kind,origin:kind==='copy'?'copy':'repo',name,what:'Does '+name,code,uses});
 S.system={nodes:[node('web::u','user','Shopper'),node('web::p1','program','[web] Screens',['apps/shop'],['web::x1']),node('api::p1','program','[api] Server',['srv']),
  node('api::p2','program','Worker',['jobs'],['web::x1']),node('api::s','store','Item table'),node('web::c','copy','Shared code')],
  links:[{from:'web::p1',to:'api::p1',label:'Item request',sure:true,ev:[]},{from:'api::p1',to:'api::p2',label:'Hand off',sure:'doc',ev:[]},{from:'api::p2',to:'api::s',label:'Save',sure:true,ev:[]}],
  externals:[{id:'web::x1',name:'Example AI',what:'Writes text'}],others:[],unknown:[]};
 const m=M();delete m._local;m.screens=[...m.screens,{...m.screens[0],path:'web::/shop',repository:'web',source_file:'apps/shop/page.tsx'}];
 m.backend_routes=[...m.backend_routes,{...m.backend_routes[0],path:'/shop',repository:'api',source_file:'srv/shop.py'}];
 S.projectInfo={...(S.projectInfo||{}),repositories:[{id:'web',name:'web'},{id:'api',name:'api'}]};render();
 const bands=()=>[...document.querySelectorAll('#sys > *')].map(e=>e.dataset.band||(e.hasAttribute('data-visibility')?'line':'?')).join(',');
 assert(bands()==='user,screen,line,route,back,store,copy,external','Bands in blueprint order with the visibility line under screens: '+bands());
 const inBand=k=>[...document.querySelectorAll(`#sys [data-band="${k}"] [data-node]`)].map(e=>e.dataset.node).join(',');
 assert(inBand('screen')==='web::p1' && inBand('route')==='api::p1' && inBand('back')==='api::p2' && inBand('store')==='api::s' && inBand('copy')==='web::c' && inBand('user')==='web::u','Each card sits in its role band');
 assert($('sys').querySelector('[data-visibility]').textContent===(S.lang==='en'?'Not visible to users below this line':'여기부터 사용자에게 보이지 않는다'),'The line says what it means');
 const z=document.querySelector('[data-band="screen"] .zone');assert(z.textContent===(S.lang==='en'?'Programs that show screens 1':'화면을 보여 주는 프로그램 1')+z.querySelector('.band-names').textContent,'Band title with count');
 assert(!document.querySelector('#sys svg, #sys path.wire, #sys .wn') && !$('map').querySelector('.legend-sample'),'No wires, badges or line samples without a selection');
 const count=n=>S.lang==='en'?n+(n>1?' links':' link'):'연결 '+n,cnt=id=>document.querySelector(`#sys [data-node="${id}"] [data-link-count]`)?.textContent;
 assert(cnt('api::p1')===count(2) && cnt('web::p1')===count(1) && !cnt('web::u'),'Link counts, none on unlinked cards');
 assert(document.querySelector('#sys [data-node="api::p1"] [data-card-repo]').textContent==='api','With two repositories each card names its repository');
 assert([...document.querySelectorAll('#sys .nm')].every(n=>!n.textContent.startsWith('[')),'Cards drop the [repository] prefix');
 const rows=()=>[...$('map').querySelectorAll('.sect .row .wn.inline')].map(e=>e.textContent).join(',');
 document.querySelector('#sys [data-node="api::p2"]').click();
 const ids=()=>[...document.querySelectorAll('#sys .card[data-node]')].map(e=>e.dataset.node).join(',');
 assert(S.node==='api::p2' && ids()==='api::p1,api::p2,api::s' && document.querySelector('[data-band="external"] .nm').textContent==='Example AI','Only the selected card, its neighbours in their own bands, and the externals it uses: '+ids());
 const linkRows=id=>[...document.querySelectorAll(`#sys [data-node="${id}"] [data-link-row]`)].map(e=>e.textContent.replace(/\s+/g,' ')).join('|');
 assert(linkRows('api::p1')==='2← Hand off' && linkRows('api::s')==='3→ Save' && !linkRows('api::p2') && !document.querySelector('[data-band="external"] .wn'),'Neighbours carry the numbered link with direction: '+linkRows('api::p1')+' / '+linkRows('api::s'));
 assert(rows()==='2,3' && !document.querySelector('#sys svg, #sys path.wire'),'The list keeps the same numbers; still no wires');
 assert(bands()==='route,back,store,external','Empty bands and the visibility line are left out: '+bands());
 document.querySelector('#sys .card.sel').click();
 assert(!S.node && ids()==='web::u,web::p1,api::p1,api::p2,api::s,web::c' && rows()==='1,2,3','Clicking the selected card again restores everything');
 m.repositories=[m.repositories[0]];S.system.nodes=S.system.nodes.filter(n=>n.kind!=='user');S.system.links=S.system.links.filter(l=>l.from!=='web::p1');
 m.screens=m.screens.filter(x=>x.path!=='web::/shop');render();
 assert(!document.querySelector('#sys [data-card-repo]'),'One repository: no repository text');
 assert(!document.querySelector('#sys [data-visibility]') && /^(route|back),/.test(bands()),'No people or screens: no visibility line: '+bands());
 S.system.nodes=[node('web::u','user','Shopper'),...S.system.nodes];render();
 assert(bands().startsWith('user,line,'),'No screens: the line sits right under people: '+bands());
''')

    def test_blueprint_bands_and_line_list_fold_and_keep_the_choice(self):
        self.check(r'''
 S.branchDetails=null;S.proposal=null;S.view='sys';S.node=null;S.bandOpen={};S.sysLinesOpen=false;
 const make=total=>{const nodes=Array.from({length:total-1},(_,i)=>({id:'api::p'+i,repository:'api',kind:i<3?'user':i<6?'store':'program',origin:'repo',name:'Zeta part '+i,what:'Does '+i,code:['jobs/'+i],uses:i===6?['api::x']:[]}));
  S.system={nodes,links:[{from:'api::p6',to:'api::p7',label:'Hand off',sure:true,ev:[]},{from:'api::p0',to:'api::p6',label:'Ask',sure:true,ev:[]}],externals:[{id:'api::x',name:'Example AI',what:'x'}],others:[],unknown:[]};};
 const m=M();delete m._local;S.projectInfo={...(S.projectInfo||{}),repositories:[{id:'api',name:'api'}]};
 const open=k=>document.querySelector(`#sys [data-band="${k}"]`).open,bands=()=>[...document.querySelectorAll('#sys > *')].map(e=>e.dataset.band||'line').join(',');
 const names=k=>{const e=document.querySelector(`#sys [data-band="${k}"] .band-names`);return getComputedStyle(e).display==='none'?'':e.textContent;};
 make(20);render();
 assert(['user','back','store','external'].every(open),'At the threshold (20 cards) every band starts open');
 assert(FOLD_OVER===20 && names('user')==='','Open bands show no name line');
 make(21);render();
 assert(['user','back','store','external'].every(k=>!open(k)),'Above the threshold every band starts folded');
 assert(names('user')==='Zeta part 0, Zeta part 1, Zeta part 2' && names('external')==='Example AI','A folded band names its cards on one line');
 const sum=getComputedStyle(document.querySelector('#sys [data-band="back"] > summary'));assert(sum.whiteSpace==='nowrap' && sum.textOverflow==='ellipsis','The name line is cut to one line');
 assert(bands()==='user,line,back,store,external','The visibility line stays between the same bands when folded: '+bands());
 const lines=$('sysLines');assert(lines && lines.tagName==='DETAILS' && !lines.open && lines.querySelector('summary').textContent===(S.lang==='en'?'Links: 2':'선 2개'),'The line list starts folded under its heading');
 document.querySelector('#sys [data-band="back"] > summary').click();lines.querySelector('summary').click();await wait();
 assert(S.bandOpen.back===true && S.sysLinesOpen===true,'Opening by hand is remembered');
 render();await wait();
 assert(open('back') && !open('user') && $('sysLines').open,'The choice survives a re-render');
 // Search and app control reach a card inside a folded band: selecting it opens its band.
 $('q').value='Zeta part 7';$('q').dispatchEvent(new Event('input'));$('q').dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',bubbles:true}));await wait();
 assert(S.node==='api::p7' && open('back') && document.querySelector('#sys .card.sel'),'Search opens the card in its band');
 S.node=null;render();
 const t=(await applyAppCommand({action:'targets',arguments:{}})).output.targets.find(t=>t.kind==='program' && t.key==='api::p0');
 assert(t,'A control target exists for the folded card');{const r=await applyAppCommand({action:'select',arguments:{project:S.project,repository:S.repository||'',branch:S.branch,target:t.id,revision:(await controlState()).revision}});await wait();
  assert(S.node==='api::p0' && open('user') && document.querySelector('#sys [data-node="api::p0"]').offsetHeight>0,'App control selects a card inside a folded band and shows it');}
 S.node=null;render();
 document.querySelector('#sys [data-node]')||0;S.node='api::p6';render();await wait();
 assert(['user','back','external'].every(open) && $('sysLines').open && S.bandOpen.user===undefined && S.bandOpen.back===true,'Selecting opens the related bands without changing the stored choice');
 document.querySelector('#sys .card.sel').click();await wait();
 assert(!S.node && !open('user') && open('back') && !open('store') && $('sysLines').open,'Deselecting returns each band to the stored choice or the default');
 $('sysLines').querySelector('summary').click();await wait();render();
 assert(!$('sysLines').open && S.sysLinesOpen===false,'Folding the list again is remembered');
''')

    def test_structure_shows_a_local_picture_before_analysis(self):
        self.check(r'''
 const idx=(repository,files,imports=[],routes=0)=>({repository,commit:'aaaaaaaa1111',version:1,coverage:{indexed_files:files.length,candidate_files:files.length,languages:{python:{indexed_files:files.length,candidate_files:files.length}}},
  files:files.map(file=>({file,language:'python',declarations:[]})),imports,service_flow:{connections:[],registered_routes:[],coverage:{routes,requests:0,unresolved_requests:0}}});
 S.branchDetails=null;S.proposal=null;S.view='sys';
 // Several codes: one card per code; a matched request between codes is a numbered line with its source line.
 S.system={nodes:[{id:'web::repository',repository:'web',kind:'repository',name:'[web] web',what:''},{id:'api::repository',repository:'api',kind:'repository',name:'[api] api',what:''}],links:[],externals:[],others:[],unknown:[]};
 let m=M();delete m._local;m.repositories=[{id:'web',path:'/fictional/web'},{id:'api',path:'/fictional/api'}];
 m.structure_indexes=[idx('web',['ui/app.py']),idx('api',['srv/main.py'],[],3)];m.inventories=[{repository:'web',commit:'aaaaaaaa1111',files:5,paths:['ui/app.py']},{repository:'api',commit:'aaaaaaaa1111',files:7,paths:['srv/main.py']}];
 m.cross_repository_connections=[{method:'GET',path:'/items',client:{repository:'web',commit:'aaaaaaaa1111',file:'ui/app.py',line:4},server:{repository:'api',commit:'aaaaaaaa1111',file:'srv/main.py',line:9}}];
 render();
 const sys=$('sys');assert(sys && sys.querySelectorAll('.card').length===2,'One card per connected code');
 const lead=$('map').querySelector('[data-local-system]');assert(lead && lead.textContent===tr('AI 분석 전 기본 구조') && !$('map').querySelector('p.lead'),'A chip says the picture is the basic one before AI analysis; no sentence describes the picture');
 assert(sys.innerText.includes(S.lang==='en'?'Server routes 3':'서버 경로 3개') && sys.innerText.includes(S.lang==='en'?'Files 7':'파일 7개'),'Cards carry plain counts');
 assert(main().includes('GET /items') && main().includes('app.py:4'),'The line is listed with its source line');
 const lists=$('detailLists');assert(lists && !lists.open,'Developer lists are folded under one section');
 assert(lists.querySelector('[data-inventory]') && !$('map').querySelector(':scope > details[data-inventory]'),'File lists sit inside the folded section');
 // A line from the connection settings without a matching request in code says so in plain words.
 S.system.links=[{from:'web::repository',to:'api::repository',label:'Configured API destination',sure:'doc',ev:[]}];m=M();delete m._local;m.cross_repository_connections=[];render();
 assert(main().includes(tr('요청을 보냄')) && main().includes(tr('연결 설정에서 지정')) && !main().includes(tr('문서로만 확인')),'A configured line names where it comes from');
 S.node='web';render();
 assert(document.querySelector('#sys path.wire.set') && $('map').querySelector('.legend-sample.set'),'Configured lines are drawn and listed apart from lines found in code');
 // One code: one card per kind of file in plain words, import lines between kinds.
 S.system={...S.system,nodes:[S.system.nodes[0]],links:[]};m=M();delete m._local;m.repositories=[{id:'web',path:'/fictional/web'}];m.cross_repository_connections=[];
 const paths=['srv/app.py','srv/jobs.py','models/item.py','web/page.html','README.md','tests/test_app.py','build.gradle','k8s/deploy.yml','.github/ci.yml'];
 m.structure_indexes=[idx('web',['srv/app.py','srv/jobs.py','models/item.py'],[{file:'srv/app.py',target:'models/item.py',line:2}])];m.inventories=[{repository:'web',commit:'aaaaaaaa1111',files:paths.length,paths}];
 render();
 const cards=[...$('sys').querySelectorAll('.card')].map(c=>c.querySelector('.nm').textContent);
 const names=S.lang==='en'?['Screens','Program code','Data','Tests','Documents','Other files']:['화면','프로그램 코드','데이터','테스트','문서','그 밖의 파일'];
 assert(JSON.stringify(cards)===JSON.stringify(names),'One card per kind of file, config and build files folded into one card: '+cards);
 assert($('sys').innerText.includes(S.lang==='en'?'Files 3':'파일 3개') && $('sys').innerText.includes('srv') && $('sys').innerText.includes('k8s'),'Cards name their largest folders');
 assert(main().includes(tr('가져다 씀')+' 1'),'An import between kinds is a line in plain words');
 // Inside the folded section each list is a titled panel with one sentence, and a folder shows how many files it holds.
 $('detailLists').open=true;const box=$('map').querySelector('[data-inventory]');assert(box.classList.contains('list-panel') && !box.querySelector('summary .panel-note'),'The file list opens without a caption');
 box.querySelector('summary').click();await new Promise(r=>setTimeout(r,10));const folder=$('map').querySelector('[data-inventory] [data-inventory-dir="srv"]');assert(folder && folder.parentElement.querySelector('[data-folder-files]').textContent==='2','Folders show their file counts');
 assert(!window.calls.some(c=>c.command==='analysis_run_start'),'The picture needs no model turn');
''')

    def test_structure_choice_resets_per_project_and_matches_app_control(self):
        self.check(r'''
 const fb=fakeBundle;fakeBundle=n=>{const b=fb(n);const proposal={...b.system,nodes:[{...b.system.nodes[0],name:n+' proposed'}]};b.branch_details.dev={...b.branch_details.dev,'system.ai':proposal};return b;};
 await loadProject('First',false,'');S.view='sys';render();
 document.querySelector('[data-proposal="1"]').click();
 let result=await applyAppCommand({action:'targets',arguments:{query:'proposed'}});
 assert(result.state.structure==='ai_proposal','App state says the AI proposal is shown');
 assert(result.output.targets.some(t=>t.kind==='program' && t.name==='First proposed'),'Targets come from the shown structure');
 assert(main().includes('First proposed'),'Reading targets keeps the shown structure');
 result=await applyAppCommand({action:'navigate',arguments:{project:'Second',repository:'',branch:'dev',view:'sys'}});
 assert(result.state.structure==='written' && main().includes('Second Worker') && !main().includes('Second proposed'),'Another project starts with its written structure');
 result=await applyAppCommand({action:'targets',arguments:{query:'Worker'}});
 assert(result.output.targets.some(t=>t.name==='Second Worker'),'Targets follow the written structure');
''')

    def test_partial_results_say_which_code_is_saved_and_which_is_waiting(self):
        # Like ai_extract.py, each code's analysis request expects both the map (analysis) and the structure (system).
        self.check(r'''
 $('analyzeMap').click();$('analysisTarget').value='*';$('analysisTarget').dispatchEvent(new Event('change'));
 document.querySelector('[data-analysis-task="analysis_request"]').click();await wait();
 assert(S.analysisRequest.requirements.length===4,'Two requirements per code');
 const fb=fakeBundle,saved={version:'new',commit:'aaaaaaaa1111'};let results={};
 fakeBundle=n=>{const b=fb(n);for(const r of b.project.repositories)r.results={dev:results[r.id] || {}};return b;};
 const shown=async()=>{await checkAnalysisResults();const p=$('analysisResultState').nextElementSibling;return p?.dataset.codes!==undefined?[...p.children].map(c=>c.textContent).join('\n'):'';};
 const line=(text,label)=>(text.split('\n').find(l=>l.startsWith(tr(label))) || '').slice(tr(label).length);
 results={web:{analysis:saved}};let text=await shown();
 assert(S.analysisRequest.state==='partial','The map of one code is saved');
 assert(!line(text,'결과가 저장된 저장소: ') && line(text,'일부 결과만 저장된 저장소: ')==='Web screens' && line(text,'결과를 기다리는 저장소: ')==='API server','A code is never both saved and waiting: '+text);
 results={web:{analysis:saved,system:saved}};text=await shown();
 assert(line(text,'결과가 저장된 저장소: ')==='Web screens' && !line(text,'일부 결과만 저장된 저장소: ') && line(text,'결과를 기다리는 저장소: ')==='API server','One code is complete: '+text);
 results={web:{analysis:saved,system:{...saved,proposal:true}},api:{analysis:{commit:'aaaaaaaa1111'}}};text=await shown();
 assert(S.analysisRequest.state==='proposal_partial' && line(text,'결과가 저장된 저장소: ')==='Web screens' && line(text,'결과를 기다리는 저장소: ')==='API server','A proposal and an earlier result keep their states: '+text);
 results={web:{analysis:saved,system:saved},api:{analysis:saved,system:{...saved,proposal:true}}};text=await shown();
 assert(S.analysisRequest.state==='proposal' && !line(text,'결과를 기다리는 저장소: ') && $('viewAnalysisResults'),'Everything saved shows the result: '+text);
 results={web:{analysis:{commit:'aaaaaaaa1111'},system:{commit:'aaaaaaaa1111'}},api:{analysis:{commit:'aaaaaaaa1111'},system:{commit:'aaaaaaaa1111'}}};await shown();
 assert(S.analysisRequest.state==='previous','Only earlier results are not reported as new');
''')

    def test_progress_status_is_neutral_and_cleared_when_the_scope_changes(self):
        self.check(r'''
 setStatus('boom',true);
 let release;window.holdAnalysis=new Promise(r=>release=r);
 const pending=requestAgentAction('analysis_request',{repository:'web'});await wait();
 assert($('analyzeMap').getAttribute('aria-busy')==='true' && $('status').textContent==='boom','Preparing shows on the pressed button, not in the status line: '+$('status').textContent);
 document.querySelector('#branch [data-b=main]').click();release();await pending;await wait();
 assert(!$('analyzeMap').getAttribute('aria-busy'),'Busy for an abandoned scope is cleared');
''')

    def test_windows_with_changed_input_ask_before_closing_and_empty_addresses_are_not_saved(self):
        self.check(r'''
 if($('guide').open)closeGuide('skipped');
 // Project editor: unchanged closes at once; a changed field asks; Keep editing keeps it; Discard and close closes.
 editProject(false);const d=$('project-dialog');d.showModal?.();
 $('cancelProject').click();await wait();assert(!d.open && !$('confirm-dialog').open,'An unchanged editor closes without asking');
 editProject(false);d.querySelector('[data-field="name"]').value='Renamed';
 d.dispatchEvent(new Event('cancel',{cancelable:true}));await wait();
 assert(d.open && $('confirm-dialog').open && document.activeElement===$('confirmKeep'),'Esc with changed input asks first, Keep editing focused');
 $('confirmKeep').click();await wait();assert(d.open && !$('confirm-dialog').open,'Keep editing keeps the editor');
 $('cancelProject').click();await wait();$('confirmGo').click();await wait();assert(!d.open,'Discard and close closes the editor');
 // An empty address on a new row is caught here, before any save call.
 editProject(true);const before=window.calls.filter(c=>c.command==='save_project').length;
 $('saveProject').click();await wait();
 const path=d.querySelector('[data-field="path"]'),hint=d.querySelector('.field-error');
 assert(window.calls.filter(c=>c.command==='save_project').length===before,'An empty address does not call save_project');
 assert(!hint.hidden && hint.textContent===tr('GitHub 주소나 저장소 폴더 위치를 적는다.') && path.classList.contains('invalid') && document.activeElement===path,'The empty field says what to enter and gets focus');
 assert($('projectName').placeholder===tr('비우면 첫 저장소 이름을 쓴다'),'The name field says an empty name uses the first repository');
 path.value='/fictional/new';path.dispatchEvent(new Event('input',{bubbles:true}));assert(hint.hidden && !path.classList.contains('invalid'),'Typing clears the hint');
 d.close();
 // Settings: a changed choice asks before closing; the missing time is said under the field.
 renderSettings();const st=$('settings-dialog');st.showModal();
 const time=st.querySelector('input[name=since][value=time]');time.checked=true;time.onchange();
 $('saveSt').click();await wait();
 assert(!$('sinceTimeError').hidden && $('sinceTimeError').textContent===tr('비교할 날짜와 시각을 고른다.') && !$('settingsError').textContent,'The missing time is said under its field');
 $('closeSettings').click();await wait();assert(st.open && $('confirm-dialog').open,'A changed setting asks before closing');
 $('confirmGo').click();await wait();assert(!st.open,'Discard and close closes settings');
''')

    def test_ai_connection_opens_at_once_and_a_failed_message_can_be_made_again(self):
        self.check(r'''
 if($('guide').open)closeGuide('skipped');
 let release;window.holdSetup=new Promise(r=>release=r);
 const opening=$('agent').onclick();await wait();
 assert($('insp').querySelector('.skeleton') && $('cpAgent').getAttribute('aria-busy')==='true' && $('insp').textContent.includes(tr('이 글을 작업하던 AI 채팅에 붙여 넣으면 AI가 앱에 연결한다.')),'The panel opens at once with a placeholder');
 release();await opening;await wait();
 assert(!$('insp').querySelector('.skeleton') && !$('cpAgent').getAttribute('aria-busy'),'The message replaces the placeholder');
 window.holdSetup=Promise.reject(Error('fictional setup failure'));window.holdSetup.catch(()=>{});
 await $('agent').onclick();await wait();
 const notice=$('insp').querySelector('.notice.fail');
 assert(notice && notice.textContent.includes(tr('AI에 보낼 글을 만들지 못했다.')) && $('retryAgentPrompt') && $('openConnectionDiagnostic'),'A failure says so with Try again and diagnostics');
 window.holdSetup=null;$('retryAgentPrompt').click();await wait(60);
 assert(!$('insp').querySelector('.notice.fail') && $('cpAgent'),'Try again makes the message');
''')

    def test_update_dialog_names_the_restart_and_a_failed_check_is_not_no_update(self):
        self.check(r'''
 U.latest={version:'9.9.9',newer:true,notes:'',url:'https://github.com/ganggangstone/where-were-we/releases/tag/v9.9.9'};U.checked=true;U.failed=false;renderUpdates();
 assert($('installUpdate').textContent===tr('앱을 닫고 업데이트') && $('menuButton').textContent===tr('메뉴')+' · '+tr('새 버전'),'The update button says the app closes; the menu says New version in words');
 U.failed=true;renderUpdates();
 const fail=$('release-dialog').querySelector('.notice.fail');
 assert(fail && fail.textContent.includes(tr('새 버전을 확인하지 못했다.')) && fail.compareDocumentPosition($('installUpdate'))&Node.DOCUMENT_POSITION_FOLLOWING,'A failed check is a failure notice above the buttons');
 U.busy=true;renderUpdates();assert($('checkRelease').getAttribute('aria-busy')==='true','Checking shows on its button');
 U.busy=false;U.failed=false;U.latest=null;renderUpdates();
''')

    def test_a_failed_chat_request_from_the_panel_stays_in_the_panel(self):
        self.check(r'''
 if($('guide').open)closeGuide('skipped');
 openAnalysisPanel();await wait();
 window.holdPlan=Promise.reject(Error('fictional plan failure'));window.holdPlan.catch(()=>{});
 await requestAgentAction('analysis_plan',{});await wait();window.holdPlan=null;
 const notice=$('insp').querySelector('.notice.fail');
 assert(notice && $('retryAgentAction') && !$('notices').querySelector('.notice') && S.agentPurpose==='analysis','The failure and Try again stay at the top of the panel');
 assert($('insp').querySelector('h2').nextElementSibling===notice,'The notice is right under the panel title');
''')

    def test_finishing_a_refresh_keeps_a_newer_code_selection(self):
        self.check(r'''
 let finishRefresh,finishRead;window.holdRefresh=new Promise(r=>finishRefresh=r);window.holdRead={repository:'api',promise:new Promise(r=>finishRead=r)};
 const refreshing=doRefresh();await wait();
 $('repository').value='api';$('repository').dispatchEvent(new Event('change'));await wait();
 finishRefresh();await wait();finishRead();await refreshing;await wait(50);
 assert(S.repository==='api' && $('repository').value==='api','The code chosen while refreshing stays selected: '+S.repository);
''')

    def test_a_failed_read_does_not_block_refreshing_the_shown_project(self):
        self.check(r'''
 const fb=fakeBundle,reads=()=>calls.filter(c=>c.command==='read_project' && c.args.project==='First').length;
 fakeBundle=n=>{if(n==='Second')throw Error('fictional read failure');return fb(n);};
 $('project').value='Second';$('project').dispatchEvent(new Event('change'));await wait();
 assert(S.project==='First' && $('notices').querySelector('[data-notice="open"] .notice.fail'),'The failed read is reported and First stays shown');
 assert($('project').value==='First','The project menu returns to the shown project: '+$('project').value);
 let before=reads();await doRefresh();await wait();
 assert(reads()>before && !$('status').textContent,'Refreshing the shown project reloads it and clears the progress: '+$('status').textContent);
 fakeBundle=n=>{if(window.failRead)throw Error('fictional code read failure');return fb(n);};
 window.failRead=true;$('repository').value='api';$('repository').dispatchEvent(new Event('change'));await wait();
 assert(S.repository==='' && $('repository').value==='','The code menu returns to the shown code: '+$('repository').value);
 window.failRead=false;before=reads();await doRefresh();await wait();
 assert(reads()>before && !$('status').textContent,'A failed code read does not block refreshing either: '+$('status').textContent);
''')

    def test_request_steps_sit_in_their_lanes_and_lists_fold_under_one_disclosure(self):
        self.check(r'''
 S.view='map';render();document.querySelector('[data-scr="web::/items"]').click();
 const row=document.querySelector('[data-req]'),key=row.dataset.req;
 const route=M().backend_routes.find(r=>row && requests(M(),'web::/items').some(x=>x.key===key && x.route===r)) || requests(M(),'web::/items')[0].route;
 route.flow={steps:[{lane:'서버',text:'Check the item',file:'a',line:1,quote:'q'},{lane:'저장소',text:'Save the item',file:'a',line:2,quote:'q'},{lane:'외부',text:'Tell the mailer',file:'a',line:3,quote:'q'}]};
 row.click();
 const steps=[...$('insp').querySelectorAll('.step[data-step]')];
 assert(steps.map(x=>x.className.match(/\bl(\d)\b/)[1]).join('')==='0123','Each step sits in its lane: '+steps.map(x=>x.className).join('|'));
 assert(steps.slice(1).every(x=>x.querySelector('.from')),'Each later step shows where it came from');
 const more=$('insp').querySelector('.detail details');assert(more && !more.open && more.querySelector('summary').textContent===tr('자세한 목록'),'Data names and linked code fold under one 「자세한 목록」');
 assert(!$('insp').querySelector('.detail > .flowline'),'No raw data chips above the fold');
 assert(steps.map(x=>x.querySelector('.n').textContent).join(',')==='1,2,3,4','Badges count the shown steps from 1: '+steps.map(x=>x.querySelector('.n').textContent));
 assert(!steps[0].querySelector('.tx .ai') && steps.slice(1).every(x=>x.querySelector('.tx .ai')),'Only the AI-written steps carry the AI underline');
 $('next').click();assert($('insp').querySelector('.detail .ctl span').textContent==='1/4' && steps[0].querySelector('.n').textContent==='1','The synthetic opening step counts as 1 and reads 1');
 for(let i=0;i<3;i++)$('next').click();assert($('insp').querySelector('.detail .ctl span').textContent==='4/4','The last step reads N/N');
 for(const lang of ['ko','en']){S.lang=lang;render();const legend=$('insp').querySelector('.detail .ctl .ai').parentElement;
   assert(legend.textContent===tr('AI 설명')+' '+tr('· 인용 코드 일치'),'The separator stays with the AI label: '+legend.textContent);}
''')

    def test_screen_steps_from_code_replace_the_opening_step_and_lanes_go_back_and_forth(self):
        self.check(r'''
 S.view='map';render();document.querySelector('[data-scr="web::/items"]').click();
 const row=document.querySelector('[data-req]');const route=requests(M(),'web::/items')[0].route;
 const at=(lane,text,line)=>({lane,text,file:'a',line,quote:'quoted line '+line});
 route.flow={steps:[at('화면','Press save',1),at('서버','Check the item',2),at('저장소','Save the item',3),at('서버','Answer',4),at('화면','Show the saved item',5)]};
 row.click();
 const steps=()=>[...$('insp').querySelectorAll('.step[data-step]')];
 assert(steps().map(x=>x.className.match(/\bl(\d)\b/)[1]).join('')==='01210','No opening step is added before a screen step: '+steps().map(x=>x.textContent).join('|'));
 assert(steps().slice(1).map(x=>x.querySelector('.from').textContent).join('')==='↘↘↙↙','Arrows follow the lane changes');
 const seen=[],into=Element.prototype.scrollIntoView;Element.prototype.scrollIntoView=function(o){seen.push([this.dataset.step,o&&o.block]);};
 const count=()=>$('insp').querySelector('.detail .ctl span').textContent;
 $('next').click();assert(count()==='1/5','The first shown step counts as 1: '+count());
 for(let i=0;i<4;i++)$('next').click();
 assert(S.step===4 && steps()[4].classList.contains('cur') && count()==='5/5','Stepping reaches the last screen step: '+S.step+' '+count());
 assert(seen.length===5 && seen.every(([n,b],i)=>n===String(i) && b==='nearest'),'Each step scrolls the active step into view: '+JSON.stringify(seen));
 $('prev').click();assert(seen.at(-1)[0]==='3','Stepping back scrolls too');
 assert(steps().map(x=>x.querySelector('.n').textContent).join('')==='12345','Badges match the counter');
 await applyAppCommand({action:'step',arguments:{index:5}});assert(S.step===4 && count()==='5/5' && seen.at(-1)[0]==='4','The step command takes the shown number and scrolls the step into view');
 for(const index of [0,6]){let refused=false;try{await applyAppCommand({action:'step',arguments:{index}});}catch(e){refused=true;}
   assert(refused || S.step===4,'The step command stops at the shown numbers: '+index);}
 Element.prototype.scrollIntoView=into;
 assert($('next').disabled,'Next is disabled at the last step');
 S.ev=0;render();assert($('insp').querySelector('.step[data-step="0"] .ev'),'The screen step shows its quoted code');
''')

    def test_request_detail_names_shared_data_by_display_name(self):
        self.check(r'''
 S.branchDetails.dev.system.nodes[0].tables=['api::items'];S.view='map';render();
 document.querySelector('[data-scr="web::/items"]').click();document.querySelector('[data-req]').click();
 $('insp').querySelectorAll('details').forEach(d=>d.open=true);const line=[...$('insp').querySelectorAll('.empty')].map(e=>e.innerText).find(t=>t.includes('First Worker')) || '';
 assert(line.includes('items · API server') && !line.includes('api::items'),'Directly accessed data uses its display name: '+line);
''')

    def test_a_failed_refresh_keeps_the_version_buttons_labelled(self):
        self.check(r'''
 window.failRefresh=true;await doRefresh();
 assert($('notices').querySelector('.notice.fail details')?.textContent.includes('fictional collection error'),'The failure is shown with its original text');
 const labels=[...document.querySelectorAll('#branch button')].map(b=>b.textContent);
 assert(labels.length===2 && labels[0].includes('HEAD') && labels[1].includes('v1.0'),'Version buttons keep their names: '+JSON.stringify(labels));
''')

    def test_switching_services_shows_a_placeholder_and_a_failed_switch_restores_the_shown_map(self):
        self.check(r"""
 let release;window.holdRead={repository:'',promise:new Promise(r=>release=r)};
 const opening=loadProject('Second');await wait();
 assert($('map').querySelector('.skeleton') && $('insp').querySelector('.skeleton'),'The old map is not left under the new name while reading');
 const chip=$('repository-bar').querySelector('[role=status]');
 assert(chip && chip.querySelector('.spin') && chip.textContent.includes('Second'),'The repository bar says what is opening: '+$('repository-bar').textContent);
 assert($('refresh').disabled,'Refresh does not start for the old service while another opens');
 release();await opening;await wait();
 assert(S.project==='Second' && !$('map').querySelector('.skeleton') && !$('repository-bar').querySelector('.spin'),'The placeholder goes once the service is read');
 window.holdRead=null;const fb=fakeBundle;fakeBundle=n=>{if(n==='First')throw Error('Unknown project First');return fb(n);};
 $('project').value='First';$('project').dispatchEvent(new Event('change'));await wait(60);
 const notice=$('notices').querySelector('[data-notice="open"] .notice.fail');
 assert(S.project==='Second' && $('project').value==='Second' && !$('map').querySelector('.skeleton') && $('map').textContent.trim(),'A failed switch draws the shown service again');
 assert(notice && notice.querySelector('.notice-line').textContent===tr('이 서비스를 찾지 못했다. 서비스 목록에서 다시 고른다.') && notice.querySelector('[data-open="First"]').textContent===tr('다시 시도'),'The failure says why in plain words and offers a retry: '+notice?.textContent);
 fakeBundle=fb;notice.querySelector('[data-open]').click();await wait(60);
 assert(S.project==='First' && !$('notices').querySelector('[data-notice="open"]'),'Retrying opens the service and clears the notice');
""")

    def test_a_refresh_running_elsewhere_is_shown_and_blocks_a_second_refresh(self):
        self.check(r"""
 window.mutateBundle=b=>{b.project.repositories[0].in_progress=true;};await reloadCurrent();await wait();
 const chip=[...$('repository-bar').querySelectorAll('.chips .chip')].find(c=>c.textContent.includes(tr('다른 곳에서 새로고침 중')));
 assert(chip && chip.querySelector('.spin') && !chip.classList.contains('warn'),'The repository says it is refreshing elsewhere, in a neutral chip');
 assert($('refresh').disabled && $('refresh').title===tr('다른 곳에서 새로고침 중'),'Refresh is off with the reason');
 const before=calls.filter(c=>c.command==='refresh').length;await doRefresh();
 assert(calls.filter(c=>c.command==='refresh').length===before,'No refresh starts while another holds the service');
 window.mutateBundle=null;const reads=calls.filter(c=>c.command==='read_project').length;window.dispatchEvent(new Event('focus'));await wait(60);
 assert(calls.filter(c=>c.command==='read_project').length>reads && !$('refresh').disabled,'Coming back to the window reads the state again and refresh returns');
""")

    def test_coming_back_while_another_refresh_runs_keeps_the_open_panel_selection_and_scroll(self):
        self.check(r"""
  window.mutateBundle=b=>{b.project.repositories[0].in_progress=true;};await reloadCurrent();await wait();
  S.view='sys';S.node='api::worker';S.chi=1;openAnalysisPanel();await wait();
  const panel=$('insp').innerHTML;assert(S.agentPrompt!==null && panel,'The analysis panel is open');
  $('insp').style.height='80px';$('insp').scrollTop=40;const top=$('insp').scrollTop;assert(top>0,'The panel scrolls in this check');
  const reads=calls.filter(c=>c.command==='read_project').length;window.dispatchEvent(new Event('focus'));await wait(60);
  assert(calls.filter(c=>c.command==='read_project').length>reads,'Coming back still reads the state of the other refresh');
  assert(S.agentPrompt!==null && S.agentPurpose==='analysis' && $('insp').innerHTML===panel,'The open panel stays open');
  assert(S.node==='api::worker' && S.chi===1,'The selected box and the changes position stay: '+S.node+' '+S.chi);
  assert($('insp').scrollTop===top,'The panel keeps its scroll: '+$('insp').scrollTop);
  window.mutateBundle=null;$('insp').style.height='';
""")

    def test_a_refresh_that_fetches_the_repositories_missed_on_save_clears_the_save_notice(self):
        self.check(r"""
  if($('guide').open)closeGuide('skipped');
  editProject(false);$('addRepository').click();[...document.querySelectorAll('[data-field="path"]')].at(-1).value='https://github.com/example/extra';
  window.failRefresh=true;$('saveProject').click();for(let i=0;i<80 && $('project-dialog').open;i++)await wait();await wait();window.failRefresh=false;
  const save=()=>$('notices').querySelector('[data-notice="save"] .notice.fail');
  assert(save() && save().textContent.includes(tr('연결을 저장했다. 새로고침하면 빠진 저장소를 다시 가져온다.')),'Saving with a repository that could not be fetched says so: '+$('notices').textContent);
  // Fetching another, already collected repository leaves the notice: the new one is still missing.
  await doRefresh('web');await wait();
  assert(save(),'A refresh of another repository keeps the notice');
  await doRefresh();await wait();
  assert(!save() && !$('notices').querySelector('[data-notice="save"]'),'A successful refresh of everything clears the notice');
""")

    def test_a_redrawn_failure_is_announced_once_and_a_busy_disabled_task_stays_off(self):
        self.check(r"""
  setNotice('refresh',refreshFailureNotice('fictional one'));
  const box=()=>$('notices').querySelector('[data-notice="refresh"] .notice');
  assert(box().getAttribute('role')==='alert','A new failure is announced');
  setNotice('refresh',refreshFailureNotice('fictional one'));
  assert(box() && !box().hasAttribute('role'),'Drawing the same failure again does not announce it again');
  setNotice('refresh',noticeHtml({title:tr('새 지도를 가져오지 못했다.'),line:'other'}));
  assert(box().getAttribute('role')==='alert','A changed failure is announced');setNotice('refresh',null);
  // The change explanation task is off until an explanation can be made; a job that ends must not turn it on.
  S.briefings={};pendingActions.add('briefing_request');openAnalysisPanel();await wait();
  const task=()=>document.querySelector('[data-analysis-task="briefing_request"]');
  assert(task() && task().disabled && !task().dataset.busyOff,'A busy task that has a reason to be off is not marked to turn back on');
  pendingActions.delete('briefing_request');renderPendingActions();
  assert(task().disabled,'It stays off when the job ends');
""")

    def test_refresh_runs_once_shows_progress_on_its_buttons_and_explains_a_lock(self):
        self.check(r"""
 let finish;window.holdRefresh=new Promise(r=>finish=r);
 const first=doRefresh();await wait();doRefresh();$('refresh').click();await wait();
 assert(calls.filter(c=>c.command==='refresh').length===1,'Pressing again while refreshing does not start a second refresh');
 assert($('refresh').getAttribute('aria-busy')==='true' && $('refresh').textContent===tr('새로고침 중…') && $('refresh').disabled && !$('status').textContent,'The button says it is refreshing; no extra status line');
 finish();await first;window.holdRefresh=null;await wait();
 assert(!$('refresh').disabled && !$('refresh').hasAttribute('aria-busy') && $('refresh').textContent==='↻ '+tr('새로고침'),'The button returns after the refresh');
 const lock=Promise.reject('This project is already being updated; try again after it finishes');lock.catch(()=>{});window.holdRefresh=lock;
 await doRefresh();await wait();window.holdRefresh=null;
 const notice=$('notices').querySelector('[data-notice="refresh"] .notice.fail');
 assert(notice && notice.querySelector('.notice-line').textContent===tr('다른 새로고침이나 분석이 이 서비스를 쓰고 있다. 끝난 뒤 다시 시도한다.'),'A lock is explained in plain words: '+notice?.textContent);
 const chips=[...$('repository-bar').querySelectorAll('.chips .chip.warn:not(#statusCount)')].map(c=>c.textContent);
 assert(chips.length===2 && chips.every(t=>t.endsWith(tr('이전 지도 표시 중')) && !t.includes(tr('새 지도를 가져오지 못했다'))),'The chips say the previous map is shown without repeating the notice: '+chips);
 const retry=notice.querySelector('[data-refresh]');assert(retry && retry.textContent===tr('다시 시도'),'The notice offers a retry');
 retry.click();await wait(60);
 assert(!$('notices').querySelector('[data-notice="refresh"]') && !$('repository-bar').querySelector('.chips .chip.warn'),'A successful retry clears the notice and the chips');
""")

    def test_normal_chips_are_neutral_without_the_commit_and_a_missing_map_disables_analysis(self):
        self.check(r"""
 const chips=[...$('repository-bar').querySelectorAll('.chips .chip:not(#statusCount)')];
 assert(chips.length===2 && chips.every(c=>!c.classList.contains('ok') && !c.classList.contains('warn') && !/aaaaaaaa|cccccccc/.test(c.textContent)),'Normal chips are neutral and show no commit: '+chips.map(c=>c.className+' '+c.textContent));
 assert(!$('analyzeMap').disabled,'Analysis is available with a map');
 window.noMap=true;window.mutateBundle=b=>{for(const r of b.project.repositories){r.collected=false;r.commits={};}};await reloadCurrent();await wait();
 assert($('analyzeMap').disabled && $('analyzeMap').title===tr('지도를 만든 뒤 분석할 수 있다.'),'Without a map analysis is off with the reason');
 assert(!$('openConnections') && $('map').querySelectorAll('button').length===1 && $('firstRefresh').dataset.refresh==='','The empty map offers only building the map');
 const names=[...$('repository-bar').querySelectorAll('.chips .chip:not(#statusCount)')].map(c=>c.textContent);
 assert(names.join('|')==='Web screens|API server','When the body says there is no map the chips only name the repositories: '+names);
 let finish;window.holdRefresh=new Promise(r=>finish=r);$('firstRefresh').click();await wait();
 assert($('firstRefresh').getAttribute('aria-busy')==='true' && $('refresh').getAttribute('aria-busy')==='true','Building the map shows progress on both buttons');
 finish();await wait(60);window.holdRefresh=null;
""")

    def test_changes_warnings_group_by_cause_and_only_failures_are_orange(self):
        self.check(r"""
 window.mutateBundle=b=>{b.briefings={dev:{[S.lang]:{state:'not_analyzed',warnings:[{repository:'web',code:'comparison_changed'},{repository:'api',code:'comparison_changed'},{repository:'api',code:'collection_failed'}]}}};};
 await reloadCurrent();S.view='changes';render();
 const notices=[...$('map').querySelectorAll('.briefing-warnings .notice')];
 assert(notices.length===2,'One line per cause: '+notices.map(n=>n.textContent).join(' | '));
 const moved=notices.find(n=>n.classList.contains('info'));
 assert(moved && moved.textContent.includes('Web screens, API server') && moved.querySelector('[data-refresh]'),'The same cause lists both repositories once with a refresh');
 assert(notices.filter(n=>n.classList.contains('fail')).length===1,'Only the collection failure is a failure notice');
""")

    def test_a_first_service_that_cannot_open_can_still_edit_its_repositories(self):
        self.check(r"""
 window.failRead=true;S.project=null;S.projectInfo=null;await loadProject('First');
 assert($('map').querySelector('h2').textContent.includes('First') && $('reloadProject').classList.contains('primary'),'The failure keeps reload as the main action');
 const edit=$('editFailedProject');assert(edit && !edit.classList.contains('primary') && edit.textContent===tr('연결한 저장소 수정'),'A secondary button edits the repositories of that service');
 edit.click();await wait();
 const d=$('project-dialog'),paths=[...d.querySelectorAll('[data-field="path"]')].map(i=>i.value);
 assert(d.open && $('projectName').value==='First' && $('projectName').disabled && paths.join()==='/fictional/wrong/web,/fictional/wrong/api','The existing editor opens with the saved addresses although no service is open');
 assert(window.calls.some(c=>c.command==='read_configuration' && c.args.project==='First') && !window.calls.some(c=>['save_project','refresh'].includes(c.command)),'Opening reads the saved settings only');
 d.querySelector('[data-field="path"]').value='/fictional/right/web';window.failRead=false;$('saveProject').click();for(let i=0;i<50 && d.open;i++)await wait();
 const saved=JSON.parse(window.calls.find(c=>c.command==='save_project').args.configuration);
 assert(saved.repositories.map(r=>r.id).join()==='web,api' && saved.repositories[0].path==='/fictional/right/web' && S.project==='First','Saving keeps both repositories, fixes the address and opens the service');
 window.failRead=true;S.project=null;S.projectInfo=null;await loadProject('Second');window.failConfig=true;$('editFailedProject').click();await wait();
 assert(!$('project-dialog').open && $('notices').querySelector('.notice.fail').textContent.includes(tr('연결 설정을 읽지 못했다.')),'A failed settings read is said at the top, with no dialog');
""")

    def test_startup_without_a_service_list_offers_reload_and_keeps_app_control(self):
        self.check(r"""
 assert(window.appControlReady,'App control still starts');
 assert($('map').querySelector('h2').textContent===tr('서비스 목록을 읽지 못했다.') && $('reloadProject') && $('map').querySelector('details').textContent.includes('fictional list failure'),'The list failure is explained with reload and details');
 assert([...document.querySelectorAll('#view button')].every(b=>b.disabled && b.title===tr('서비스를 연 뒤 쓸 수 있다.')) && $('refresh').disabled,'Views and refresh are off with the reason');
 assert($('subview').hidden,'The second row of view tabs is not shown before a service opens');
""",query='&empty=1&listFail=1')
        self.check(r"""
 assert($('project').hidden && $('view').hidden && $('refresh').hidden && !$('project').options.length,'With no service the selector, views and refresh are hidden and there is no empty option');
 assert($('map').querySelector('h2').textContent===tr('저장소 연결하기') && $('map').querySelector('.empty-line').textContent===tr('저장소를 연결하면 화면·서버·데이터가 어떻게 이어지는지 지도로 보여 준다.'),'The empty state says what the app does');
""",query='&empty=1')

# Repeated analysis requests: returning to the app reads the copied request's saved results by itself. Reads are faked; no AI runs.
AUTO=r"""
 const reads=()=>window.calls.filter(c=>c.command==='read_project').length,plans=()=>window.calls.filter(c=>c.command==='analysis_plan').length;
 const back=async(ms=80)=>{window.dispatchEvent(new Event('focus'));await wait(ms);};
 const pins={web:{commit:'aaaaaaaa1111',configuration:'c'}},tasks=[{repository:'web',task:'analysis',before:null,commit:'aaaaaaaa1111'}];
 const pending=()=>{window.planResult={tasks,blocked:[],requirements:tasks,pins,up_to_date:false,handoff:'plan'};};
 const done=()=>{window.planResult={tasks:[],blocked:[],requirements:[],pins,up_to_date:true};};
 const copied=async()=>{pending();await requestAgentAction('analysis_plan');await $('cpAgent').onclick();assert(S.analysisRequest.copied && S.analysisRequest.state==='prepared','A copied request is pending');};
 RESULT_RETRY_MS=30;
"""
class AutoRead(unittest.TestCase):
    def setUp(self):
        if not CHROME.exists():self.skipTest('Chrome is required')
    def check(self,checks):assert_both_languages(self,AUTO+checks)

    def test_returning_to_the_app_reads_the_copied_request_without_clicking(self):
        self.check(r"""
 await copied();const n=reads();done();
 // Account problems and refusals of the board's analysis sit at the top of the panel (F18), so no collapsed 「자동 분석」 holds them.
 assert(!$('automaticAnalysis') && !$('startAppAnalysis'),'The map starts only from the board; nothing waits in a collapsed option');
 const refresh=$('checkAnalysisResults');
 assert(refresh.getClientRects().length && refresh.classList.contains('primary') && refresh.textContent===tr('결과 확인'),'After copying the visible next action refreshes saved results');
 assert($('insp').querySelector('h2').compareDocumentPosition($('cpAgent')) & Node.DOCUMENT_POSITION_FOLLOWING,'The copy-to-chat path sits below the panel top');
 await back();
 assert(S.analysisRequest.state==='saved' && reads()===n+1,'Focus read the saved result: '+S.analysisRequest.state);
 assert(pane().includes(tr('결과 저장됨')) && $('viewAnalysisResults'),'The panel shows the saved state and the result button');
 assert($('checkAnalysisResults'),'The manual check stays as a recovery path');
 await back();assert(reads()===n+1,'A saved request is not read again');
 document.dispatchEvent(new Event('visibilitychange'));await wait(60);assert(reads()===n+1,'Nor on visibility');
 assert(!window.calls.some(c=>['refresh','analysis_request','make_system','suggest_groups','briefing_request'].includes(c.command)),'Reading never collects or analyzes');
""")

    def test_manual_automatic_and_control_reads_of_one_request_do_not_overlap(self):
        self.check(r"""
 await copied();const n=reads();done();
 window.holdRead={repository:S.repository,promise:new Promise(r=>window.releaseRead=r)};
 const manual=checkAnalysisResults();await wait();
 window.dispatchEvent(new Event('focus'));document.dispatchEvent(new Event('visibilitychange'));
 const control=applyAppCommand({action:'read_results',arguments:{}});await wait(40);
 assert(reads()===n+1 && S.analysisRequest.state==='checking','One read serves every caller while it runs');
 window.releaseRead();window.holdRead=null;await manual;const report=await control;
 assert(S.analysisRequest.state==='saved' && report.output.state==='saved' && reads()===n+1,'All callers see the one finished read');
""")

    def test_nothing_is_read_without_a_copied_pending_request_in_the_same_context(self):
        self.check(r"""
 pending();await requestAgentAction('analysis_plan');let n=reads();
 await back();assert(reads()===n,'A request that was not copied is not read');
 await $('cpAgent').onclick();done();
 setLanguage(S.lang==='ko'?'en':'ko');await back();assert(reads()===n,'Another language is not this request');setLanguage(S.lang==='ko'?'en':'ko');
 S.branch='main';await back();assert(reads()===n,'Another version is not this request');S.branch='dev';
 S.analysisRequest.state='stale';await back();assert(reads()===n,'A stale request is never read');
 S.analysisRequest.state='up_to_date';await back();assert(reads()===n,'Nothing to wait for');
 S.analysisRequest.state='blocked';await back();assert(reads()===n,'A blocked request waits for a new one');
 S.analysisRequest=null;await back();assert(reads()===n,'No request, no read');
""")

    def test_reading_on_return_keeps_the_view_the_user_moved_to(self):
        self.check(r"""
 await copied();done();
 document.querySelector('#view [data-v="sys"]').click();assert(S.view==='sys' && !$('checkAnalysisResults'),'The user browsed elsewhere');
 await back();
 assert(S.analysisRequest.state==='saved','The result was still read');
 assert(S.view==='sys' && !$('checkAnalysisResults') && !pane().includes(tr('AI에 보낼 글 복사')),'The right panel was not taken over');
 assert($('analyzeMap').innerText===tr('분석하기'),'The chat result stays in the panel, not on the Analyze button');
""")

    def test_a_late_read_after_a_context_change_is_dropped_and_does_not_leave_the_request_checking(self):
        self.check(r"""
 await copied();const request=S.analysisRequest;done();
 window.holdPlan=new Promise(r=>window.releasePlan=r);
 await back(30);assert(request.state==='checking','The second plan read is in flight');
 const other=S.lang==='ko'?'en':'ko';setLanguage(other);window.releasePlan();window.holdPlan=null;await wait(60);
 assert(request.state!=='saved' && request.state!=='checking','A read that outlived its context applies nothing and does not stay checking: '+request.state);
 setLanguage(other==='ko'?'en':'ko');const n=reads();
 await back();assert(S.analysisRequest===request && request.state==='saved' && reads()===n+1,'Back in its context the request can be read again');
""")

    def test_errors_partial_results_and_changed_code_keep_their_state_and_stop_retrying(self):
        self.check(r"""
 await copied();done();window.failRead=true;
 await back();const n=reads();
 assert(S.analysisRequest.state==='error' && pane().includes(tr('결과를 읽지 못했다.')) && $('checkAnalysisResults') && !$('checkAnalysisResults').disabled,'A failed read shows the error with the manual retry');
 await wait(200);assert(reads()===n,'No timed retry after an error');
 window.failRead=false;pending();
 await back();const m=reads();
 assert(S.analysisRequest.state==='missing','The AI has not saved yet');
 await wait(300);assert(reads()>m && reads()<=m+RESULT_RETRIES,'A few timed retries while waiting, then they stop: '+(reads()-m));
 const after=reads();await wait(150);assert(reads()===after,'Retries are bounded');
 done();await back();assert(S.analysisRequest.state==='saved','The next return completes it');
 await copied();window.planResult={tasks:[],blocked:[],requirements:[],pins:{web:{commit:'newer',configuration:'c'}},up_to_date:true};
 await back();assert(S.analysisRequest.state==='stale','Changed code is stale, never saved');
 const s=reads();await wait(150);assert(reads()===s,'A stale request is not retried');
""")

    def test_the_general_reader_stays_out_of_the_first_run_guide(self):
        self.check(r"""
 await copied();done();
 $('guideOpen').click();assert($('guide').open,'The guide is open');const n=reads();
 await back();await wait(100);
 assert(reads()===n && S.analysisRequest.state==='prepared','While the guide is open only its own reader may read');
 closeGuide();await back();assert(S.analysisRequest.state==='saved','After the guide closes the request is read');
""")

    def test_a_control_read_reports_only_the_request_of_the_current_language(self):
        self.check(r"""
 await copied();done();await back();assert(S.analysisRequest.state==='saved','Saved in the first language');
 const other=S.lang==='ko'?'en':'ko';setLanguage(other);
 const report=await applyAppCommand({action:'read_results',arguments:{}});
 assert(report.output.state==='no_request' && report.output.scope.lang===other,'A saved request of another language is not reported as current: '+JSON.stringify(report.output));
 setLanguage(other==='ko'?'en':'ko');await copied();window.holdPlan=new Promise(r=>window.releasePlan=r);
 const control=applyAppCommand({action:'read_results',arguments:{}});await wait(30);
 setLanguage(other);window.releasePlan();window.holdPlan=null;
 let code=null;try{await control;}catch(e){code=e.code;}
 assert(code==='context_changed' && S.analysisRequest.state==='prepared','A language switch during the read is a context change, not a saved state: '+code);
 setLanguage(other==='ko'?'en':'ko');done();await back();assert(S.analysisRequest.state==='saved','Back in its language the request is still readable');
""")

    def test_a_control_read_that_outlives_a_project_reload_is_a_context_change(self):
        self.check(r"""
 await copied();done();window.holdPlan=new Promise(r=>window.releasePlan=r);
 const control=applyAppCommand({action:'read_results',arguments:{}});await wait(30);
 await loadProject('Second');await loadProject('First');
 window.releasePlan();window.holdPlan=null;
 let code=null;try{await control;}catch(e){code=e.code;}
 assert(code==='context_changed' && S.analysisRequest.state!=='saved','A read started before reloading does not confirm a saved state: '+code+' '+S.analysisRequest.state);
""")

    def test_a_failed_automatic_read_updates_the_header_without_taking_over_the_view(self):
        self.check(r"""
 await copied();done();
 document.querySelector('#view [data-v="sys"]').click();assert(S.view==='sys' && S.agentPrompt==null,'The user browsed elsewhere');
 window.failRead=true;await back();const n=reads();
 assert(S.analysisRequest.state==='error','The read failed');
 assert($('analyzeMap').innerText===tr('분석하기'),'The chat read failure stays off the Analyze button: '+$('analyzeMap').innerText);
 assert(S.view==='sys' && S.agentPrompt==null && !$('checkAnalysisResults'),'The view and the right panel are kept');
 await wait(200);assert(reads()===n,'No retry storm after the error');
""")


class UxWriting(unittest.TestCase):
    '''Regressions for the 2026-10-21 novice UX writing review: behaviour, not individual labels.'''
    def setUp(self):
        if not CHROME.exists():self.skipTest('Chrome is required')
    def check(self,checks,query=''):assert_both_languages(self,checks,query)

    def test_briefing_shows_problem_and_change_and_counts_unknown_fields_separately_from_both_periods(self):
        self.check(r'''
 const value=(t,u=false)=>({text:t,unknown:u,evidence:[]});
 const card={title:'Fictional change',merge:'merged',prs:[{repository:'web',number:42,url:'https://example.invalid/pull/42',branch:'feature/a',base:'main',issues:[]}],terms:[{term:'Ref',explanation:value('Fictional term')}]};
 for(const k of ['problem','why','before','after','resolution','impact','recovery','remaining'])card[k]=value('Known '+k);
 card.why=value('Unknown why',true);card.remaining=value('Unknown remaining',true);
 S.briefings={dev:{[S.lang]:{state:'saved',warnings:[],result:{cards:[card],pr_count:1,branch:'dev',unknown:[],input:{repositories:[{id:'web',since:'2026-09-01T00:00:00Z',at:'2026-09-20T00:00:00Z',refs:{dev:'HEAD'},commits:{from:'aaaa1111',to:'bbbb2222'}}]}}}}};
 S.changes={last_refresh:'2026-10-01T00:00:00Z',entries:[{at:'2026-10-01T00:00:00Z',since:'2026-09-24T00:00:00Z',repository:'web',branches:{},prs:[]}]};
 S.view='changes';render();
 const text=outside($('map')),summaries=[...$('map').querySelectorAll('summary')];
 assert(text.includes('Fictional change') && text.includes('Known after'),'Each card shows its title and one line of what changed');
 assert(!text.includes('Known problem') && !text.includes('Unknown why') && !text.includes('Unknown remaining') && !text.includes('Known before') && !text.includes('#42'),'Problem text, other fields and PR links are folded');
 assert(text.includes(tr('미확인')+' 2'),'Unknown fields have a visible count');
 const more=$('map').querySelector('.change-details');
 assert(more && more.textContent.includes('Known problem') && more.textContent.includes('#42') && more.textContent.includes('Known before') && more.textContent.includes('Unknown remaining') && more.textContent.includes('Fictional term'),'Details, unknown fields and terms retained together');
 assert(!$('map').querySelector('details details'),'Details and evidence never require nested disclosures');
 assert(text.includes(when('2026-09-01T00:00:00Z')) && text.includes(when('2026-09-20T00:00:00Z')),'Explanation period is visible: '+text);
 assert(text.includes(tr('새로고침 기록 구간')) && text.includes(when('2026-09-24T00:00:00Z')),'Selected refresh history period is shown separately');
 assert(!text.includes('aaaa1111'),'Commit provenance stays folded');
 S.changes.last_results=[{repository:'web',at:'2026-10-27T01:47:00Z',since:'2026-10-26T00:00:00Z',changed:false,scope:'basic'}];render();assert(outside($('map')).includes(when('2026-10-27T01:47:00Z')) && outside($('map')).includes(tr('선택한 기준 이후 달라진 것 없음')),'Latest no-change refresh remains visible beside historical records');
''')

    def test_request_detail_still_opens_after_the_changes_screen_rendered_a_briefing(self):
        self.check(r'''
 const value=t=>({text:t,unknown:false,evidence:[]});
 const card={title:'Fictional change',merge:'merged',prs:[],terms:[]};
 for(const k of ['problem','why','before','after','resolution','impact','recovery','remaining'])card[k]=value('Known '+k);
 S.briefings={dev:{[S.lang]:{state:'saved',warnings:[],result:{cards:[card],pr_count:0,branch:'dev',unknown:['Fictional unknown'],input:{repositories:[{id:'web',since:'2026-09-01T00:00:00Z',at:'2026-09-20T00:00:00Z',refs:{dev:'HEAD'},commits:{from:'aaaa1111',to:'bbbb2222'}}]}}}}};
 S.view='changes';render();S.briefings.dev[S.lang].result.cards=[card,card,card];render();const tops=[...$('map').querySelectorAll('.change-card')].slice(0,2).map(c=>c.getBoundingClientRect().top);assert(tops[0]===tops[1],'Both card columns start level: '+tops);assert(main().includes('Fictional change'),'Briefing rendered');
 S.view='map';S.sel='web::/items';render();
 $('insp').querySelector('[data-req]').click();await wait();
 assert(typeof detail==='function' && !window.errors.length,'Request detail opens after the changes screen: '+window.errors.join(' | '));
''')

    def test_changes_say_plainly_when_the_explanation_exists_only_in_the_other_language(self):
        self.check(r'''
 const other=S.lang==='en'?'ko':'en',value=t=>({text:t,unknown:false,evidence:[]});
 const card={title:'Fictional change',merge:'merged',prs:[],terms:[]};for(const k of ['problem','why','before','after','resolution','impact','recovery','remaining'])card[k]=value('Known '+k);
 const input={repositories:[{id:'web',since:'2026-09-01T00:00:00Z',at:'2026-09-20T00:00:00Z',refs:{dev:'HEAD'},commits:{}}]};
 S.briefings={dev:{[S.lang]:{state:'not_analyzed',warnings:[],result:null},[other]:{state:'not_analyzed',warnings:[],result:null,earlier:{cards:[card],pr_count:0,branch:'dev',unknown:[],input}}}};
 S.changes={last_refresh:'2026-10-01T00:00:00Z',entries:[{at:'2026-10-01T00:00:00Z',since:'2026-09-24T00:00:00Z',repository:'web',branches:{},prs:[]}]};
 S.view='changes';render();
 const note=$('map').querySelector('[data-other-language]');
 assert(note && note.textContent===(S.lang==='en'?'Only a Korean explanation exists. Use “Explain changes” to write one in English.':'영어 설명만 있다. 「변경 설명 만들기」로 한국어 설명을 만든다.'),'The other-language explanation is named plainly: '+main());
 assert(!$('requestBriefing').disabled && !main().includes(tr('설명 없음')) && !main().includes('No AI explanation yet') && !main().includes('아직 없다'),'The screen does not look as if nothing exists and offers the action');
 assert(!window.calls.some(c=>c.command==='briefing_request'),'No AI call');
''')

    def test_wording_has_no_captions_repeated_warnings_or_word_by_word_joins(self):
        self.check(r'''
 S.briefings={dev:{[S.lang]:{state:'not_analyzed',warnings:[{repository:'web',code:'configuration_changed'}],result:null}}};
 S.view='changes';render();assert(!main().includes(tr('설정을 바꿨다. 새로고침하면 지도에 반영된다.')),'The settings warning is shown once, in the repository bar');
 S.view='map';S.sel='web::/items';render();
 assert(!pane().includes(tr('분석 요청을 준비하는 중…')) && !$('insp').querySelector('#mklog')?.textContent,'No caption beside the analysis button');
 const r={btn:'Save',btns:['Save','Keep'],route:{function:'f'}};
 assert(reqLabel(r)===(S.lang==='en'?'Save and 1 more':'Save 외 1'),'The other-buttons count is one phrase: '+reqLabel(r));
 S.sel=null;S.view='feat';render();if(S.lang==='en')assert(/\d+ feature groups · \d+ screens?/.test(main()) && !/\b1 screens\b|Screens: |Requests: /.test(main()+pane()),'English counts read naturally: '+main());
 S.view='map';render();assert($('map').querySelector('p.lead'),'The screen map keeps its lead sentence');
''')

    def test_close_command_closes_the_ai_panel_and_reports_when_nothing_is_open(self):
        self.check(r'''
 await $('agent').onclick();assert(S.agentPrompt!=null && $('insp').innerText.includes(tr('AI 연결')),'AI panel opened');
 await applyAppCommand({action:'dialog',arguments:{name:'close'}});
 assert(S.agentPrompt==null && !$('insp').innerText.includes(tr('AI 연결')),'The close command closes the AI panel');
 let code='';try{await applyAppCommand({action:'dialog',arguments:{name:'close'}});}catch(e){code=e.code;}
 assert(code==='nothing_to_close','Closing with nothing open is not reported as done');
''')

    def test_connection_repair_copy_leads_until_copied_then_the_check_and_details_hold_tools(self):
        self.check(r'''
 S.agentPurpose='connection';S.agentPrompt='connection';
 S.connectionDiagnostic={feature:'detail',challenge:'x',fresh_server:{state:'ready'},registration:{state:'not_inspected'},connection:{state:'not_verified'},handoff:'repair'};
 renderConnectionDiagnostic();
 assert($('liveConnectionState').textContent===tr('AI가 연결됐는지 아직 확인하지 않았다.'),'Unchecked is not reported as disconnected');
 assert($('copyConnectionRequest').classList.contains('primary') && !$('checkCurrentConnection').classList.contains('primary'),'Copying the repair request comes first');
 assert(!$('connectionFeature').closest('details') && $('connectionFeature').closest('.section-heading'),'Scope choice stays alongside the diagnostic action');
 await $('copyConnectionRequest').onclick();
 assert(!$('copyConnectionRequest').classList.contains('primary') && $('checkCurrentConnection').classList.contains('primary'),'After copying, checking is the main action');
 assert($('checkCurrentConnection').textContent===tr('연결됐는지 확인'),'Check names what it does');
 S.connectionDiagnostic.connection={state:'missing_tools',missing:['impact']};renderConnectionDiagnostic();
 assert(outside($('insp')).includes(tr('AI 연결에 필요한 도구가 빠졌다.')) && !outside($('insp')).includes('impact'),'Missing capability is stated plainly');
 assert([...$('insp').querySelectorAll('details')].some(d=>d.textContent.includes('impact')),'Actual tool names stay in details');
 $('guideOpen').click();guideStep(1);$('guideDiagnose').click();await wait(60);
 assert(window.calls.some(c=>c.command==='connection_diagnose' && c.args.feature==='onboarding'),'The guide checks the tools onboarding actually needs');
 assert($('guide-copyConnectionRequest').classList.contains('primary'),'The guide also leads with copying');
 closeGuide();
''')

    def test_guide_edits_the_connected_service_and_names_each_code_and_its_map(self):
        self.check(r'''
 const repos=S.projectInfo.repositories;repos[0].url='https://github.com/example/web';repos[1].path='/fictional/api';repos[1].collected=false;repos[1].commits={};
 $('guideOpen').click();guideStep(2);
 assert($('guideCreate').textContent===tr('연결한 저장소 수정'),'An existing service is edited, not recreated');
 const text=$('guide').innerText;
 assert(text.includes('https://github.com/example/web') && text.includes('/fictional/api'),'Each code shows where it comes from');
 assert(text.includes(tr('지도 준비됨')) && text.includes(tr('아직 지도 없음')),'Each code shows its own map state: '+text);
 $('guideCreate').click();
 assert($('project-dialog').open && $('projectName').disabled && $('projectName').value==='First','The editor opens the shown service');
 $('project-dialog').close();await wait();guideStep(1);
 assert($('guideCreate').textContent===tr('연결한 저장소 수정'),'Same on the AI step');
 repos[0].config_changed=true;guideStep(2);
 assert($('guide').innerText.includes(tr('설정을 바꿨다. 새로고침하면 지도에 반영된다.')) && !guideHasMap(),'Changed settings are not reported as a ready map');
 repos[0].config_changed=false;repos[1].collected=true;repos[1].commits={dev:'cccccccc3333'};assert(guideHasMap(),'Refreshed code is ready again');
 closeGuide();
''')

    def test_guide_offers_manual_copy_only_when_instructions_exist(self):
        self.check(r'''
 $('guideNext').click();
 const clip=navigator.clipboard.writeText;navigator.clipboard.writeText=async()=>{throw Error('denied');};
 $('guideCopySetup').click();await wait(60);
 assert($('guideCopyState').textContent===tr('복사하지 못했다. 안내를 열면 직접 복사할 수 있다.') && $('guide').querySelector('pre.prompt'),'Manual copy is offered with the instructions');
 navigator.clipboard.writeText=clip;G.setup=null;window.holdSetup=Promise.reject(Error('no prompt'));window.holdSetup.catch(()=>{});
 $('guideCopySetup').click();await wait(60);
 assert(!$('guideCopyState').textContent && $('guide').querySelector('.notice.fail').textContent.includes(tr('AI에 보낼 글을 만들지 못했다.')) && $('guide').querySelector('.notice.fail details').textContent.includes('no prompt') && !$('guide').querySelector('details:not(.error-detail) pre.prompt'),'No manual copy without instructions; the failure says what to press again');
''',query='&empty=1')

    def test_search_explains_why_it_is_unavailable_without_a_map(self):
        self.check(r'''
 assert($('q').disabled && $('q').title===tr('저장소를 연결해 지도를 만들면 검색할 수 있다.'),'No service: search is disabled with a reason');
''',query='&empty=1')
        self.check(r'''
 assert(!$('q').disabled && $('q').placeholder===tr('예: 로그인 화면'),'With a map search is available');
 window.noMap=true;await loadProject('First');
 assert($('q').disabled && $('q').title===tr('저장소를 연결해 지도를 만들면 검색할 수 있다.'),'No map: search is disabled with a reason');
''')

    def test_errors_are_explained_and_keep_the_original_text_in_details(self):
        self.check(r'''
 window.failRefresh=true;await doRefresh();
 const notice=$('notices').querySelector('[data-notice="refresh"] .notice.fail');
 assert(notice && notice.querySelector('.notice-title').textContent===tr('새 지도를 가져오지 못했다.') && notice.querySelector('.notice-line').textContent===tr('「오류 내용」을 AI 채팅에 보내면 도움을 받을 수 있다.'),'The notice says what failed and what to do in plain words: '+notice?.textContent);
 assert(!notice.querySelector('.notice-body').textContent.includes('fictional collection error') && !$('status').textContent,'The original error is not in the notice text or the progress line');
 const raw=notice.querySelector('details');
 assert(raw && raw.textContent.includes('fictional collection error') && raw.querySelector('[data-copy-error]'),'The original error stays in copyable details');
 assert(!/SSH/.test(githubErrorText('GITHUB_ACCESS|github.com|me|download|web')) && !/SSH/.test(githubErrorText('GITHUB_ACCESS|github.com|me|fetch|web')),'Download failures do not blame SSH keys');
 assert(githubErrorText('GITHUB_ACCESS|github.com|me|unknown_code|web').indexOf(tr('GitHub 로그인과 인터넷 연결을 확인한다.'))<0,'Unknown failures do not blame login');
 editProject(false);window.failSave=true;$('saveProject').click();await wait(60);
 const box=$('project-dialog');
 assert(box.querySelector('#projectError').innerText.startsWith(tr('연결을 저장하지 못했다.')) && !box.querySelector('#projectError .notice-body').textContent.includes(tr('인터넷')) && [...box.querySelectorAll('details')].some(d=>d.textContent.includes('fictional save failure')),'Save failure keeps its original text in details and does not guess the internet');
 assert(box.querySelector('#projectError').compareDocumentPosition($('saveProject'))&Node.DOCUMENT_POSITION_FOLLOWING,'The failure sits under the title, above the buttons');
 assert(box.querySelector('#projectError details'),'Error details stay inside the alert');
 box.close();window.failSave=false;
 window.githubFail='GITHUB_ACCESS|github.com|me|login|web';window.loginsFail='fictional login listing failure';
 editProject(false);$('saveProject').click();await wait(80);
 assert([...$('project-dialog').querySelectorAll('[data-registration-account] details')].some(d=>d.textContent.includes('fictional login listing failure')),'Account listing failure keeps its own original error');
 $('project-dialog').close();window.githubFail=null;window.loginsFail=null;
 S.analysisRequest={scope:{project:S.project,repository:S.repository,branch:S.branch},command:'analysis_request',state:'error',error:'fictional read failure',handoff:'x'};S.agentPurpose='analysis';S.agentPrompt='x';renderAgentPrompt();
 assert($('analysisResultState').querySelector('details')?.textContent.includes('fictional read failure'),'Result read errors keep details inside the status');
 U.latest={version:'9.9.9',newer:true,notes:'',url:''};
 const cause=e=>{U.job={stage:'failed',version:'9.9.9',error:e};return updateMessage();};
 // The raw reason stays in the notice's 「오류 내용」 details only; the sentence does not repeat it.
 assert(analysisRequestError('Traceback (most recent call last):\n  File "/Users/someone/x.py", line 1\nValueError: Refresh this repository first')===tr('AI에 보낼 글을 만들지 못했다.'),'The request failure does not paste the raw reason into its sentence');
 assert(!$('updateConnectionDiagnostic'),'No reconnect step without a completed update');
 assert(cause('The previous update was interrupted. Recovery copy: /safe/recovery')===tr('업데이트가 도중에 멈췄다. 「오류 내용」에 복구 방법이 있다.'),'A preserved recovery copy is not a failed restore');
 assert(cause('Could not reopen the updated app: x; disk full. Recovery copy: /b')===tr('이전 버전을 자동으로 복구하지 못했다. 「오류 내용」에 복구 파일 위치가 있다.'),'A failed rollback is named');
 assert(cause('Open the Homebrew-installed app to update it here')===tr('앱에서 업데이트하려면 Homebrew로 설치해야 한다. 「직접 업데이트하기」에 터미널 명령이 있다.'),'Install origin precondition');
 assert(cause('Another app update is already running')===tr('이미 업데이트 중이다.'),'Busy update');
 assert(cause('Could not copy the app for recovery')===tr('새 버전을 설치하지 못했다.'),'A failed backup before installing is not a failed restore');
 assert(cause('Could not restore app: busy. Preserved files: /p')===tr('이전 버전을 자동으로 복구하지 못했다. 「오류 내용」에 복구 파일 위치가 있다.'),'Explicit restore failure');
 assert(cause('Wait for collection or AI work to finish before updating')===tr('새로고침이나 분석이 끝나면 업데이트할 수 있다.'),'Busy precondition');
 assert(cause('Homebrew does not have the requested stable version yet')===tr('Homebrew에 새 버전이 올라오면 업데이트할 수 있다.'),'Version not ready');
 U.job={stage:'failed',version:'9.9.9',error:'Could not restore app: busy. Preserved files: /private/tmp/recovery-1'};renderUpdates();
 const update=$('release-dialog').querySelector('.notice.fail .notice-body');
 assert(update && !update.textContent.includes('/private/tmp/recovery-1') && update.textContent && update.textContent!==tr('새 버전을 설치했다.') && !$('updateStatus').textContent,'Recovery failure is explained at the top without claiming success');
 assert([...$('release-dialog').querySelectorAll('details')].some(d=>d.textContent.includes('/private/tmp/recovery-1')),'The recovery location stays available');
 assert(!$('release-dialog').textContent.includes(tr('업데이트를 마쳤다. 「연결 진단」을 누르면 AI 연결을 다시 확인한다.')),'Reconnect guidance waits for a completed update');
 U.job={stage:'completed',version:'9.9.9',error:null};renderUpdates();
 assert($('release-dialog').textContent.includes(tr('업데이트를 마쳤다. 「연결 진단」을 누르면 AI 연결을 다시 확인한다.')) && $('updateConnectionDiagnostic'),'Completed updates ask to check the AI connection');
''')

    def test_settings_read_failure_keeps_the_original_error(self):
        self.check(r'''
 const notice=$('notices').querySelector('[data-notice="settings"] .notice.fail');
 assert(notice && notice.querySelector('.notice-title').textContent===tr('설정을 읽지 못했다.') && notice.querySelector('details').textContent.includes('fictional settings read failure') && !notice.querySelector('.notice-body').textContent.includes('fictional settings read failure'),'Settings read failure is explained with its original text in details');
 await reloadCurrent();await loadProject('Second');await wait();
 assert($('notices').querySelector('[data-notice="settings"] .notice.fail'),'Reading and switching services keep the settings notice');
 $('openSettingsFromNotice').click();assert($('settings-dialog').open,'The notice opens Settings');
 $('saveSt').click();await wait(60);
 assert(!$('notices').querySelector('[data-notice="settings"]'),'Saving the settings clears the notice');
''',query='&settingsFail=1')

    def test_baseline_notice_only_for_since_previous_refresh_and_names_the_next_refresh(self):
        self.check(r'''
 const notice=tr('새로고침할 때마다 비교 시작점이 바뀐다. 「고른 시각부터」를 선택하면 그대로 유지된다.');
 S.settings={open_refresh:false,since:'last_refresh',since_time:''};renderHeader();
 assert($('refresh').title.includes(notice),'Refresh explains the next comparison start');
 S.settings={open_refresh:false,since:'time',since_time:'2026-09-01T00:00'};renderHeader();
 assert(!$('refresh').title.includes(notice),'A fixed time has no moving-start notice');
 renderSettings();$('settings-dialog').showModal();
 const shown=()=>{const n=$('baselineNotice');return !!n && !n.hidden;};
 assert(!shown(),'Fixed time hides the notice');
 const last=$('settings-dialog').querySelector('input[value=last_refresh]');last.checked=true;last.dispatchEvent(new Event('change'));
 assert(shown() && $('baselineNotice').textContent===tr('새로고침할 때마다 시작점이 옮겨진다') && $('baselineNotice').title===notice,'Moving baseline has a short visible label and full accessible title');
 assert($('settings-dialog').textContent.includes(tr('서비스를 열 때 새로고침')),'Automatic refresh names service switches too');
 $('settings-dialog').close();
 const save=async since=>{renderSettings();$('settings-dialog').showModal();const r=$('settings-dialog').querySelector('input[value='+since+']');r.checked=true;r.dispatchEvent(new Event('change'));$('sinceTime').value='2026-09-01T00:00';await $('saveSt').onclick();};
 await save('last_refresh');assert($('refresh').title.includes(notice),'Saving previous refresh updates the refresh button');
 await save('time');assert(!$('refresh').title.includes(notice),'Saving a fixed time removes the notice without another render');
 assert(!window.calls.some(c=>c.command==='refresh'),'Saving alone does not refresh');
''')

    def test_copied_requests_name_the_buttons_the_app_shows(self):
        source=(ROOT/'ui/index.html').read_text()+(ROOT/'ui/connection.js').read_text()
        prompts=''.join((ROOT/name).read_text() for name in ('ai_extract.py','briefing.py','connection.py'))
        for ko,en in (('결과 확인','Check results'),('연결됐는지 확인','Check the connection')):
            self.assertRegex(source,'["\']'+re.escape(ko)+'["\']\\s*:\\s*["\']'+re.escape(en)+'["\']')
        # Connection repair still ends with the user pressing the app's own button.
        self.assertIn('‘연결됐는지 확인’',prompts);self.assertIn('Check the connection',prompts)
        # Saved analysis results are read when the user returns to the app; prompts no longer require a manual check.
        self.assertIn('앱으로 돌아가라고 안내하세요',prompts);self.assertIn('return to the app',prompts)
        for old in ('저장된 결과 확인','Check saved results','‘현재 연결 확인’','Check current connection','‘결과 확인’을 누르도록','select Check results'):
            self.assertNotIn(old,prompts)

# Fictional feature fixture: two AI groups (Items with two screens, Orders with one) and work linked by
# the collected status shapes (repository-tagged PRs, branches, worktrees, issues). Two PRs share #42 in different repositories.
FEATURE=r'''
 const items=['web::/items','web::/items/new'];
 const featureBundle=b=>{
  const add=(m,path,heading)=>{const s=structuredClone(m.screens[0]);s.path=path;s.heading=heading;s.source_path=path.split('::')[1];m.screens.push(s);};
  add(b.dev,'web::/orders','First orders');
  b.dev.backend_routes.push({...structuredClone(b.dev.backend_routes[0]),file:'api/app/orders.py',function:'list_orders',method:'GET',path:'/orders',line:5,tables:['api::orders'],tests:[]});
  // One route without a screen and one issue without a screen, so the column of things not linked to a screen has its cards.
  b.dev.backend_routes_without_screen=[{...structuredClone(b.dev.backend_routes[0]),function:'health',method:'GET',path:'/health',line:9,tests:[]}];
  const groups={groups:[{name:'Items',description:'Item screens',screens:items},{name:'Orders',description:'Order screens',screens:['web::/orders']}],names:{},request_names:{}};
  for(const k of ['dev','main'])b.branch_details[k].groups=groups;b.groups=groups;
  const u='https://example.invalid/',t='2026-10-01T00:00:00Z';
  b.status={open_prs:[{number:42,title:'Item form',url:u+'web/42',repository:'web',screens:['web::/items'],files:['web/src/x.tsx'],updated_at:t,author:'a'},
    {number:42,title:'[API server] Item API',url:u+'api/42',repository:'api',screens:['web::/items/new'],files:[],updated_at:t,author:'b'},
    {number:7,title:'Shared form',url:u+'web/7',repository:'web',screens:items,files:[],updated_at:t,author:'a'},
    {number:100,title:'Order fix',url:u+'web/100',repository:'web',screens:['web::/orders'],files:[],updated_at:t,author:'c'}],
   merged_prs:[{number:5,title:'Merged item',url:u+'web/5',repository:'web',screens:items,files:[],merged_at:t}],
   branches:[{name:'feature/items',repository:'web',ahead_of_dev:2,stale:false,has_open_pr:false,author:'b',age_days:1,screens:['web::/items/new'],files:[]}],
   worktrees:[{path:'/fictional/wt-items',repository:'web',branch:'feature/items',uncommitted:['a'],screens:items}],
   issues:[{number:9,title:'Item bug',url:u+'web/issues/9',repository:'web',via:'pr',hits:['PR #7'],screens:['web::/items']},{number:11,title:'Loose bug',url:u+'web/issues/11',repository:'web',via:'text',hits:[],screens:[]}]};
 };
 window.mutateBundle=featureBundle;await loadProject('First');
 const featureCard=name=>[...document.querySelectorAll('[data-feat]')].find(c=>c.innerText.includes(name));
 const openFeature=async name=>{S.view='feat';render();featureCard(name).click();await wait();};
 const itemsId=()=>targetID('feature',[...items].sort());
 const hangul=text=>S.lang==='en' && /[가-힣]/.test(text);
'''

class FeatureContext(unittest.TestCase):
    """A chosen feature stays visible across the full screen map and the existing screen/action detail."""
    def setUp(self):
        if not CHROME.exists():self.skipTest('Chrome is required')
    def check(self,checks):assert_both_languages(self,FEATURE+checks)

    def test_an_empty_default_groups_object_is_not_an_ai_result_and_an_outside_project_fills_the_selector(self):
        ok,error=page(r'''
 const items=['web::/items'];window.mutateBundle=b=>{b.groups={names:{},request_names:{},groups:[]};};
 await loadProject('First');S.view='feat';render();
 assert(!document.querySelector('.chip.ai') && !document.querySelector('.col h3 .ai'),'An empty groups default shows no AI pill or AI card');
 assert(!document.body.innerText.includes(tr('미분류')),'No lone unclassified card without an AI result');
 window.extraProjects=['Outside'];
 await loadProject('Outside');
 assert([...$('project').options].some(o=>o.value==='Outside') && $('project').value==='Outside','A project made outside the app is listed and selected');
''','ko');self.assertTrue(ok,error)

    def test_full_map_stays_and_only_member_screens_are_highlighted_while_structure_is_unchanged(self):
        self.check(r'''
 for(const view of ['map','feat','focus']){
  S.view=view;S.sel=null;S.feat=null;S.focus=null;render();
  assert(getComputedStyle($('insp')).display==='none','Unselected '+view+' leaves the map at full width');
 }
 S.view='sys';S.node=null;render();const sysBefore=$('map').innerHTML;
 await openFeature('Items');
 assert(S.feat===itemsId(),'Selection stores the stable feature ID, not an index: '+S.feat);
 assert(featureCard('Items').classList.contains('sel') && !featureCard('Orders').classList.contains('sel'),'Features graph marks the chosen feature');
 $('featMap').click();await wait();
 assert(S.view==='map' && !S.sel && S.feat===itemsId(),'Opening the map keeps the feature without picking a screen');
 const cards=[...$('map').querySelectorAll('.card[data-scr]')].map(c=>c.dataset.scr);
 for(const p of [...items,'web::/orders','!orphans','!unres','!issues'])assert(cards.includes(p),'Full map keeps '+p);
 assert(!$('map').querySelector('.card.dim'),'Nothing is filtered or dimmed');
 const featured=[...$('map').querySelectorAll('.col.featured')];
 assert(featured.length===1,'One highlighted feature column');
 assert(JSON.stringify([...featured[0].querySelectorAll('.card[data-scr]')].map(c=>c.dataset.scr).sort())===JSON.stringify([...items].sort()),'Highlighted column holds exactly the member screens');
 assert(featured[0].innerText.includes(tr('고른 기능')),'The highlight is labelled');
 assert($('insp').innerText.includes('Items') && $('featClear'),'Inspector shows the feature overview with a clear path');
 assert(!hangul($('insp').innerText+featured[0].innerText),'English feature context: '+$('insp').innerText);
 assert(S.repository==='' && S.branch==='dev','No implicit code or version change');
 S.view='sys';render();assert($('map').innerHTML===sysBefore,'Structure diagram is unchanged by feature selection');
 assert(!window.calls.some(c=>['refresh','save_project','analysis_plan'].includes(c.command)),'Highlighting never refreshes, saves or prepares analysis');
''')

    def test_feature_picture_draws_one_strongest_line_per_card_and_all_lines_of_a_chosen_card(self):
        self.check(r'''
 S.view='feat';S.feat=null;render();const m=M(),f=featureGraph(m),strong=strongFeatureLinks(f);
 assert(document.querySelectorAll('#sys path.wire, #sys line.wire').length===strong.size && !document.querySelector('#sys .wn'),'Only the strongest line per card, with no number circles over cards');
 assert(![...document.querySelectorAll('#sys .card .chip')].length,'Cards carry no raw service ids');
 await openFeature('Items');const i=selectedFeature(m).i;
 assert(document.querySelectorAll('#sys path.wire, #sys line.wire').length===f.links.filter(l=>l.a===i||l.b===i).length,'A chosen card shows all of its lines');
''')

    def test_member_action_keeps_the_feature_context_with_back_switch_and_clear(self):
        self.check(r'''
 await openFeature('Items');
 const actions=$('insp').querySelectorAll('[data-goact]'),action=actions[0];
 assert(actions.length===1 && action.innerText.includes('Save') && items.includes(action.dataset.goact),'Overview lists each action once with a member screen');
 action.click();await wait();
 assert(S.view==='map' && S.sel===action.dataset.goact && S.open===action.dataset.key && S.feat===itemsId(),'Action opens in the screen map with the feature kept');
 const strip=()=>$('insp').querySelector('.feature-context');
 assert(strip() && strip()===$('insp').firstElementChild && strip().innerText.includes('Items') && strip().innerText.includes(tr('고른 기능에 속한 화면이다.')),'Compact member context above the detail');
 assert($('insp').querySelector('.detail') && $('insp').querySelector('[data-copy]') && $('copyS'),'Existing action detail, copy and code links stay reachable');
 assert($('map').querySelector('.col.featured .card.sel[data-scr="'+action.dataset.goact+'"]'),'Selected member card sits inside the highlight');
 assert(!hangul($('insp').innerText),'English strip and detail');
 $('featBack').click();await wait();
 assert(!S.sel && !S.open && S.view==='map' && $('insp').querySelector('[data-goact]') && $('map').querySelector('.col.featured'),'Back returns to the feature overview on the full map');
 $('map').querySelector('[data-scr="web::/orders"]').click();await wait();
 assert(S.sel==='web::/orders' && strip().innerText.includes(tr('고른 기능 밖의 화면이다.')) && !strip().innerText.includes(tr('고른 기능에 속한 화면이다.')),'An outside screen is never called a member');
 assert(!$('map').querySelector('.col.featured [data-scr="web::/orders"]'),'Outside card stays outside the highlight');
 $('featSwitch').click();await wait();
 assert(S.feat===targetID('feature',['web::/orders']) && $('map').querySelector('.col.featured [data-scr="web::/orders"]') && strip().innerText.includes(tr('고른 기능에 속한 화면이다.')),'Switch anchors the screen own feature');
 $('map').querySelector('[data-scr="!orphans"]').click();await wait();
 assert(strip().innerText.includes(tr('고른 기능 밖의 화면이다.')) && !$('featSwitch'),'Items outside every feature only offer back and clear');
 $('featClear').click();await wait();
 assert(S.feat===null && !$('map').querySelector('.col.featured') && !strip() && S.sel==='!orphans','Clear removes only the feature context');
''')

    def test_feature_work_is_the_deduplicated_union_of_member_screens_and_unknown_is_not_none(self):
        self.check(r'''
 await openFeature('Items');const text=$('insp').innerText,count=s=>text.split(s).length-1;
 assert(count('#7 ')===1,'A PR linked to two member screens is counted once: '+count('#7 '));
 assert(count('#42 ')===2,'The same number in two repositories stays distinct');
 assert(count('wt-items')===1 && text.includes('feature/items') && count('#5 ')===1 && count('#9 ')===1,'Branch, folder, merged PR and issue are shown once');
 assert(!text.includes('Order fix'),'Work of screens outside the feature is excluded');
 assert(text.includes(tr('이 기능과 이어진 PR·이슈 ')+'6'),'Heading counts open PRs, branches, folders and issues once');
 $('insp').querySelector('[data-goscr="web::/items"]').click();await wait();
 $('insp').querySelectorAll('details').forEach(d=>d.open=true);const screen=$('insp').innerText;assert(screen.split('#42 ').length-1===1 && screen.split('#7 ').length-1===1,'A member screen keeps its own work list');
 window.mutateBundle=b=>{featureBundle(b);b.status=null;};await loadProject('First',false,'');S.view='feat';render();
 assert(S.feat===itemsId() && $('insp').innerText.includes(tr('GitHub PR과 이슈를 아직 가져오지 않음')) && !$('insp').innerText.includes(tr('관련 PR·이슈 없음')),'Uncollected work is not reported as none');
 window.mutateBundle=b=>{featureBundle(b);b.status.open_prs=b.status.open_prs.filter(p=>p.number===100);for(const k of ['merged_prs','branches','worktrees','issues'])b.status[k]=[];};await loadProject('First',false,'');render();
 assert($('insp').innerText.includes(tr('관련 PR·이슈 없음')),'Collected but unlinked work says so');
''')

    def test_copy_holds_only_the_feature_context_and_screen_copy_is_unchanged(self):
        self.check(r'''
 await openFeature('Items');$('copyF').click();await wait();const c=window.copied;
 assert(c.includes(itemsId()),'Copy names the feature target ID: '+c);
 for(const p of items)assert(c.includes(p),'Copy lists member screen '+p);
 assert(c.includes('POST /items') && c.includes('api/app/items.py:3'),'Copy keeps the action and server code pointers');
 assert(c.split('#7 ').length-1===1 && c.includes('web#42') && c.includes('api#42'),'Linked work is deduplicated with its repository');
 assert(!c.includes('web::/orders') && !c.includes('Order fix') && !c.includes('First orders'),'No unrelated feature data');
 assert(c.includes(tr('기준: ')) && c.includes(tr('AI가 지은 이름')),'Version and the AI-name indicator are kept');
 assert(!hangul(c),'English copy');
 $('insp').querySelector('[data-goscr="web::/items"]').click();await wait();$('copyS').click();await wait();
 assert(window.copied.startsWith(tr('화면: ')) && !window.copied.includes('feature:'),'Screen copy stays screen-only');
 assert(!window.calls.some(x=>['analysis_plan','analysis_request','suggest_groups','make_system'].includes(x.command)),'Copy never calls AI');
''')

    def test_app_control_selects_the_same_feature_and_reports_drilldown_honestly(self):
        self.check(r'''
 const feature=(await applyAppCommand({action:'targets',arguments:{}})).output.targets.find(t=>t.kind==='feature' && t.name==='Items');
 assert(feature && feature.id===itemsId(),'Feature target ID is the selection ID');
 await applyAppCommand({action:'select',arguments:{project:'First',repository:'',branch:'dev',target:feature.id,revision:(await controlState()).revision}});
 assert(S.view==='feat' && S.feat===feature.id && featureCard('Items').classList.contains('sel'),'Agent selection shows the same feature');
 assert(JSON.stringify((await controlState()).selection)===JSON.stringify([feature.id]),'State reports the feature');
 $('featMap').click();await wait();
 assert((await controlState()).selection[0]===feature.id,'Feature overview on the map still reports the feature');
 $('map').querySelector('[data-scr="web::/items"]').click();await wait();let st=await controlState();
 assert(st.selection[0]==='screen:web::/items' && st.feature_context?.id===feature.id && st.feature_context.member===true,'Drilldown reports the screen with the feature as context: '+JSON.stringify(st.feature_context));
 $('map').querySelector('[data-scr="web::/orders"]').click();await wait();st=await controlState();
 assert(st.selection[0]==='screen:web::/orders' && st.feature_context.member===false,'Outside screen is not reported as a member');
 await applyAppCommand({action:'clear',arguments:{}});st=await controlState();
 assert(S.feat===null && !st.feature_context && !st.selection.length,'Clear removes the feature context');
 S.q='Item screens';render();const hit=[...document.querySelectorAll('[data-search-result]')].find(b=>S._search[+b.dataset.searchResult].kind==='feature');
 hit.click();await wait();assert(S.view==='feat' && S.feat===feature.id,'Search opens the same feature');
''')

    def test_context_is_revalidated_by_identity_and_cleared_on_scope_change(self):
        self.check(r'''
 await openFeature('Items');const id=S.feat,lang=S.lang;
 setLanguage(lang==='ko'?'en':'ko');assert(S.feat===id && featureCard('Items').classList.contains('sel'),'Language change keeps the same feature');setLanguage(lang);
 await loadProject('First',false,'');assert(S.feat===id,'Reloading the same service keeps a feature whose screens are unchanged');
 window.mutateBundle=b=>{featureBundle(b);const g={groups:[{name:'Orders',description:'',screens:['web::/orders','web::/items/new']},{name:'Items',description:'',screens:['web::/items']}],names:{},request_names:{}};for(const k of ['dev','main'])b.branch_details[k].groups=g;};
 await loadProject('First',false,'');render();
 assert(S.feat===null && !document.querySelector('[data-feat].sel'),'Changed membership clears instead of reusing the array index');
 S.view='map';render();assert(!$('map').querySelector('.col.featured'),'No highlight after the membership change');
 window.mutateBundle=featureBundle;await loadProject('First',false,'');await openFeature('Items');
 await loadProject('First',false,'web');assert(S.feat===null,'Another code connection clears the feature');
 await loadProject('First',false,'');await openFeature('Items');
 document.querySelector('#branch [data-b=main]').click();await wait();
 assert(S.feat===null && !document.querySelector('[data-feat].sel'),'Another version without the same screens clears the feature');
 document.querySelector('#branch [data-b=dev]').click();await wait();await openFeature('Items');
 await applyAppCommand({action:'targets',arguments:{branch:'main'}});assert(S.feat===null,'Agent version change clears');
 await applyAppCommand({action:'navigate',arguments:{branch:'dev',view:'feat'}});await openFeature('Items');
 await loadProject('Second');assert(S.feat===null,'Another service clears');
''')

    def test_choosing_a_feature_replaces_an_open_request_panel_but_keeps_the_request(self):
        self.check(r"""
 window.planResult={tasks:[{repository:'web',task:'groups',commit:'old',configuration:'layout-a'}],requirements:[],pins:{web:{commit:'old',configuration:'layout-a'}},blocked:[],handoff:'one request'};
 S.view='feat';render();await requestAgentAction('analysis_plan');await wait();
 const request=S.analysisRequest;assert(S.agentPrompt && request && $('insp').querySelector('#cpAgent'),'The request panel is open');
 featureCard('Items').click();await wait();
 assert($('copyF') && $('featMap') && !$('insp').querySelector('#cpAgent'),'Choosing a feature shows its overview instead of the old request');
 assert(S.analysisRequest===request && JSON.stringify(controlSelection())===JSON.stringify([itemsId()]),'The prepared request is kept and the feature is the selection');
 S.sel='web::/orders';render();assert((await controlState()).feature_context.member===null,'A screen left from another view is not the Features view target');
""")

    def test_feature_context_continues_into_connections_with_honest_relations(self):
        self.check(r"""
 S.view='sys';S.node=null;render();const sysBefore=$('map').innerHTML;
 const strip=()=>$('insp').querySelector('.feature-context'),said=t=>strip()?.innerText.includes(tr(t));
 await openFeature('Items');$('insp').querySelector('[data-goact]').click();await wait();
 $('insp').querySelector('.detail [data-f^="route|"]').click();await wait();
 let st=await controlState();
 assert(S.view==='focus' && S.focus.t==='route' && strip() && said('고른 기능의 화면이 쓰는 곳이다.') && !said('고른 기능에 속한 화면이다.'),'A route used by member screens keeps the feature with neutral wording');
 assert(st.feature_context?.id===itemsId() && st.feature_context.member===null && st.feature_context.relation==='used','State does not claim a member screen for a route: '+JSON.stringify(st.feature_context));
 $('insp').querySelector('[data-f^="table|"]').click();await wait();st=await controlState();
 assert(S.focus.t==='table' && said('고른 기능의 화면이 쓰는 곳이다.') && st.feature_context.relation==='used','Data reached from member screens keeps the anchor');
 setFocus('route|api/app/orders.py::list_orders');st=await controlState();
 assert(said('고른 기능에서 이어지는 화면이나 데이터를 찾지 못했다.') && st.feature_context.member===null && st.feature_context.relation==='unlinked','A route no member screen calls is not linked to the feature');
 setFocus('screen|web::/orders');st=await controlState();
 assert(said('고른 기능 밖의 화면이다.') && $('featSwitch') && st.feature_context.member===false,'An outside screen in Connections is outside');
 assert(!hangul($('insp').innerText),'English focus strip');
 $('featBack').click();await wait();
 assert(S.view==='map' && !S.sel && S.feat===itemsId() && $('copyF') && $('map').querySelectorAll('.col.featured').length===1 && $('map').querySelector('[data-scr="web::/orders"]'),'Back returns to the same feature on the full map');
 S.view='sys';render();assert($('map').innerHTML===sysBefore,'Structure is unchanged');
""")

    def test_actions_beyond_the_first_eight_can_be_opened_from_the_overview(self):
        self.check(r"""
 window.mutateBundle=b=>{featureBundle(b);const s=b.dev.screens.find(x=>x.path==='web::/items/new');s.api_functions=[...s.api_functions];
  for(let k=0;k<9;k++){const r={...structuredClone(b.dev.backend_routes[0]),file:'api/app/extra.py',function:'extra_'+k,path:'/extra/'+k,line:10+k};b.dev.backend_routes.push(r);
   b.dev.api_functions.push({name:'extra'+k,file:'web/src/api.ts',calls:[{method:'POST',path:'/extra/'+k,line:20+k,backend:[{file:r.file,line:r.line}]}]});s.api_functions.push({name:'extra'+k,file:'web/src/api.ts'});}};
 await loadProject('First',false,'');await openFeature('Items');
 const rows=[...$('insp').querySelectorAll('[data-goact]')];
 assert(rows.length===10,'All ten actions are reachable from the overview: '+rows.length);
 const more=$('insp').querySelector('details.more-actions');
 assert(more && !more.open && more.querySelectorAll('[data-goact]').length===2 && more.querySelector('summary').innerText.includes('2'),'The first eight show and the rest sit behind one disclosure');
 more.open=true;const last=more.querySelectorAll('[data-goact]')[1];last.click();await wait();
 assert(S.view==='map' && S.sel===last.dataset.goact && S.open===last.dataset.key && $('insp').querySelector('.feature-context') && $('insp').querySelector('.detail'),'A hidden action opens directly in its detail');
""")

    def test_merged_prs_beyond_the_first_five_stay_openable_in_the_feature_and_screen(self):
        self.check(r"""
 window.mutateBundle=b=>{featureBundle(b);for(let k=0;k<6;k++)b.status.merged_prs.push({number:60+k,title:'Merged extra '+k,url:'https://example.invalid/web/'+(60+k),repository:'web',screens:items,files:[],merged_at:'2026-10-01T00:00:00Z'});};
 await loadProject('First',false,'');await openFeature('Items');
 const more=$('insp').querySelector('details.more-merged');
 assert(more && !more.open && more.querySelectorAll('.row[data-url]').length===2 && more.querySelector('summary').innerText.includes('2'),'Merged PRs past five sit behind one disclosure');
 more.open=true;more.querySelectorAll('.row[data-url]')[1].click();await wait();
 assert(window.calls.some(c=>c.command==='open_url' && c.args.url==='https://example.invalid/web/65') && S.feat===itemsId(),'A hidden merged PR opens and the feature stays');
 $('insp').querySelector('[data-goscr="web::/items"]').click();await wait();
 assert($('insp').querySelector('details.more-merged .row[data-url]'),'The screen work list uses the same disclosure');
""")

if __name__=='__main__':unittest.main()

/* App-owned analysis. Status/provider reads never start a model turn. */
const AnalysisRun = (() => {
  const activeStates = new Set(['preparing', 'running', 'saving']);
  let scopeKey = '', epoch = 0, revision = 0, timer = null, checking = null;
  let run = null, provider = null, providerBusy = false, busy = false, error = null;
  const loaded = new Set();
  let mapResults=null;
  let openedOverview = null, openedFeature = null;
  const text = (ko, en) => S.lang === 'en' ? en : ko;
  const scope = () => ({project:S.project, repository:['make_steps','make_jobs'].includes(S.analysisChoice?.task) ? '' : (S.analysisChoice?.target || S.repository || '').replace(/^\*$/, ''), branch:S.branch, lang:S.lang});
  function intent() {
    const choice=S.analysisChoice || {}, command=choice.task || 'quick_overview';
    // The map, names, groups and service structure come from the one 「분석하기」 (full); the rest are details the user asked for.
    const task=({resource_batch:'resources',scope_overview:'overview',quick_overview:'overview',make_steps:'steps',make_jobs:'jobs',briefing_request:'briefing'})[command] || 'full';
    const args={...scope(),...(task==='steps'?{screen:choice.detailTarget}:task==='jobs'?{node:choice.detailTarget}:{})};
    const targets=['steps','jobs'].includes(task) ? (choice.targets || analysisTargets(command,args)) : [];
    if(task==='resources')return {task,targets:[],max_calls:choice.maxCalls,...(choice.area?{area:choice.area}:{})};
    if(task==='full')return {task,targets:[],...(Array.isArray(choice.only)?{only:choice.only}:{})};
    return {task,targets:command==='scope_overview'?[{repository:scope().repository,target:choice.detailTarget}]:targets};
  }
  // A steps target is '@routes:' + route keys, optionally after the screen path they belong to; the panel shows the screen,
  // the request names the map already has and how many there are.
  function targetName(repository,target) {
    const {screen,keys}=parseTarget(target);
    if(!keys)return screen;
    const routes=(typeof M==='function' && M()?.backend_routes) || [];
    const names=keys.map(k=>{const route=routes.find(r=>routeKey(r,repository)===k);
      return route?(flowOf(route)?.name || reqName(route) || route.function):k.split('::').pop();});
    return (screen?screen+' · ':'')+names.slice(0,2).join(', ')+moreText(names.length-2)+' · '+text('서버 요청','Server requests')+' '+keys.length;
  }
  const key = () => JSON.stringify([scope(), S.analysisChoice, S.loadToken]);
  const decode = value => typeof value === 'string' ? JSON.parse(value) : value;
  const shown = () => S.agentPurpose === 'analysis' && S.agentPrompt != null;
  const current = token => token === epoch && scopeKey === key();
  const active = () => !!run && activeStates.has(run.state);
  const sameScope = () => !!run && Object.entries(scope()).every(([name,value]) => run[name] === value) && (JSON.stringify(run.intent)===JSON.stringify(intent()) || (run.intent?.task==='full' && intent().task==='full'));
  const usable = () => provider?.available === true && provider?.authenticated === true && provider?.account && typeof provider.account === 'object';
  function paint() {
    if (shown()) renderAgentPrompt();
    if (typeof syncAnalyzeButton === 'function') syncAnalyzeButton();
    else if ($('analyzeMap')) $('analyzeMap').textContent = analysisButtonText();
  }
  // The native bridge rejects with the backend's stderr as a plain string: {"error":{"code","message"}} on its last line.
  // One reading of every shape (object, wrapped object, that string) gives {code, message}.
  function decodeError(value) {
    if (typeof value === 'object' && value) {
      if (value instanceof Error) return decodeError(value.message);
      return {code:value.code || value.error_code || value.error?.code || null, message:String(value.message ?? value.error?.message ?? '')};
    }
    const raw=String(value ?? '');
    for (const line of raw.split('\n').map(l=>l.trim()).filter(Boolean).reverse()) {
      try { const parsed=JSON.parse(line); if (parsed && typeof parsed==='object') return {code:parsed.error?.code || parsed.code || null, message:String(parsed.error?.message ?? parsed.message ?? '')}; } catch {}
    }
    return {code:null, message:raw};
  }
  const errorCode = value => decodeError(value).code;
  // Why a start was refused (analysis_blocked): the backend reason is English, so it is matched here and stays only in 「오류 내용」.
  function blockedReason(value) {
    const reason=decodeError(value).message.replace(/^Some analysis is blocked: /,'');
    if (/This project is already being updated|project\.locked/.test(reason)) return {line:text('다른 새로고침이나 분석이 이 서비스를 쓰고 있다. 끝난 뒤 「분석하기」를 다시 누른다.','Another refresh or analysis is using this service. Press “Analyze” again when it finishes.')};
    if (/Review the saved AI structure proposal/.test(reason)) return {line:text('「AI 제안 보기」를 눌러 AI가 제안한 서비스 구성을 먼저 확인한다.','Press “View AI proposal” to review the proposed service structure first.'),proposal:true};
    return {line:text('「오류 내용」을 열면 이유를 볼 수 있다.','Open “Error details” to see why.')};
  }
  // 실패 안내가 가리키는 단추는 지금 화면에 있는 단추다: 분석하기(전체 분석), 「현재 코드로 다시 시도」(같은 범위의 실패·취소), 그 밖에는 시작 단추.
  const retryShown = () => sameScope() && ['failed','cancelled'].includes(run?.state);
  const againLabel = () => run?.intent?.task === 'full' || intent().task === 'full' ? ['분석하기','Analyze'] : retryShown() ? ['현재 코드로 다시 시도','Retry with current code'] : startLabel();
  const againKo = () => '「'+againLabel()[0]+'」';
  const againEn = () => '“'+againLabel()[1]+'”';
  const TASK_NAMES={resources:['서버 경로 묶음 설명','Server route group explanations'],overview:['첫 개요','Initial overview'],full:['분석하기','Analyze'],steps:['동작 과정','Action steps'],jobs:['프로그램이 하는 일','Program jobs'],briefing:['변경 설명','Change explanation']};
  const taskNames = () => Object.fromEntries(Object.entries(TASK_NAMES).map(([task,[ko,en]])=>[task,text(ko,en)]));
  // 시작 단추 이름 [ko, en]. html() 의 시작 단추와 실패 안내가 같이 쓴다.
  function startLabel() {
    const choice=intent(),[ko,en]=TASK_NAMES[choice.task] || [choice.task,choice.task];
    if(choice.task==='resources')return ['서버 경로 묶음 설명 생성','Explain groups of server routes'];
    if(S.analysisChoice?.task==='scope_overview')return ['이 서버 경로 설명 생성','Explain this server route'];
    if(choice.task==='overview')return ['첫 개요 만들기','Create initial overview'];
    return [ko+' 분석 시작','Analyze '+en];
  }
  function message(value) {
    const code = errorCode(value), messages = {
      CLI_NOT_INSTALLED:["Claude Code가 없다. 설치하고 터미널에서 로그인하면 다시 확인할 수 있다.","Claude Code is missing. Install it, sign in from your terminal, then check again."],
      CLI_UNSUPPORTED:["Claude Code를 업데이트하면 다시 확인할 수 있다.","Update Claude Code, then check again."],
      CLI_NOT_AUTHENTICATED:["터미널에서 Claude 구독 계정에 로그인하면 분석할 수 있다.","Sign in to Claude Code with your subscription from your terminal, then check again."],
      CLI_AUTH_UNSUPPORTED:["앱에서 분석하려면 Claude 구독 계정으로 로그인해야 한다.","In-app analysis requires a Claude subscription. Sign in to Claude Code with your subscription account."],
      CLI_AUTH_STATUS:["Claude Code 로그인을 확인하지 못했다. 터미널에서 로그인하면 다시 확인할 수 있다.","Couldn't check your Claude Code sign-in. Sign in from your terminal, then check again."],
      CLI_ACCOUNT_CHANGED:["Claude Code 계정이 바뀌었다. 앱에 표시된 계정으로 다시 분석할 수 있다.","Your Claude Code account changed. Check the account shown here, then retry."],
      CLI_ACCOUNT_UNIDENTIFIED:['Claude Code 계정을 확인하지 못했다. 터미널에서 구독 계정에 다시 로그인한 뒤 「계정 확인」을 누른다.','Could not identify the Claude Code account. Sign in again with your subscription in the terminal, then press “Check account”.'],
      CLI_USAGE_LIMIT:["Claude 사용 한도를 모두 썼다. 언제 다시 쓸 수 있는지는 Claude Code에 나온다.","You've reached your Claude usage limit. Check when it resets in Claude Code."],
      CLI_AUTH:['로그인이 만료됐거나 거부됐다. 터미널에서 Claude Code에 다시 로그인한 뒤 「계정 확인」을 누른다.','Claude Code sign-in expired or was rejected. Sign in again in your terminal, then press “Check account”.'],
      CANCELLED:["분석을 취소했다. 이미 저장한 결과는 볼 수 있다.","Analysis canceled. You can still view saved results."],
      CLI_TIMEOUT:["Claude Code가 시간 안에 답하지 않았다. 인터넷 연결과 사용 한도를 확인한 뒤 다시 시도한다.","Claude Code didn't respond in time. Check your connection and usage limit, then try again."],
      CLI_OUTPUT_LIMIT:["Claude의 답이 너무 길다. 더 적은 코드를 고르면 다시 분석할 수 있다.","Claude's response was too long. Select less code and try again."],
      CLI_INVALID_OUTPUT:["Claude의 답을 확인하지 못했다. "+againKo()+"를 누르면 다시 분석한다.","Couldn't verify Claude's answer. Press "+againEn()+" to analyze again."],
      CLI_INPUT_INVALID:["고른 저장소에 코드가 없거나 분석 한도를 넘었다. 분석할 저장소를 다시 고른다.","The selected repository has no code or is over the analysis limit. Choose the repository to analyze again."],
      CLI_UNAVAILABLE:['Claude Code를 열지 못했다. 설치와 실행 권한을 확인한다.','Could not start Claude Code. Check its installation and permissions.'],
      CLI_FAILED:['Claude Code가 분석을 시작하지 못했다. 로그인, 인터넷 연결, 사용 한도를 확인한다.','Claude Code failed. Check sign-in, connection, and subscription limits, then retry.'],
      interrupted:["분석이 멈췄다. "+againKo()+"를 누르면 지금 코드로 남은 분석을 이어간다.","Analysis stopped. Press "+againEn()+" to continue with the current code."],
      pins_changed:["코드나 설정이 바뀌었다. 새로고침하면 지금 코드로 분석할 수 있다.","The code or settings changed. Refresh, then start a new analysis."],
      project_busy:["다른 새로고침이나 저장이 진행 중이라 분석을 멈췄다. 끝난 뒤 "+againKo()+"를 누르면 남은 분석을 이어간다.","Another refresh or save was updating this code, so analysis stopped. Press "+againEn()+" after it finishes to continue."],
      source_unavailable:["분석할 저장소를 읽지 못했다. 「연결한 저장소 수정」에서 코드 위치를 확인한다.","Couldn't read the selected code. Check its location in “Edit connected repositories”."],
      source_too_large:['추가로 읽을 코드가 한 번에 보낼 수 있는 양보다 많다. 저장한 결과는 남아 있다.','Additional analysis context could not fit one bounded input. Saved results are retained.'],
      already_running:['이 저장소의 분석을 준비하고 있거나 이미 시작했다. 분석 상태를 다시 확인할 수 있다.','Analysis is already prepared or running for this code. Check its status again.'],
      invalid_output:["AI 답변을 코드와 맞춰 보지 못했다. "+againKo()+"를 누르면 다시 분석한다.","Couldn't verify the AI answer against the code. Press "+againEn()+" to analyze again."],
      invalid_result:["AI 답변을 확인하지 못했다. "+againKo()+"를 누르면 다시 분석한다.","Couldn't verify the AI answer. Press "+againEn()+" to analyze again."],
      analysis_failed:["분석을 마치지 못했다. "+againKo()+"를 누르면 남은 분석을 이어간다.","Couldn't finish analysis. Press "+againEn()+" to continue."],
      timeout:["시간이 지나 분석이 멈췄다. "+againKo()+"를 누르면 남은 분석을 이어간다.","Analysis ran out of time. Press "+againEn()+" to finish the remaining work."],
      task_limit:["한 번에 분석할 수 있는 양을 다 썼다. "+againKo()+"를 누르면 남은 분석을 이어간다.","This run reached its limit. Press "+againEn()+" to finish the remaining work."],
      result_read_failed:['저장한 결과를 읽지 못했다.',"Couldn't read saved results."],
      worker_start_failed:["분석을 시작하지 못했다. "+againKo()+"를 다시 누른다.","Couldn't start analysis. Press "+againEn()+" again."]
    };
    // The blocked reason is the plain cause (briefing.request, project.locked); show it here, not elsewhere.
    if (code === 'analysis_blocked') return text('분석을 시작하지 못했다.','Could not start the analysis.')+' '+blockedReason(value).line;
    return messages[code] ? text(...messages[code]) : text("분석을 시작하지 못했다. 글을 복사하면 AI 채팅에서 분석을 맡길 수 있다.","Couldn't start analysis. Check again or copy the message into your AI chat.");
  }
  // A failure or refusal as the shared notice (index.html noticeHtml): the plain sentence first, the backend text only in 「오류 내용」.
  function issueHtml(value, actions=[]) {
    const code=errorCode(value), raw=decodeError(value).message;
    if (code === 'analysis_blocked') {
      const why=blockedReason(value);
      return noticeHtml({title:text('분석을 시작하지 못했다.','Could not start the analysis.'),line:why.line,raw,actions:why.proposal?[{id:'viewBlockedProposal',label:tr('AI 제안 보기')},...actions]:actions});
    }
    if (code === 'result_read_failed') actions=[{id:'rereadAnalysisResults',label:text('다시 읽기','Load again')},...actions];
    return code==='CANCELLED' ? noticeHtml({tone:'info',title:message(value),actions}) : noticeHtml({title:message(value),raw,actions});
  }
  // The account check that keeps 「분석하기」 off says so beside it.
  const accountChecking = () => providerBusy || !provider;
  const checkingHtml = () => `<span class="s" role="status"><span class="spin" aria-hidden="true"></span> ${text('Claude 계정 확인 중','Checking the Claude account')}</span>`;
  const stateLabel = () => run?.cancel_requested && active() ? text('취소 중…','Cancelling…') : ({
    preparing:text('준비 중…','Preparing…'), running:text('분석 중…','Running…'), saving:text('저장 중…','Saving…'),
    completed:!run?.map_gaps && !(run?.completed_tasks?.length || Number(run?.completed_tasks)>0) && !(run?.tasks?.length || Number(run?.tasks)>0) && run?.intent?.task!=='full'?tr('최신 결과'):run?.map_gaps?text('완료 · 일부 확인 불가','Completed · some parts unconfirmed'):text('완료','Completed'), failed:text('실패','Failed'), cancelled:text('취소됨','Cancelled')
  })[run?.state] || '';
  // 「분석하기」 버튼 뒤에 붙는 짧은 상태: 진행 중이면 저장한 작업 수/전체.
  const shortState = () => {
    // 오래된 자세한 설명만 있고 「분석하기」가 부를 것이 없으면(calls 0) 다시 분석하라고 하지 않는다.
    if (!active() && liveBoard()?.totals?.stale > 0 && liveBoard()?.calls?.total > 0) return text('다시 분석 필요','Reanalysis needed');
    if (!run) return '';
    if (active() && !run.cancel_requested) {
      // The same count as the panel: Claude requests used out of those announced (a full run's board), else saved tasks.
      const b = run.unit_board;
      if (b?.announced?.total) return Object.values(b.used || {}).reduce((n,c)=>n+c,0) + '/' + b.announced.total;
      const done = Array.isArray(run.completed_tasks) ? run.completed_tasks.length : Number(run.completed_tasks || 0);
      const left = Number.isInteger(run.tasks) ? run.tasks : (run.tasks || []).length;
      return done + left ? done + '/' + (done + left) : text('진행 중','Running');
    }
    return stateLabel();
  };
  function schedule(token) {
    clearTimeout(timer);
    if (!current(token) || document.hidden) return;
    if (active()) timer = setTimeout(() => check(), 1500);
    // While the panel is open, a run started elsewhere (MCP, another window) is noticed by a cheap read of the latest run.
    else if (shown()) timer = setTimeout(() => peek(token), 4000);
  }
  async function peek(token) {
    let value=null;try{value=decode(await invoke('analysis_run_status',{scope:scope(),view:'latest'}));}catch{}
    if(!current(token))return;
    if(value && (value.id!==run?.id || value.state!==run?.state))void check();else schedule(token);
  }
  async function accept(value, token) {
    if (!current(token)) return;
    // A full run publishes names, groups and the service structure to the map; one seen running here reloads them when it ends.
    const fullEnded = !!value && active() && run.id === value.id && value.intent?.task === 'full' && !value.intent.only && value.state === 'completed' && !loaded.has(value.id);
    run = value; error = null;
    if(value && Array.isArray(value.saved_scope_overviews) && mapResults && mapResults.pin.project===scope().project && mapResults.pin.branch===scope().branch && mapResults.pin.lang===scope().lang && (!scope().repository || scope().repository===mapResults.pin.repository)){
      rememberScopes(mapResults,value);showMapBadges();
    }
    paint();
    // Use the existing analysis-only read: never collect or move change history.
    if (fullEnded || !['overview','full'].includes(run?.intent?.task) && sameScope() && !active() && (run.state === 'completed' || (run.completed_tasks?.length || Number(run.completed_tasks)>0)) && !loaded.has(run.id)) {
      const id = run.id; loaded.add(id);
      try { await reloadAnalysisOnly(() => current(token) && run?.id === id); }
      catch { if (current(token)) { loaded.delete(id); error = {code:'result_read_failed'}; paint(); } }
    }
    schedule(token);
  }
  const catalog=requested=>invoke('analysis_run_status',{scope:requested,view:'catalog'}).then(decode);
  async function readResource(ref) {
    if(ref.files && ref.items)return ref;
    const value=decode(await invoke('analysis_run_status',{view:'resource',scope:{...scope(),repository:ref.repository},resource:ref.resource}));
    return value && value.commit===ref.commit && value.configuration===ref.configuration && value.repository===ref.repository && value.resource===ref.resource?value:null;
  }
  async function check(refreshCatalog=false) {
    const token = epoch, version = revision;
    if (!S.project || document.hidden || !current(token) || checking === token) return;
    checking = token;
    try {
      let value;
      if(active() && !refreshCatalog){
        const progress=decode(await invoke('analysis_run_status',{view:'progress',runId:run.id}));
        if(progress && activeStates.has(progress.state))value={...run,...progress};
      }
      if(!value)value=await catalog(scope());
      if(value && S.analysisChoice?.task==='scope_overview'){
        const refs=value.saved_scope_overviews || [];
        const ref=refs.find(group=>group.resource===S.analysisChoice.detailTarget && group.repository===scope().repository);
        if(ref && !ref.files){
          const detail=await readResource(ref);
          value={...value,saved_scope_overviews:refs.filter(g=>g!==ref).concat(detail || [])};
        }
      }
      if (current(token) && version === revision) await accept(value, token);
      if (current(token) && !active() && S.agentPurpose==='analysis') void loadBoard(token);
    } catch (value) { if (current(token) && version === revision) { error = value; paint(); schedule(token); } }
    finally { if (checking === token) checking = null; schedule(token); }
  }
  function syncScope() {
    const next = key();
    if (next === scopeKey) return;
    scopeKey = next; epoch++; revision++; clearTimeout(timer); checking = null; loadingBoard = false; boardQuick = null;
    run = null; busy = false; error = null;
    if (S.project) void check();
  }
  let providerJob = null;
  function providers() {
    // A caller that must know the account (startBriefing) waits for the check already under way.
    if (providerJob) return providerJob;
    providerBusy = true; paint();
    providerJob = (async () => {
      try { provider = decode(await invoke('analysis_providers', {}))?.providers?.find(p => (p.id || p.provider) === 'claude') || {error_code:'CLI_UNAVAILABLE'}; }
      catch { provider = {error_code:'CLI_UNAVAILABLE'}; }
      finally { providerBusy = false; providerJob = null; paint(); }
    })();
    return providerJob;
  }
  // An entry point (변경 설명, 동작 과정, 프로그램이 하는 일, 서버 경로 설명) starts a new run for the panel's choice at once.
  // An active run is only shown; current(): the saved result needs no run. An unusable account stays visible through html().
  async function startRun(current=()=>false) {
    syncScope();
    if (!provider) await providers();
    await check();
    if (active()) return;
    if (current()) { setStatus(tr('최신 결과')); return; }
    try { const choice=intent(); if (choice.task==='resources' && !(choice.max_calls>0)) return; }
    catch (value) { error = value; paint(); return; }
    run = null; error = null; paint();  // an earlier run of this scope is not the state of this press
    await execute('analysis_run_start');
  }
  const startBriefing = () => startRun(() => S.briefings?.[S.branch]?.[S.lang]?.state === 'saved');
  async function execute(command) {
    syncScope();
    if (busy || !S.project || (command !== 'analysis_run_cancel' && !usable())) return;
    if (command === 'analysis_run_start' && active()) return;
    if (command === 'analysis_run_retry' && (!sameScope() || !['failed','cancelled'].includes(run?.state))) return;
    if (command === 'analysis_run_cancel' && (!active() || run.cancel_requested)) return;
    const token = epoch, args = command === 'analysis_run_start' ? {scope:{...scope(),intent:intent()}, expectedAccount:provider.account} : {runId:run.id};
    if (command === 'analysis_run_retry') args.expectedAccount = provider.account;
    revision++; busy = true; error = null; clearTimeout(timer); paint();
    try { await accept(decode(await invoke(command, args)), token); }
    catch (value) { if (current(token)) { error = value; paint(); if (errorCode(value) === 'already_running') { await check(); if (active()) { error = null; paint(); } } } }
    finally { if (current(token)) { busy = false; paint(); schedule(token); } }
  }
  function mapPin() {
    const m=M(),repository=S.moduleGraph?.repository || '';
    const index=(m?.structure_indexes || [m?.structure_index]).find(i=>i && (i.repository || '')===repository);
    if(!index)return null;
    const repo=S.projectInfo?.repositories?.find(r=>r.id===repository);
    if(repo?.config_changed)return null;
    return {project:S.project,repository,branch:S.branch,lang:S.lang,commit:index.commit,configuration:repo?.fingerprint,loadToken:S.loadToken};
  }
  function rememberScopes(cache,value) {
    if(!value || cache!==mapResults)return;
    const pin=cache.pin,configuration=pin.configuration;
    const resource=S.analysisChoice?.task==='saved_scope'?S.analysisChoice.detailTarget:null;
    const opened=cache.groups.get(resource);
    cache.groups.clear();
    if(!configuration)return;
    for(const group of value.saved_scope_overviews || []){
      if(group.repository===pin.repository && group.commit===pin.commit && group.configuration===configuration){
        cache.groups.set(group.resource,group.resource===resource && opened?.files && !group.files?opened:group);
      }
    }
  }
  function showMapBadges() {
    const cache=mapResults;
    for(const button of document.querySelectorAll('#moduleGraph [data-saved-scope]')){
      button.hidden=!cache?.groups.has(button.dataset.savedScope);
      button.onclick=async e=>{
        e.preventDefault();e.stopPropagation();
        if(cache!==mapResults || cache.key!==JSON.stringify(mapPin()) || !cache.groups.has(button.dataset.savedScope))return;
        const group=cache.groups.get(button.dataset.savedScope);
        openAnalysisPanel('saved_scope',group.resource,cache.pin.repository);
        if(!group.files){
          const choice=S.analysisChoice;
          let detail;try{detail=await readResource(group);}catch{}
          if(cache!==mapResults || cache.key!==JSON.stringify(mapPin()) || S.analysisChoice!==choice)return;
          if(!detail){cache.groups.delete(group.resource);showMapBadges();paint();return;}
          cache.groups.set(group.resource,detail);
          if(detail.feature_groups?.length)openedFeature=overviewKey(detail)+0;
          paint();
        }else if(group.feature_groups?.length){openedFeature=overviewKey(group)+0;paint();}
      };
    }
  }
  function bindMapResults() {
    if(!document.querySelector('#moduleGraph [data-saved-scope]'))return;
    const pin=mapPin();if(!pin){mapResults=null;showMapBadges();return;}
    const key=JSON.stringify(pin);
    if(mapResults?.key===key){showMapBadges();return;}
    const cache={pin,key,groups:new Map()};mapResults=cache;
    const requested={project:pin.project,repository:pin.repository,branch:pin.branch,lang:pin.lang};
    (async()=>{
      const value=await catalog(requested);
      rememberScopes(cache,value);
      if(cache===mapResults && JSON.stringify(mapPin())===key)showMapBadges();
    })().catch(()=>{if(cache===mapResults)mapResults=null;});
  }
  function savedScopeHtml() {
    const group=savedOverviews()[0];
    if(!group)return text('저장한 설명을 읽지 못했다.','Saved explanation unavailable.');
    if(!group.files)return skeletonHtml('rows');
    return `${commitLine(group)}${overviewTree(group)}`;
  }
  const commitLine=group=>`<p class="s">${text('커밋','Commit')} · <code>${esc(group.commit.slice(0,8))}</code></p>`;
  function savedOverviews() {
    if(S.analysisChoice?.task==='saved_scope'){
      const group=mapResults?.key===JSON.stringify(mapPin()) && mapResults.groups.get(S.analysisChoice.detailTarget);
      return group?[group]:[];
    }
    const scoped=S.analysisChoice?.task==='scope_overview';
    const groups=scoped?(run?.saved_scope_overviews || []):(run?.saved_overviews || (run?.branch===S.branch && run?.lang===S.lang ? Object.values(run.overviews || {}) : []));
    return groups.filter(group=>{
      if(scoped && (group.resource!==S.analysisChoice.detailTarget || group.repository!==scope().repository))return false;
      const repo=S.projectInfo?.repositories?.find(r=>r.id===group.repository);
      const commit=repo?.commits?.[S.branch];
      return (!scope().repository || scope().repository===group.repository) && commit && group.commit.startsWith(commit)
        && repo.fingerprint===group.configuration && !repo.config_changed;
    });
  }
  const overviewKey = group => JSON.stringify([S.project,S.branch,S.lang,group.repository,group.commit,group.configuration,group.resource]);
  function overviewIndex(group) {
    const map=S.maps?.[S.branch];
    return map?.structure_indexes?.find(i=>i.repository===group.repository && i.commit===group.commit);
  }
  function resourcesIn(index) {
    const flow=index?.service_flow || {};
    return [...new Set([...flow.feature_groups || [],...flow.registered_route_groups || []].map(group=>group.resource))];
  }
  function remainingScopes(group) {
    if(group.resource || !Array.isArray(group.scope_coverage?.selected))return [];
    const sampled=new Set(group.scope_coverage.selected);
    return resourcesIn(overviewIndex(group)).filter(resource=>!sampled.has(resource));
  }
  function savedStages(details) {
    const rows=new Map();
    for(const detail of details || []){
      const kind=detail.kind;
      const label=kind==='action' ? detail.label || detail.event
        : kind==='data' && ['read','write'].includes(detail.operation) && detail.model
          ? text(detail.operation==='read'?'모델 읽기':'모델 쓰기',detail.operation==='read'?'Model read':'Model write')+' · '+detail.model : '';
      if(!label || !detail.evidence?.length)continue;
      const key=JSON.stringify([kind,label]);
      if(!rows.has(key))rows.set(key,{kind,label,sites:new Map()});
      for(const site of detail.evidence)rows.get(key).sites.set(JSON.stringify([site.file,site.line]),site);
    }
    return [...rows.values()].map(({kind,label,sites})=>`<div ${kind==='action'?'data-flow-actions':'data-flow-storage'}><details class="sect"><summary>${esc(label)}</summary>${[...sites.values()].map(site=>`<div class="s"><code>${esc(site.file)}:${esc(site.line)}</code></div><pre>${esc(site.quote)}</pre>`).join('')}</details></div>`).join('');
  }
  function savedWorkspace(group) {
    const valid=site=>site?.file && site.line>0 && site.quote;
    const packages=(group.workspace_packages || []).filter(pkg=>pkg.name && valid(pkg.registration) && valid(pkg.workspace));
    if(!packages.length)return '';
    const cite=site=>`<div class="s"><code>${esc(site.file)}:${esc(site.line)}</code></div><pre>${esc(site.quote)}</pre>`;
    const rows=packages.map(pkg=>{
      const description=pkg.description && valid(pkg.description_evidence);
      const edges=(group.workspace_dependencies || []).filter(edge=>edge.source===pkg.name && valid(edge.evidence));
      const deps=edges.map(edge=>`<div><b>${esc(edge.target)}</b> · <code>${esc(edge.kind)} · ${esc(edge.specifier)}</code>${cite(edge.evidence)}</div>`).join('');
      return `<details class="sect" data-saved-package><summary><strong>${esc(pkg.name)}</strong>${description?' · '+esc(pkg.description):''}</summary>${cite(pkg.registration)}${cite(pkg.workspace)}${description?cite(pkg.description_evidence):''}${deps}</details>`;
    }).join('');
    const total=group.workspace_coverage?.verified_packages;
    const count=Number.isInteger(total) && total>=packages.length?`${packages.length}/${total}`:String(packages.length);
    const matched=group.workspace_coverage?.matched_manifests;
    const coverage=Number.isInteger(total) && matched>total?`<span class="s">${text('지도에서 확인','Indexed in map')} · ${total}/${matched}</span>`:'';
    return `<section><h4>${text('개요에 포함된 패키지','Packages sampled')} · ${count}</h4>${coverage}${rows}</section>`;
  }
  function claimEvidence(item) {
    const sites=[item,...item.evidence || []].filter(site=>site?.file && site.line>0 && site.quote);
    if(!sites.length)return '';
    const unique=new Map(sites.map(site=>[JSON.stringify([site.file,site.line]),site]));
    const citations=[...unique.values()].map(site=>`<div class="s"><code>${esc(site.file)}:${esc(site.line)}</code></div><pre>${esc(site.quote)}</pre>`).join('');
    return `<details data-claim-evidence><summary>${text('코드 근거','Code evidence')} · ${unique.size}</summary>${citations}</details>`;
  }
  function overviewTree(group) {
    const files=group.files.map(file=>{
      const items=group.items.filter(item=>item.file===file);
      const nodes=items.map(item=>`<li><b>${esc(item.name)}</b>
        ${item.description ? `<p>${esc(item.description)}</p>` : ''}
        ${esc([item.method,item.path,item.function].filter(Boolean).join(' '))}
        ${claimEvidence(item)}</li>`).join('');
      return `<li>${text('파일','File')} · <code>${esc(file)}</code>${nodes ? `<ul>${nodes}</ul>` : ''}</li>`;
    }).join('');
    const index=overviewIndex(group);
    const edgesInSource=index?.service_flow?.connections || [];
    const sameSite=(a,b)=>!!a && !!b && a.file===b.file && a.line===b.line;
    const edgeHtml=edge=>{
      const matches=row=>row && row.method===edge.method && row.path===edge.path && sameSite(row.client,edge.client) && sameSite(row.server,edge.server);
      const registration=edge.kind==='server_registration';
      const live=registration?index?.service_flow?.registered_routes?.find(row=>row.method===edge.method && row.path===edge.path && sameSite(row.server,edge.server)):edgesInSource.find(matches);
      const match=live || (matches(edge.source_connection)?edge.source_connection:null);
      const evidence=(file,line)=>`<code>${esc(file)}:${esc(line)}</code>`;
      const stored=!live && savedStages(edge.details);
      const stages=stored || (match?flowActions(match.actions,evidence)+flowDataSteps(match.data_steps,evidence):'');
      const basis=edge.basis || match?.basis;
      const condition=basis==='path_template'?` · ${text('경로 패턴이 맞을 때','If the path pattern matches')} <code>${esc(edge.server_path || match?.server_path)}</code>`:basis==='declared_defaults'?` · ${(registration?text('설정 기본값','Configuration defaults'):text('설정·클라이언트 기본값에서 일치','Matches configured client and server defaults'))}`:'';
      const filters=(edge.details || []).filter(d=>d.kind==='conditional_filter' && typeof d.when==='boolean' && d.evidence?.length>=2);
      const filterHtml=filters.map(d=>{
        const claim=group.items.find(item=>d.evidence.every(site=>[item,...item.evidence || []].some(proof=>sameSite(proof,site))));
        return `<details class="sect" data-saved-filter><summary>${text('조회 필터','Query filter')} · ${esc(d.model)} · ${d.when?text('조건이 참일 때','When true'):text('조건이 거짓일 때','When false')}</summary>${claim?`<p>${esc(claim.description)}</p>${claimEvidence(claim)}`:d.evidence.map(site=>`<div class="s"><code>${esc(site.file)}:${esc(site.line)}</code></div><pre>${esc(site.quote)}</pre>`).join('')}</details>`;
      }).join('');
      return `<li><b>${esc(edge.method)} ${esc(edge.path)}</b>${condition}<ul>${[
        [text('요청 코드','Request code'),edge.client],[text('서버 함수','Server handler'),edge.server]
      ].filter(([,side])=>side).map(([label,side])=>`<li>${label} · ${evidence(side.file,side.line)}<pre>${esc(side.quote)}</pre></li>`).join('')}</ul>${stages}${filterHtml}</li>`;
    };
    const edges=group.connections || [];
    const byId=new Map(edges.filter(edge=>Number.isInteger(edge.id)).map(edge=>[edge.id,edge]));
    const grouped=new Set();
    const features=(group.feature_groups || []).map((feature,i)=>{
      const members=(feature.connection_ids || []).map(id=>byId.get(id)).filter(Boolean);
      if(!members.length)return '';
      members.forEach(edge=>grouped.add(edge.id));
      const endpoints=members.flatMap(edge=>[edge.client,edge.server]).filter(Boolean);
      const item=group.items.find(item=>item.description && endpoints.some(side=>side.file===item.file && side.line===item.line));
      const description=item?.description || members.map(edge=>edge.method+' '+edge.path).join(' · ');
      const key=overviewKey(group)+i,open=openedFeature===key;
      const conditional=members.some(edge=>['path_template','declared_defaults'].includes(edge.basis) || (edge.details || []).some(d=>d.kind==='conditional_filter'));
      const chips=`${members.slice(0,2).map(edge=>`<code class="chip mono">${esc(edge.method)} ${esc(edge.path)}</code>`).join('')}${members.length>2?`<span class="chip">+${members.length-2}</span>`:''}${conditional?`<span class="chip warn">${text('조건','Conditional')}</span>`:''}`;
      return `<details class="sect"${open?' open':''}><summary class="feature-row disclosure" data-overview-feature="${esc(key)}"><strong>${esc(feature.name)}</strong>${item?.role?`<span class="role">${esc(item.role)}</span>`:''}<span class="chips">${chips}</span></summary>${open?`<p>${esc(description)}</p>${item?.evidence?.length?claimEvidence(item):''}<ul>${members.map(edgeHtml).join('')}</ul>`:''}</details>`;
    }).join('');
    const commands=(group.cli_entries || []).filter(entry=>entry.command && entry.registration?.quote && entry.registration.line>0).map(entry=>{
      const cobra=entry.kind==='cobra_subcommand';
      const rows=[
        [text('상위 명령','Parent command'),entry.parent_evidence],
        [cobra?text('부모·하위 명령','Parent and subcommand'):text('명령 등록','Command declaration'),entry.registration],
        [cobra?text('하위 명령 선언','Subcommand declaration'):text('실행하는 코드','Entry point'),entry.target_evidence],
        [text('설명','Description'),entry.description_evidence],
        [text('실행 함수','Command handler'),entry.handler_evidence]
      ];
      const citations=rows.filter(([,site])=>site?.quote && site.line>0).map(([label,site])=>`<div class="s">${label} · <code>${esc(site.file)}:${esc(site.line)}</code></div><pre>${esc(site.quote)}</pre>`).join('');
      const target=entry.target_file && !entry.target_evidence?`<p class="s">${text('대상 파일','Target file')} · <code>${esc(entry.target_file)}</code></p>`:'';
      return `<details class="sect" data-saved-command><summary><strong class="mono">${esc(entry.command)}</strong>${entry.description && entry.description_evidence?' · '+esc(entry.description):''}</summary>${citations}${target}</details>`;
    }).join('');
    const remaining=edges.filter(edge=>!grouped.has(edge.id));
    const title=features?text('그 밖의 요청','Other requests'):(remaining.length && remaining.every(edge=>edge.kind==='server_registration')?text('서버 경로','Server routes'):text('코드에서 확인한 요청 연결','Request connections in source'));
    const remainingFlow=remaining.length?`<figure class="overview-tree"><figcaption>${title}</figcaption><ul>${remaining.map(edgeHtml).join('')}</ul></figure>`:'';
    const flow=features && remaining.length?`<details><summary>${title} · ${remaining.length}</summary><ul>${remaining.map(edgeHtml).join('')}</ul></details>`:remainingFlow;
    const sources=`<figure class="overview-tree"><figcaption>${text('파일별 기능 구조도','Feature diagram by source file')}</figcaption><ul>${files}</ul></figure>`;
    const workspace=savedWorkspace(group);
    return features || commands || workspace?`<section class="overview-tree"><h4>${text('기능별 개요','Features')} ${beta()}</h4>${workspace}${commands}${features}</section>${flow}<details><summary>${text('파일별 근거','Evidence by file')}</summary>${sources}</details>`:`${flow}${sources}`;
  }
  function overviewHtml() {
    return savedOverviews().map((group,index)=>{
      const key=overviewKey(group);
      const open=openedOverview===key || (openedOverview===null && group.format==='overview-v1');
      const coverage=group.scope_coverage;
      const scopeChip=coverage?.total ? `<span class="chip warn">${text('서버 경로','Server routes')} ${coverage.selected.length}/${coverage.total} · ${text('표본','sample')}</span>` : '';
      const resources=open?remainingScopes(group):[];
      const local=resources.length?`<div class="ctl"><label>${text('개요에 없는 서버 경로','Server routes outside this overview')} <select id="overviewLocalScope${index}">${resources.map(resource=>`<option>${esc(resource)}</option>`).join('')}</select></label><button class="btn quiet" id="overviewOpenScope${index}">${text('지도에서 열기','Open in map')}</button></div>`:'';
      return `<details class="sect overview-head"${open?' open':''}><summary class="disclosure" id="savedOverview${index}"><span>${group.resource?text('서버 경로 설명','Server route explanation'):text('첫 개요','Initial overview')} · ${esc(group.repository ? connectionDisplayName(group.repository) : S.project)}</span>
        <span class="chips"><code>${esc(group.commit.slice(0,8))}</code><span class="chip">${text('표본 파일','Sampled files')} ${group.files.length}</span><span class="chip">${text('항목','Items')} ${group.items.length}</span>${scopeChip}</span></summary>
        ${open ? `<div>${overviewTree(group)}${local}</div>` : ''}</details>`;
    }).join('');
  }
  function localResourceCount() {
    const map=S.maps?.[S.branch],repo=scope().repository;
    const indexes=map?.structure_indexes || (map?.structure_index?[map.structure_index]:[]);
    return indexes.filter(index=>!repo || index.repository===repo).reduce((n,index)=>n+resourcesIn(index).length,0);
  }

  // ---- Full code analysis: units are saved as they finish and read as a map and cards, not as a wall of text ----
  const KINDS={route:['서버 경로','Server routes'],screen:['화면','Screens'],program:['프로그램','Programs'],package:['패키지','Packages'],cli:['CLI','CLI'],folder:['폴더','Folders'],map:['지도','Map'],system:['서비스 구성','Service structure'],groups:['기능 묶음','Feature groups']};
  const MAP_KINDS=['map','system','groups'];
  const UNIT_STATES={saved:['저장됨','Saved'],explained:['자세한 설명 있음','Detailed explanation'],named:['이름·설명 있음','Named and described'],working:['분석 중','Analyzing'],local:['앱에서 확인','Checked by the app'],pending:['설명 없음','No explanation'],failed:['설명 맞지 않음',"Didn't match code"],stale:['오래됨','Outdated']};
  // A unit's saved state is its detailed explanation; the map rows (groups, service structure) are simply saved.
  const stateText=row=>row.state==='saved' && !MAP_KINDS.includes(row.kind)?text(...UNIT_STATES.explained):text(...UNIT_STATES[row.state]);
  const legendKey=row=>row.state==='saved' && !MAP_KINDS.includes(row.kind)?'explained':row.state;
  const STATE_ORDER=['working','explained','saved','named','local','failed','stale','pending'];
  const LOCAL_KINDS={doc:['문서','Documents'],data:['데이터','Data'],support:['테스트·외부 코드','Tests and vendored code']};
  let unitEdges=new Map(),linkStore={scope:'',repos:{}};
  const REASONS={secret:['비밀 파일','Credential files'],binary:['이미지·바이너리','Binary files'],large:['300KB 초과','Over 300KB'],generated:['생성·잠금 파일','Generated or lock files']};
  const SAMPLE_FILES=4;
  let board=null,boardQuick=null,boardScope='',boardError=null,unitFilter='all',unitLimit=24,openedUnit=null,loadingBoard=false,unitRows=[];
  const unitDetails=new Map();
  const beta=()=>`<span class="chip beta">${text('베타','Beta')}</span>`;
  const boardScopeKey=()=>JSON.stringify([scope(),S.loadToken]);
  const fullRun=()=>!!run && run.intent?.task==='full' && Object.entries(scope()).every(([name,value])=>run[name]===value);
  const liveBoard=()=>fullRun() && run.unit_board && (active() || !run.unit_board.only) ? run.unit_board : boardScope===boardScopeKey() ? board : null;
  const unitKey=row=>JSON.stringify([row.repo,row.id]);
  async function loadBoard(token) {
    const requested=boardScopeKey();
    // A scope change (syncScope) clears loadingBoard, so a load dropped by it never blocks the next one.
    if(!S.project || loadingBoard===requested)return;
    loadingBoard=requested;boardQuick=null;
    // The pinned commit and file counts arrive at once; the units follow as soon as they are calculated.
    if(!liveBoard())paint();
    void invoke('analysis_run_status',{scope:scope(),view:'units_quick'}).then(decode).then(value=>{
      if(current(token) && loadingBoard && Array.isArray(value?.repositories)){boardQuick=value;if(!liveBoard())paint();}
    }).catch(()=>{});
    // The local signal scan (which sets the map's exact call count) runs beside the unit list and never blocks it.
    const scanned=invoke('analysis_run_status',{scope:scope(),view:'signals'}).then(decode).then(value=>value?.ready===true).catch(()=>false);
    try {
      let value=decode(await invoke('analysis_run_status',{scope:scope(),view:'units'}));
      if(!current(token))return;
      boardScope=requested;board=Array.isArray(value?.repositories)?value:null;boardError=null;unitDetails.clear();
      if(board?.signals==='pending'){
        paint();
        const ready=await scanned;
        if(!current(token))return;
        if(ready){value=decode(await invoke('analysis_run_status',{scope:scope(),view:'units'}));if(!current(token))return;if(Array.isArray(value?.repositories))board=value;}
      }
    } catch(value) { if(current(token)){boardScope=requested;board=null;boardError=value;} }
    finally { if(current(token)){loadingBoard=false;boardQuick=null;} }
    if(current(token))paint();
  }
  function unitSummary(b) {
    const cover=b.repositories.reduce((sum,repo)=>{
      const c=repo.coverage || {};sum.tracked+=c.tracked || 0;sum.inside+=c.in_units || 0;sum.plain+=c.plain || 0;sum.local+=c.local || 0;sum.truncated=sum.truncated || !!c.truncated;
      for(const [reason,count] of Object.entries(c.excluded || {}))sum.excluded[reason]=(sum.excluded[reason] || 0)+count;
      return sum;
    },{tracked:0,inside:0,plain:0,local:0,truncated:false,excluded:{}});
    const out=Object.values(cover.excluded).reduce((a,n)=>a+n,0);
    const reports=b.repositories.map(r=>r.map_coverage).filter(Boolean);
    const readLocal=reports.length?reports.reduce((n,r)=>n+(r.files || 0),0):cover.tracked-out;
    const ai=Math.max(0,cover.inside-cover.local);
    const reasons=Object.entries(cover.excluded).map(([reason,count])=>`<li><span>${text(...(REASONS[reason] || [reason,reason]))}</span><b>${count}</b></li>`).join('');
    return `<div class="unit-scope" data-unit-scope><p class="chips"><span class="chip">${text('AI에 보낸 파일','Files sent to AI')} ${ai}/${cover.tracked}</span> <span class="chip">${text('앱이 읽은 파일','Files read by the app')} ${readLocal}</span>${cover.local?` <span class="chip">${text('앱에서만 확인한 파일','Files checked by the app only')} ${cover.local}</span>`:''}${out?` <span class="chip warn">${text('제외한 파일','Excluded files')} ${out}</span>`:''}${cover.plain?` <span class="chip">${text('일반 텍스트 파일 '+cover.plain+'개 포함','Includes '+cover.plain+' plain text files')}</span>`:''}${cover.truncated?` <span class="chip warn">${text('파일이 많아 일부만 읽었다','Too many files; only some were read')}</span>`:''} <span class="chip">${text('분석 항목마다 표본 파일 최대 '+SAMPLE_FILES+'개','Up to '+SAMPLE_FILES+' sample files per item')}</span></p>${reasons?`<ul class="unit-excluded">${reasons}</ul>`:''}</div>`;
  }
  function localDetail(group) {
    const kinds=Object.entries(group.kinds || {}).map(([k,n])=>`<span class="chip">${text(...(LOCAL_KINDS[k] || [k,k]))} ${n}</span>`).join('');
    const files=(group.files || []).map(f=>`<li><code>${esc(f)}</code></li>`).join('');
    const more=group.file_count>(group.files || []).length?`<p class="s">+${group.file_count-group.files.length}</p>`:'';
    return `<p class="chips">${kinds}<span class="chip">${text('파일','Files')} ${group.file_count}</span></p><p class="s">${text('앱이 직접 읽은 파일이다. AI에는 보내지 않았다.','Read by the app only. Not sent to the AI.')}</p><details><summary>${text('파일 목록','Files')}</summary><ul class="unit-files">${files}</ul>${more}</details>`;
  }
  function linkChips(index) {
    const e=unitEdges.get(index);if(!e || !(e.out.length+e.in.length))return '';
    const chips=list=>list.map(i=>`<button class="chip" type="button" data-unit-link="${i}">${esc(unitRows[i].name)}</button>`).join('');
    return `<div class="unit-links">${e.out.length?`<p class="chips"><span class="s">${text('사용 →','Uses →')}</span>${chips(e.out)}</p>`:''}${e.in.length?`<p class="chips"><span class="s">${text('← 사용됨','← Used by')}</span>${chips(e.in)}</p>`:''}</div>`;
  }
  // The unit a card run is explaining: marked working on the live board, or the requested target before the board says so.
  const running=row=>row.state==='working' || active() && !!run?.intent?.only?.some(t=>t.repository===row.repo && t.target===row.id);
  function unitDetail(row) {
    if(running(row))return `<p class="chips"><span class="chip" role="status"><span class="spin" aria-hidden="true"></span> ${text(...UNIT_STATES.working)}</span></p>`;
    if(['pending','named'].includes(row.state))return `<p class="chips"><span class="chip">${text('파일','Files')} ${row.count}</span></p>`;
    if(row.state==='failed')return `<p class="s">${text("AI 설명이 코드와 맞지 않아 저장하지 않았다. 「다시 설명」을 누르면 다시 만든다.","The AI explanation didn't match the code, so it wasn't saved. Press “Explain again” to retry.")}</p>`;
    const group=unitDetails.get(unitKey(row));
    if(group===undefined)return skeletonHtml('rows');
    if(group?.local)return localDetail(group);
    if(!group || !group.files)return `<p class="s">${text('저장한 설명을 읽지 못했다.','Saved explanation unavailable.')}</p>`;
    return `${group.stale?`<p class="s">${text('이전 코드 기준','Based on older code')}</p>`:''}${commitLine(group)}${overviewTree(group)}`;
  }
  const canExplain=()=>usable() && !providerBusy && !busy && !active();
  function explainButton(row,index) {
    if(MAP_KINDS.includes(row.kind) || running(row) || !['pending','named','failed','local','stale'].includes(row.state))return '';
    const label=['stale','failed'].includes(row.state)?text('다시 설명','Explain again'):text('AI 설명 만들기','Explain with AI');
    return `<p class="unit-ask"><button class="btn" type="button" data-unit-explain="${esc(unitKey(row))}" ${canExplain()?'':'disabled'}>${label}</button><span class="chip">${text('이 코드를 Claude에 보낸다 · Claude 요청 1번','Sends this code to Claude · 1 Claude request')}</span>${beta()}</p>`;
  }
  function unitCard(row,index,multi) {
    const mapRow=MAP_KINDS.includes(row.kind),navigates=mapRow && row.state==='saved';
    const open=openedUnit===unitKey(row),expandable=!mapRow;
    const state=stateText(row);
    const title=mapRow?text(...KINDS[row.kind]):esc(row.name);
    const body=open && expandable?(row.what?`<p class="s">${esc(row.what)} <span class="chip">${text('AI 해석','AI interpretation')}</span></p>`:'')+linkChips(index)+unitDetail(row)+explainButton(row,index):'';
    const head=`<i class="unit-dot" aria-hidden="true"></i><strong>${title}</strong><span class="chips">${mapRow?'':`<span class="chip">${text(...(KINDS[row.kind] || [row.kind,row.kind]))}</span>`}${multi?`<span class="chip">${esc(connectionDisplayName(row.repo))}</span>`:''}${row.detail==='reused'?`<span class="chip">${text('코드 변경 없음','Code unchanged')}</span>`:''}</span><span class="unit-state chip" data-tone="${running(row)?'working':legendKey(row)}">${running(row)?'<span class="spin" aria-hidden="true"></span> ':''}${state}</span>`;
    // An item card opens in place (details; its explanation is read after the first open). A map row (map, service structure, feature groups) is not an expander: once saved it moves to that view.
    const card=expandable?`<details${open?' open':''}><summary class="unit-head disclosure" data-unit-open="${index}">${head}</summary>${body}</details>`
      :`<button class="unit-head" type="button" data-unit-open="${index}" ${navigates?'':'aria-disabled="true"'}>${head}</button>`;
    return `<li class="unit-card" data-state="${row.state}" data-unit-card="${index}">${card}</li>`;
  }
  // Board load failures: a refresh reason is a step to take (info, with the shared refresh button); anything else failed to read.
  const refreshReason = value => /\bRefresh\b/.test(decodeError(value).message || String(value ?? ''));
  function boardProblemHtml(value, retryId) {
    if (refreshReason(value)) return noticeHtml({tone:'info',title:text('코드가 바뀌어 분석할 목록을 다시 만들어야 한다.','The code changed, so the list to analyze must be rebuilt.'),
      actions:[{id:'refreshForUnits',label:'\u21bb '+text('새로고침','Refresh'),primary:true,attrs:typeof refreshAttr==='function'?refreshAttr():''}]});
    return noticeHtml({title:text('분석할 목록을 읽지 못했다.',"Couldn't load the list to analyze."),line:typeof plainReason==='function'?plainReason(decodeError(value).message):'',raw:decodeError(value).message,actions:[{id:retryId,label:text('다시 읽기','Load again')}]});
  }
  // The board owns the one main action for the full analysis (and a first overview that has a board).
  const isFullReady=()=>{const choice=intent();return choice.task==='full' || choice.task==='overview' && S.analysisChoice?.task!=='scope_overview' && !!liveBoard()?.repositories;};
  const retryWarned=()=>sameScope() && run.state==='failed' && errorCode(run.error)==='interrupted' && run.input_stats?.calls>0;
  // What keeps the full analysis from running: account, a refused start or a failed run. Shown at the top of the board.
  function blockingHtml() {
    const b=liveBoard(),boardStart=(b?.calls?.total ?? 0)>0 && (b?.totals?.units ?? 0)>0;
    const retryWarning=retryWarned();
    const issue=error || (!retryWarning && run?.error) || (fullRun() && run.state==='cancelled' ? {code:'CANCELLED'} : null);
    const canStart=usable() && !providerBusy && !busy && !active();
    return [boardStart?'':providerBusy?`<p>${checkingHtml()}</p>`:provider && !usable()?issueHtml(provider,[{id:'checkAppAnalysis',label:text('계정 확인','Check account')}]):'',
      retryWarning?`<div id="retryDeliveryWarning">${noticeHtml({title:text('분석이 멈췄다.','Analysis was interrupted.'),line:text('「현재 코드로 다시 시도」를 누르면 같은 코드가 Claude에 한 번 더 갈 수 있다.','Claude may already have received the last request. “Retry with current code” may send it again.'),
        actions:[{id:'retryAppAnalysis',label:text('현재 코드로 다시 시도','Retry with current code'),attrs:`aria-describedby="retryDeliveryWarning" ${busy?busyAttr(true):canStart?'':'disabled'}`}]})}</div>`:'',
      issue?issueHtml(issue):''].join('');
  }
  let boardIncluded=false;
  function boardHtml() {
    boardIncluded=false;
    const b=liveBoard(),live=fullRun() && active();
    if(!b) {
      if(!boardError && loadingBoard){
        const quick=boardQuick?.repositories || [],files=quick.reduce((n,r)=>n+r.tracked,0),skipped=quick.reduce((n,r)=>n+Object.values(r.excluded || {}).reduce((a,c)=>a+c,0),0);
        const known=quick.length?` ${text('(파일 '+files+'개)','('+files+' files)')}`:'';
        return `<section class="sect unit-board" data-unit-board="loading" aria-busy="true"><p class="s" role="status">${text("함께 쓰는 파일을 찾는 중…","Finding files that work together\u2026")}${esc(known)}</p>${skeletonHtml('rows')}</section>`;
      }
      if(!boardError)return fullRun() && run.board_error?`<section class="sect unit-board" data-unit-board="error">${boardProblemHtml(run.board_error,'reloadRunBoard')}</section>`:'';
      return `<section class="sect unit-board" data-unit-board="error">${boardProblemHtml(boardError,'reloadUnitBoard')}</section>`;
    }
    const t={...b.totals},total=t.units || 0;
    if(!total)return '';
    const multi=b.repositories.length>1,starts={};
    if(!live){linkStore={scope:boardScopeKey(),repos:{}};for(const repo of b.repositories)if(repo.links)linkStore.repos[repo.repository]=repo.links;}
    else if(linkStore.scope!==boardScopeKey())linkStore={scope:'',repos:{}};
    let at=0;
    unitRows=b.repositories.flatMap(repo=>{starts[repo.repository]=at;at+=repo.units.length;return repo.units.map((row,ri)=>({repo:repo.repository,ri,id:row[0],kind:row[1],name:row[2],count:row[3],state:row[4],detail:row[5],what:row[6] || ''}));});
    unitEdges=new Map();
    for(const [repo,links] of Object.entries(linkStore.repos))for(const [from,to] of links){
      const a=starts[repo]+from,c=starts[repo]+to;if(!unitRows[a] || !unitRows[c])continue;
      for(const [x,y,k] of [[a,c,'out'],[c,a,'in']]){if(!unitEdges.has(x))unitEdges.set(x,{out:[],in:[]});unitEdges.get(x)[k].push(y);}
    }
    const openIndex=unitRows.findIndex(row=>unitKey(row)===openedUnit),linkedSet=new Set(openIndex>=0?[...(unitEdges.get(openIndex)?.out || []),...(unitEdges.get(openIndex)?.in || [])]:[]);
    const aiTotal=total-(t.local || 0);
    const explained=unitRows.filter(r=>legendKey(r)==='explained').length;
    const n={...t,explained,saved:t.saved-explained};
    const present=STATE_ORDER.filter(k=>n[k]);
    const bar=`<div class="unit-bar" role="img" aria-label="${t.saved || 0}/${aiTotal} · ${esc(present.map(k=>text(...UNIT_STATES[k])+' '+n[k]).join(', '))}">${present.map(k=>`<i data-state="${k==='explained'?'saved':k}" style="width:${(n[k]*100/total).toFixed(2)}%" title="${text(...UNIT_STATES[k])} ${n[k]}"></i>`).join('')}</div>`;
    const filters=`<div class="unit-legend" role="group" aria-label="${text('상태 필터','State filter')}"><button class="chip click" type="button" data-unit-filter="all" aria-pressed="${unitFilter==='all'}">${text('전체','All')} ${total}</button>${present.map(k=>`<button class="chip click" type="button" data-unit-filter="${k}" data-state="${k==='explained'?'saved':k}" aria-pressed="${unitFilter===k}"><i aria-hidden="true"></i>${text(...UNIT_STATES[k])} ${n[k]}</button>`).join('')}</div>${t.retired?`<p class="s unit-retired">${text('지금 코드에 없는 이전 분석 항목 '+t.retired+'개의 설명은 이전 기록에서만 볼 수 있다.',t.retired+' explanations of earlier items no longer in the code stay in history only and are not counted above.')}</p>`:''}`;
    const lanes=Object.keys(KINDS).filter(k=>unitRows.some(r=>r.kind===k)).map(kind=>{
      const set=unitRows.map((row,i)=>[row,i]).filter(([row])=>row.kind===kind);
      const done=set.filter(([row])=>['saved','named'].includes(row.state)).length,detailed=MAP_KINDS.includes(kind)?0:set.filter(([row])=>row.state==='saved').length;
      return `<div class="unit-lane"><span class="unit-kind">${text(...KINDS[kind])}<b>${done}/${set.filter(([row])=>row.state!=='local').length}</b></span><span class="unit-cells">${set.map(([row,i])=>`<button class="unit-cell" type="button" data-unit-cell="${i}" data-state="${row.state}" ${linkedSet.has(i)?'data-linked="1"':''} title="${esc(row.name)} · ${stateText(row)}" aria-label="${esc(row.name)} · ${stateText(row)}"></button>`).join('')}</span><small class="unit-detail">${detailed?text('자세히 '+detailed,'Detailed '+detailed):''}</small></div>`;
    }).join('');
    const rank=row=>STATE_ORDER.indexOf(legendKey(row));
    const listed=unitRows.map((row,i)=>[row,i]).filter(([row])=>unitFilter==='all' || legendKey(row)===unitFilter).sort((a,b)=>rank(a[0])-rank(b[0]) || a[1]-b[1]);
    const shown=listed.slice(0,unitLimit),opened=unitRows.findIndex(row=>unitKey(row)===openedUnit);
    if(opened>=0 && !shown.some(([,i])=>i===opened))shown.unshift([unitRows[opened],opened]);
    const hidden=listed.length-shown.length;
    const scanning=!live && b.signals==='pending';
    const usableNow=usable(),canStart=usableNow && !providerBusy && !busy && !active() && !scanning;
    const finished=fullRun() && ['failed','cancelled'].includes(run.state);
    const calls=b.calls?.total ?? 0,used=Object.values(b.used || {}).reduce((n,c)=>n+c,0);
    const rulesNote=b.repositories.some(r=>r.missing_rules?.length)?`<p class="s">${text('내장 읽기 규칙이 없는 언어는 먼저 읽기 규칙을 받아 연결을 읽는다.','Languages without built-in readers first get reading rules, then their connections are read.')}</p>`:'';
    const gaps=b.repositories.flatMap(r=>r.gaps || []);
    const gapNote=gaps.length?`<p class="s" role="status">${text('AI 해석이 없는 부분 '+gaps.length+'곳. 지도는 그대로 남는다.',gaps.length+' parts have no AI interpretation. The map stays.')}</p>`:'';
    const scopeHtml=`<details class="unit-calls" data-read-scope><summary>${text('읽기 범위','Reading range')}</summary><p class="s">${text('지도는 앱이 직접 계산한다. 이름·기능 묶음·서비스 구성은 AI가 지도 요약만 보고 해석한 것이다. 분석 항목의 설명은 그 항목의 코드 줄을 읽고 만든다.','The app calculates the map itself. Names, feature groups and the service structure are AI interpretations of a map summary only. An item\'s explanation is made from its code lines.')}</p>${rulesNote}${unitSummary(b)}</details>`;
    const start=live?`<div class="unit-run" role="status" aria-live="polite"><span class="chip">${text('Claude 요청','Claude requests')} ${used}/${b.announced?.total ?? calls}</span><button class="btn" id="cancelFullAnalysis" ${busy || run.cancel_requested?busyAttr(true):''}>${run.cancel_requested?text('취소 중…','Cancelling…'):text('분석 취소','Cancel analysis')}</button></div>`
      : scanning ? `<div class="unit-start"><span class="chips"><span class="chip" role="status">${text('파일 확인 중','Checking files')}</span></span><button class="btn primary" id="startFullAnalysis" disabled>${text('분석하기','Analyze')}</button></div>`
      : calls>0 && provider && !providerBusy && !usableNow ? issueHtml(provider,[{id:'checkFullAccount',label:text('계정 확인','Check account')}])
      : calls>0 ? `<div class="unit-start"><button class="btn primary" id="startFullAnalysis" ${busy?busyAttr(true):canStart?'':'disabled'}>${text('분석하기','Analyze')}</button>${accountChecking()?checkingHtml():''}${active()&&!live?`<span class="s" role="status">${text('다른 분석이 끝나면 시작할 수 있다.','You can start when the other analysis finishes.')}</span>`:''}<span class="s">${text('지도 요약을 Claude에 보낸다 · Claude 요청 '+calls+'번','Sends a map summary to Claude · '+calls+' Claude requests')}</span></div>`
      : active() ? ''  // another run (one task) is still working; 「남은 분석 없음」 would contradict its progress
      : `<p class="chips"><span class="chip ok">${text('남은 분석 없음','Nothing left to analyze')}</span></p>`;
    // Refusals and failures sit right under 「분석하기」, never inside a collapsed section.
    const alert=(isFullReady()?blockingHtml():finished?issueHtml(run.error || {code:'CANCELLED'}):'')+(fullRun() && run.state==='completed' && run.map_gaps?`<p class="s" role="status">${esc(stateLabel())}</p>`:'');
    boardIncluded=true;
    return `<section class="sect unit-board" data-unit-board>${start}${alert}${scopeHtml}${gapNote}${bar}${filters}<div class="unit-map" role="group" aria-label="${text('분석 항목 지도','Item map')}">${lanes}</div><ul class="unit-cards">${shown.map(([row,i])=>unitCard(row,i,multi)).join('')}</ul>${hidden>0?`<button class="btn quiet" type="button" id="unitMore">${text('더 보기','Show more')} (${hidden})</button>`:''}</section>`;
  }
  async function readUnit(row) {
    const base={...scope(),repository:row.repo};
    return decode(await invoke('analysis_run_status',{view:'unit',scope:base,resource:row.id}));
  }
  async function openUnit(row) {
    const key=unitKey(row);
    if(MAP_KINDS.includes(row.kind) && row.state==='saved'){S.agentPrompt=null;S.view=row.kind==='groups'?'feat':'sys';render();return;}
    if(row.state==='working' || MAP_KINDS.includes(row.kind)){openedUnit=key;paint();return;}
    openedUnit=openedUnit===key?null:key;paint();
  }
  // Runs after every board paint, so a card left open while its explanation is saved (or the board reloads) reads it again.
  const unitReading=new Set();
  async function readOpenedUnit() {
    const row=unitRows.find(r=>unitKey(r)===openedUnit),key=row && unitKey(row);
    if(!row || MAP_KINDS.includes(row.kind) || running(row) || ['pending','named','failed'].includes(row.state) || unitDetails.has(key) || unitReading.has(key))return;
    unitReading.add(key);const token=epoch;
    let group=null;try{group=await readUnit(row);}catch{}
    unitReading.delete(key);
    if(token!==epoch)return;
    unitDetails.set(key,group);paint();
  }
  // Cancelling asks first (index.html confirmAction): requests already sent to Claude are not given back.
  async function confirmCancel() {
    if (!active() || run.cancel_requested) return;
    const used = run.unit_board ? Object.values(run.unit_board.used || {}).reduce((n,c)=>n+c,0) : Number(run.input_stats?.calls || 0);
    const go = await confirmAction({title:text('분석 취소','Cancel analysis'),
      lines:[text('취소하면 진행 중인 분석이 멈춘다.','Cancelling stops the analysis in progress.'),used>0?text('이미 쓴 Claude 요청 '+used+'번은 되돌릴 수 없다.','The '+used+' Claude requests already used can\'t be undone.'):'',text('저장한 결과는 남는다.','Saved results stay.')],
      keep:text('계속 분석','Keep analyzing'),go:text('분석 취소','Cancel analysis')});
    if (go) await execute('analysis_run_cancel');
  }
  function bindBoard() {
    const root=$('insp');
    root?.querySelectorAll?.('[data-unit-cell]').forEach(button=>button.onclick=()=>{
      const row=unitRows[Number(button.dataset.unitCell)];if(!row)return;
      unitFilter='all';openedUnit=null;void openUnit(row);
      $('insp')?.querySelector?.(`[data-unit-card="${button.dataset.unitCell}"]`)?.scrollIntoView?.({block:'nearest'});
    });
    root?.querySelectorAll?.('[data-unit-open]').forEach(button=>{
      const row=()=>unitRows[Number(button.dataset.unitOpen)];
      button.onclick=e=>{e?.preventDefault?.();if(row())void openUnit(row());};
      // Code that sets the card's details open (or closes it) is followed the same way as a press.
      if(button.tagName==='SUMMARY')button.parentElement.ontoggle=()=>{const r=row();if(r && button.parentElement.open!==(openedUnit===unitKey(r)))void openUnit(r);};
    });
    root?.querySelectorAll?.('[data-unit-filter]').forEach(button=>button.onclick=()=>{unitFilter=button.dataset.unitFilter;unitLimit=24;paint();});
    if($('unitMore'))$('unitMore').onclick=()=>{unitLimit+=48;paint();};
    if($('startFullAnalysis'))$('startFullAnalysis').onclick=()=>{
      const b=liveBoard();if(!b || active())return;
      S.analysisChoice={...S.analysisChoice,task:'full_analysis',only:undefined};
      return execute('analysis_run_start');
    };
    root?.querySelectorAll?.('[data-unit-explain]').forEach(button=>button.onclick=()=>{
      const b=liveBoard(),row=unitRows.find(r=>unitKey(r)===button.dataset.unitExplain);if(!b || !row || !canExplain())return;
      S.analysisChoice={...S.analysisChoice,task:'full_analysis',only:[{repository:row.repo,target:row.id}]};
      unitDetails.delete(unitKey(row));
      return execute('analysis_run_start');
    });
    root?.querySelectorAll?.('[data-unit-link]').forEach(button=>button.onclick=()=>{const row=unitRows[Number(button.dataset.unitLink)];if(row){unitFilter='all';void openUnit(row);}});
    // 「↻ 새로고침」(refreshForUnits) is a data-refresh button: index.html starts the one shared refresh and shows its busy state.
    if($('reloadUnitBoard'))$('reloadUnitBoard').onclick=()=>{boardError=null;boardScope='';void loadBoard(epoch);};
    if($('reloadRunBoard'))$('reloadRunBoard').onclick=()=>{void check();};
    if($('viewBlockedProposal'))$('viewBlockedProposal').onclick=()=>{S.agentPrompt=null;S.showProposal=true;S.view='sys';render();};
    if($('cancelFullAnalysis'))$('cancelFullAnalysis').onclick=confirmCancel;
    if($('checkFullAccount'))$('checkFullAccount').onclick=()=>{void providers();};
    void readOpenedUnit();
  }
  function html(includeOverview=true) {
    if(S.analysisChoice?.task==='scope_overview' && savedOverviews().length && !active())return overviewHtml();
    const account = provider?.account, identity = typeof account === 'string' ? account : account?.email || account?.id;
    const done = Array.isArray(run?.completed_tasks) ? run.completed_tasks.length : Number(run?.completed_tasks || 0);
    const batchRun=run?.intent?.task==='resources';
    const completed=new Set((batchRun && Array.isArray(run.completed_tasks)?run.completed_tasks:[]).map(t=>JSON.stringify([t.repository,t.target])));
    const left=Number.isInteger(run?.tasks)?run.tasks:batchRun?(run.tasks || []).filter(t=>!completed.has(JSON.stringify([t.repository,t.target]))).length:run?.tasks?.length || 0;
    const total=done+left;
    const progress=batchRun?text('서버 경로 묶음 '+done+'개 저장 · '+left+'개 남음','Server route groups saved: '+done+' · Remaining: '+left):done+'/'+total+' '+text('작업 저장됨','tasks saved');
    const task = run?.current_task;
    const stats=run?.input_stats;
    const names=taskNames();
    const taskName = typeof task === 'string' ? ({refresh:text('새로고침 중','Refreshing'),wait_refresh:text('새로고침이 끝나기를 기다리는 중','Waiting for the refresh to finish')})[task] || task : batchRun && task?.target ? [task.repository,task.target].filter(Boolean).join(' · ') : task ? [task.repository, text(task.task==='overview'?'첫 개요':PLAN_NAMES[task.task] || task.task, ({overview:'Initial overview',analysis:'Detailed map',system:'Service structure',groups:'Feature groups',jobs:'Program jobs',steps:'Action steps',briefing:'Change explanation'})[task.task] || task.task)].filter(Boolean).join(' · ') : '';
    const retryWarning=retryWarned();
    // 다른 선택에서는 마지막 실행의 실패 안내(그 실행의 「다시 시도」를 가리킨다)를 보이지 않는다. 마지막 실행 줄이 그 상태를 말한다.
    const issue=error || (!retryWarning && sameScope() && run?.error);
    const resources=localResourceCount();
    const batch=intent().task==='resources';
    const canStart = (!batch || intent().max_calls>0) && usable() && !providerBusy && !busy && !active();
    // A row names its repository once: in its scope chip when every target is in that repository, not again in each target chip.
    const named=(targets,base)=>base || (targets.length && targets.every(t=>t.repository===targets[0].repository) ? targets[0].repository || '' : '');
    const targetChip=(t,shown)=>[t.repository && t.repository!==shown && connectionDisplayName(t.repository),targetName(t.repository,t.target)].filter(Boolean).map(esc).join(' · ');
    const runRepository = run ? named(run.intent?.targets || [],run.repository) : '';
    const runScope = run ? [runRepository ? connectionDisplayName(runRepository) : text('연결한 저장소 전체','All connected repositories'),run.branch,run.lang].join(' · ') : '';
    const runAccount = run?.account?.email || run?.account?.id;
    const choice=intent();
    const cached=run?.resource_estimate?.cached || 0;
    const shown=named(choice.targets,scope().repository);
    const targets=choice.targets.map(t=>targetChip(t,shown));
    const scoped=S.analysisChoice?.task==='scope_overview';
    const fullReady=isFullReady();
    const startText=text(...startLabel());
    // The board (blockingHtml) shows account problems, refusals, failures and the redelivery warning; nothing stays here.
    if(fullReady)return '';
    // Failures and account problems first, at the top of this section (the section opens for single tasks).
    const notices=[provider && !providerBusy && !usable() ? issueHtml(provider) : '',
      retryWarning?`<div id="retryDeliveryWarning">${noticeHtml({title:text('분석이 멈췄다.','Analysis was interrupted.'),line:text('「현재 코드로 다시 시도」를 누르면 같은 코드가 Claude에 한 번 더 갈 수 있다.','Claude may already have received the last request. “Retry with current code” may send it again.')})}</div>`:'',
      issue ? issueHtml(issue) : ''].join('');
    return `<section class="sect" aria-label="${text('자동 분석 (베타)','Automatic analysis (beta)')}">${notices}
      ${includeOverview?overviewHtml():''}
      <p class="auto-line"><strong title="${esc(identity || '')}">Claude Code</strong>${account?.subscription_type ? ' · '+esc(account.subscription_type) : identity ? '' : ' · '+text('계정 미확인','Account not verified')}</p>
      <p class="chips"><span class="chip">${esc(shown ? connectionDisplayName(shown) : text('연결한 저장소 전체','All connected repositories'))}</span><span class="chip">${esc(S.branch)}</span>${targets.map(target=>`<span class="chip">${target}</span>`).join('')}<span class="chip">${text('코드를 Claude에 보낸다 · 구독 한도 적용','Sends code to Claude · subscription limit applies')}</span></p>
      ${providerBusy ? `<p>${checkingHtml()}</p>` : ''}
      ${run ? `${!sameScope() || (runAccount && runAccount!==identity) ? `<p class="chips"><span class="chip">${text('마지막 실행','Last run')}: ${esc(names[run.intent?.task || 'all'])}</span><span class="chip">${esc(runScope)}</span>${(run.intent?.targets || []).map(t=>`<span class="chip">${targetChip(t,runRepository)}</span>`).join('')}${runAccount && runAccount!==identity ? `<span class="chip warn">${esc(runAccount)}</span>` : ''}${!sameScope() ? `<span class="chip warn">${text('현재 선택과 다름','Differs from selection')}</span>` : ''}</p>` : ''}<div role="status" aria-live="polite"><strong>${esc(stateLabel())}</strong> · ${esc(progress)}${run.announced && run.intent?.task!=='full'?' · '+text('Claude 요청','Claude requests')+' '+(stats?.calls || 0)+'/'+run.announced.total:''}${batchRun && cached?' · '+text('재사용 '+cached+'개',cached+' reused'):''}${taskName ? '<div>'+esc(taskName)+'</div>' : ''}</div><progress max="${Math.max(total, 1)}" value="${done}" aria-label="${text('분석 진행률','Analysis progress')}"></progress>${run.blocked?.length ? `<p class="s">${text('먼저 확인할 분석','Analysis requiring attention')}: ${run.blocked.length}</p>` : ''}` : ''}
      ${stats ? `<details><summary>${text('AI 사용량','AI usage')}</summary><p class="s">${text('Claude 요청 '+stats.calls+'번 · 보낸 양 '+Math.ceil((stats.bytes || 0)/1024)+' KB',stats.calls+' Claude requests · '+Math.ceil((stats.bytes || 0)/1024)+' KB sent')}</p></details>` : ''}
      ${!active() && !fullReady && choice.task==='overview' ? `<p class="s" id="overviewLimits">${scoped?text("고른 위치에서 파일 최대 4개 · Claude 요청 1번","Selected location: up to 4 files \u00b7 1 Claude request"):text("저장소마다 파일 최대 4개 · Claude 요청 1번","Per repository: up to 4 files \u00b7 1 Claude request")}</p>` : ''}
      ${batch && !active()?`<p class="s" id="resourceLimits">${text('서버 경로 묶음 '+choice.max_calls+'개 · Claude 요청 최대 '+choice.max_calls+'번','Server route groups: '+choice.max_calls+' · Up to '+choice.max_calls+' Claude requests')}</p>`:''}
      <div class="ctl">${active() ? `<button class="btn" id="cancelAppAnalysis" ${busy || run.cancel_requested ? busyAttr(true) : ''}>${run.cancel_requested?text('취소 중…','Cancelling…'):text('분석 취소','Cancel analysis')}</button>` : sameScope() && ['failed','cancelled'].includes(run?.state) ? `<button class="btn primary" id="retryAppAnalysis" ${retryWarning?'aria-describedby="retryDeliveryWarning"':''} ${busy ? busyAttr(true) : canStart ? '' : 'disabled'}>${text('현재 코드로 다시 시도','Retry with current code')}</button>` : `${fullReady?'':`<button class="btn primary" id="startAppAnalysis" ${batch?'aria-describedby="resourceLimits"':choice.task==='overview' ? 'aria-describedby="overviewLimits"' : ''} ${busy ? busyAttr(true) : canStart ? '' : 'disabled'}>${esc(startText)}</button>`}`}
      ${!batchRun && sameScope() && done > 0 && !['overview','full'].includes(run.intent?.task) ? `<button class="btn quiet" id="viewAppAnalysis">${text('결과 보기','View results')}</button>` : ''}
      ${usable()?'':`<button class="btn quiet" id="checkAppAnalysis" ${providerBusy ? busyAttr(true) : busy ? 'disabled' : ''}>${text('계정 확인','Check account')}</button>`}</div>
      </section>`;
  }
  function bind() {
    bindBoard();
    // Features and saved overviews are details whose content is drawn from openedFeature/openedOverview: a press changes that and repaints, and code that sets open is followed by toggle.
    $('insp')?.querySelectorAll?.('[data-overview-feature]').forEach(button=>{
      const key=button.dataset.overviewFeature,set=open=>{if((openedFeature===key)===open)return;openedFeature=open?key:null;paint();};
      button.onclick=e=>{e?.preventDefault?.();set(openedFeature!==key);};
      if(button.parentElement)button.parentElement.ontoggle=()=>set(button.parentElement.open);
    });
    savedOverviews().forEach((group,i)=>{
      const openScope=$('overviewOpenScope'+i);
      if(openScope)openScope.onclick=()=>{
        const resource=$('overviewLocalScope'+i)?.value;
        if(!remainingScopes(group).includes(resource))return;
        S.agentPrompt=null;S.controlTarget=null;S.view='sys';S.q='';render();
        const repo=$('moduleRepository');
        if(repo && repo.value!==group.repository){repo.value=group.repository;repo.dispatchEvent(new Event('change'));}
        const target=[...$('moduleGraph').querySelectorAll('[data-local-resource]')].find(el=>el.dataset.localResource===resource);
        if(target?.getAttribute('aria-pressed')==='false')target.click();
        if(!target){
          const flow=overviewIndex(group)?.service_flow;
          const routeGroup=flow?.registered_route_groups?.find(row=>row.resource===resource);
          const route=flow?.registered_routes?.[routeGroup?.registered_route_indexes[0]];
          const position=route?standaloneRoutes(flow).indexOf(route):-1;
          if(position>=0){
            Object.assign(S.moduleGraph,{routeArea:'',routesOpen:true});render();
            const row=[...$('moduleGraph').querySelectorAll('[data-registered-route]')].find(el=>el.dataset.registeredRoute===resource);
            if(row){row.open=true;row.scrollIntoView({block:'center'});return;}
          }
        }
        $('moduleGraph').scrollIntoView({block:'start'});
      };
      const button=$('savedOverview'+i);
      if(button){
        const key=overviewKey(group),box=button.parentElement;
        const shown=()=>openedOverview===key || (openedOverview===null && group.format==='overview-v1');
        const set=open=>{if(shown()===open)return;openedOverview=open?key:'';paint();};
        button.onclick=e=>{e?.preventDefault?.();set(!shown());};
        if(box)box.ontoggle=()=>set(box.open);
      }
    });
    if ($('startAppAnalysis')) $('startAppAnalysis').onclick = () => execute('analysis_run_start');
    if ($('retryAppAnalysis')) $('retryAppAnalysis').onclick = () => execute('analysis_run_retry');
    if ($('cancelAppAnalysis')) $('cancelAppAnalysis').onclick = confirmCancel;
    if ($('checkAppAnalysis')) $('checkAppAnalysis').onclick = () => { void providers(); void check(); };
    if ($('rereadAnalysisResults')) $('rereadAnalysisResults').onclick = async () => {
      const token = epoch; $('rereadAnalysisResults').setAttribute('aria-busy','true');
      try { await reloadAnalysisOnly(() => current(token)); if (current(token)) { error = null; paint(); } }
      catch { if (current(token)) paint(); }
    };
    if ($('viewAppAnalysis')) $('viewAppAnalysis').onclick = async () => {
      const token = epoch;
      try { await reloadAnalysisOnly(() => current(token)); if (current(token)) { S.agentPrompt = null; const task=run.intent?.task;
        if(task==='steps')Object.assign(S,S.analysisChoice?.resultContext || {});
        else S.view=task==='briefing'?'changes':'sys';
        render(); } }
      catch { if (current(token)) { error = {code:'result_read_failed'}; paint(); } }
    };
  }
  // The board loads on every open, also before the account check answers.
  function open() { syncScope(); if (!provider && !providerBusy) void providers(); void check(); }
  window.addEventListener('focus', () => { syncScope(); void check(); });
  document.addEventListener('visibilitychange', () => { clearTimeout(timer); if (!document.hidden) { syncScope(); void check(); } });
  // Board notices for a panel whose board did not draw (no board yet): shown above everything else.
  const blockingOutsideBoard = () => !boardIncluded && isFullReady() ? blockingHtml() : '';
  return {syncScope, open, startRun, startBriefing, html, overviewHtml, boardHtml, blockingOutsideBoard, running:active, summaryLabel:()=>run?.state==='failed'?'':stateLabel(), savedScopeHtml, bind, bindMapResults, stateLabel, shortState, check, checkAccount:()=>{void providers();void check();}};
})();
AnalysisRun.syncScope();

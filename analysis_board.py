"""The unit board of an analysis run: per-unit states and labels, the quick and signal views, and one saved unit result,
read from the local index and the saved runs without calling AI. Moved verbatim from analysis_run.py."""
import collections

import ai_extract
import source_signals
from analysis_packets import _overview_current, _reuse_scope, _reuse_unit, _same_unit
from analysis_run import ACTIVE, _exclusion, _full_plan, _runs, _scope, _signals, _tracked, _unit_catalogs

UNIT_STATES=('saved','named','working','pending','failed','stale','local')  # named: 분석하기 gave a name and one line; saved: a detailed explanation too

def _is_local(unit):
    """A documents, data or tests folder: read and counted locally, explained by the AI only when the user asks for that unit."""
    return unit.get('reading')=='local'

def _board_totals(repositories):
    totals={state:0 for state in UNIT_STATES}
    for repo in repositories:
        for row in repo['units']:totals[row[4]]+=1
    totals['units']=sum(totals[k] for k in UNIT_STATES)
    totals['retired']=sum(len(repo.get('retired',())) for repo in repositories)
    return totals

def _label_rows(saved,gaps,working):
    """The groups and service-structure rows of one repository: saved, being made, failed (no AI interpretation) or pending."""
    def state(kind,has,prefix):
        failed=next((g['reason'] for g in gaps if g['part'].startswith(prefix)),None)
        return ('working','') if working else ('saved','') if has else ('failed',failed) if failed else ('pending','')
    return [['task:groups','groups','groups',0,*state('groups',bool(saved.get('parts')),'labeling')],
            ['task:system','system','system',0,*state('system',bool(saved.get('structure')),'structure')]]

def unit_board(project,repository='',branch='dev',lang='ko',run=None,runs=None):
    """Per-unit states and labels for the current code, read from the local index and every saved run. Never calls AI.
    calls: the calls 분석하기 would make now (rules, labeling, structure), counted as prepare() counts them."""
    scope=_scope(project,repository,branch,lang)
    value={'project':project,'branch':branch,'lang':lang,'repository':scope['repository'],'intent':{'task':'full','targets':[]}}
    history=[r for r in (_runs(project=project,lang=lang,branch=branch) if runs is None else runs) if all(r[k]==scope[k] for k in ('project','lang','branch'))]
    history.sort(key=lambda r:r['created_at'])
    live=run and run.get('state') in ACTIVE
    # A live run's own saves are its progress, not results to skip; a finished run's saves count like any other.
    scopes,_,calls=_full_plan(value,[r for r in history if not live or r['id']!=run['id']],defer=True)
    contexts={}
    repositories=[]
    latest_of={}  # repository -> target -> its latest saved explanation
    for record in history:
        for store_name in ('scope_overviews','unit_overviews'):
            for rid,saved in (record.get(store_name) or {}).items():latest_of.setdefault(rid,{}).update(saved or {})
    for rid,full in scopes.items():
        catalog=full['catalog'];pin=full['pin']
        latest=latest_of.get(rid,{});gave_up={};labels={};gaps=[]
        for record in history:
            if (record.get('intent') or {}).get('task')=='full' and record.get('pins',{}).get(rid)==pin:
                gave_up.update({f['target']:f for f in record.get('unit_failures',[]) if f['repository']==rid})
            if (record.get('labels') or {}).get(rid):labels=record['labels'][rid];gaps=[g for g in record.get('gaps',[]) if g['repository']==rid]
        names={k:v for part in (labels.get('parts') or {}).values() for k,v in part['units'].items()}
        rows=[]
        for unit in catalog['units']:
            target=unit.get('resource') or unit['id']
            saved=latest.get(target)
            detail=''
            if saved and _overview_current(saved,True):
                if all(saved.get(k)==v for k,v in pin.items()) and (unit['kind']=='route' or _same_unit(saved,unit)):state,detail='saved',''
                else:
                    kept=_reuse_unit(saved,pin,scope,rid,contexts,unit) if unit['kind']!='route' else _reuse_scope(saved,pin,scope,rid,contexts,False)
                    state,detail=('saved','reused') if kept else ('stale','')
            elif live and run.get('intent',{}).get('only') and any(t['target']==target and t['repository']==rid for t in run.get('unit_targets',[])):state='working'
            elif _is_local(unit):state='local'
            elif target in gave_up:state,detail='failed',gave_up[target]['reason']
            else:state='named' if names.get(unit['id']) else 'pending'
            label=names.get(unit['id']) or {}
            rows.append([unit['id'],unit['kind'],label.get('name') or unit['name'],unit['file_count'],state,detail[:200],label.get('what','')])
        # Explanations kept in history for units the current structure no longer has (a re-derived structure): listed apart, never counted as units.
        current={u.get('resource') or u['id'] for u in catalog['units']}
        retired=sorted(t for t,o in latest.items() if o.get('unit') and t not in current)
        position={u['id']:i for i,u in enumerate(catalog['units'])}
        links=[[position[a],position[b],n] for a,row in (catalog.get('links') or {}).items() if a in position for b,n in row if b in position]
        repositories.append({'repository':rid,'commit':catalog['commit'],'coverage':catalog['coverage'],'units':rows+_label_rows(labels,gaps,live and not run['intent'].get('only')),
                             'retired':retired,'links':links,'gaps':gaps,'missing_rules':full['missing']})
    pending=any(s['catalog'].get('pending_signals') for s in scopes.values())
    board={'repositories':repositories,'totals':_board_totals(repositories),'calls':calls,'signals':'pending' if pending else 'ready'}
    if run:board.update(announced=run.get('announced'),used=(run.get('input_stats') or {}).get('by_kind',{}))
    return board

def unit_signals(project,repository='',branch='dev',lang='ko'):
    """Run (or load) the local signal scan of each pinned commit, which tells text from binary for the unit catalog. Never calls AI.
    It only fills .analysis-cache, so it runs beside the board without the run lock."""
    scope=_scope(project,repository,branch,lang)
    contexts={};plan=ai_extract.plan(project,branch,lang,scope['repository'],overview=True,light=True,contexts=contexts)
    repositories=[]
    for rid in plan['pins']:
        conf,_,_,head=contexts[rid]
        _signals(conf['path'],head)
        repositories.append({'repository':rid,'commit':head})
    return {'ready':True,'repositories':repositories}

def unit_quick(project,repository='',branch='dev',lang='ko'):
    """The pinned commit and file counts before any unit is calculated, so the board can open at once. Reads git only."""
    scope=_scope(project,repository,branch,lang)
    contexts={};plan=ai_extract.plan(project,branch,lang,scope['repository'],overview=True,light=True,contexts=contexts)
    repositories=[]
    for rid in plan['pins']:
        conf,_,_,head=contexts[rid]
        sizes=_tracked(conf['path'],head);reasons=collections.Counter(r for f,z in sizes.items() if (r:=_exclusion(f,z)))
        repositories.append({'repository':rid,'commit':head,'tracked':len(sizes),'excluded':dict(sorted(reasons.items()))})
    return {'quick':True,'repositories':repositories}

def unit_result(project,repository,branch,lang,target,runs=None):
    """One saved unit explanation, flagged when it was made from older code."""
    scope=_scope(project,repository,branch,lang)
    found=None
    if isinstance(target,str) and target.startswith('task:'):return None
    if isinstance(target,str) and target.startswith('route:'):target=target[6:]
    local=plan=catalog=None;rid=scope['repository']
    if isinstance(target,str) and target.startswith('folder:local:'):
        # What the local read knows about a documents or tests folder; a saved AI explanation (every text file sent) still wins below.
        plan=ai_extract.plan(project,branch,lang,scope['repository'],overview=True,light=True)
        catalog=_unit_catalogs({'project':project,'branch':branch,'lang':lang},{'pins':{rid:plan['pins'][rid]}}).get(rid) or {}
        unit=next((u for u in catalog.get('units',[]) if u['id']==target),None)
        if unit:local={'local':True,'commit':catalog['commit'],'files':unit['files'],'file_count':unit['file_count'],'kinds':dict(collections.Counter(source_signals.kind(f) for f in unit['files']))}
    for record in sorted(_runs(project=project,lang=lang,branch=branch) if runs is None else runs,key=lambda r:r['created_at']):
        if all(record[k]==scope[k] for k in ('project','lang','branch')):
            for store_name in ('scope_overviews','unit_overviews'):
                if target in (record.get(store_name,{}).get(scope['repository']) or {}):found=record[store_name][scope['repository']][target]
    if not found:return local
    plan=plan or ai_extract.plan(project,branch,lang,scope['repository'],overview=True,light=True)
    pin=plan['pins'].get(scope['repository'])
    if pin and all(found.get(k)==v for k,v in pin.items()):return found
    if pin and _overview_current(found,True):
        contexts={}
        if found.get('resource'):kept=_reuse_scope(found,pin,scope,rid,contexts,False)
        else:
            if catalog is None:catalog=_unit_catalogs({'project':project,'branch':branch,'lang':lang},{'pins':{rid:pin}}).get(rid) or {}
            kept=_reuse_unit(found,pin,scope,rid,contexts,next((u for u in catalog.get('units',[]) if u['id']==target),None))
        if kept:return kept
    return {**found,'stale':True}

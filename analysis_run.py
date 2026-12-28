#!/usr/bin/env python3
"""App-owned, pinned analysis jobs. Workers never collect or move comparison baselines."""
import argparse
import copy
import codecs
from contextlib import contextmanager
import fcntl
import functools
import hashlib
import collections
import json
import os
from pathlib import Path, PurePosixPath
import re
import selectors
import subprocess
import sys
import threading
import time
import uuid
sys.path.insert(0, str(Path(__file__).resolve().parent))
import ai_extract
import analysis_label
import analysis_units
import briefing
import cli_executor
import lang_rules
import mapcore
import project as store
import source_signals

ACTIVE = {'preparing', 'running', 'saving'}
TERMINAL = {'completed', 'failed', 'cancelled'}
OVERVIEW_VERSION = 9
SCOPED_OVERVIEW_VERSION = 7
MAX_PROMPT_FILE_BYTES = 300_000  # larger tracked files never reach a unit or a prompt (not structure_index.MAX_PROMPT_FILE_BYTES)
GENERATED_NAMES = {'package-lock.json','pnpm-lock.yaml','yarn.lock','go.sum','poetry.lock','cargo.lock','composer.lock','gemfile.lock','uv.lock'}
GENERATED_SUFFIXES = ('.lock','.min.js','.min.css','.map')
MAX_PROMPT_BYTES = 128 * 1024
RESOURCE_PACK_SIZE = 4
SIMPLE_RESOURCE_PACK_SIZE = 8
MAX_TASKS = 100
MAX_SECONDS = 3600
TASK_SECONDS = 600
REFRESH_WAIT_SECONDS = 900  # how long a changes analysis waits for a refresh or update already running

class RunError(ValueError):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code

class InvalidClaim(RunError):
    def __init__(self, reason):
        super().__init__('invalid_result', reason + '; saved results were retained')

class Cancelled(RunError):
    def __init__(self): super().__init__('cancelled', 'Analysis cancelled; saved results were retained')

def root():
    path = Path(mapcore.ROOT)/'.analysis-runs'
    path.mkdir(parents=True, exist_ok=True, mode=0o700)
    return path

def path(run_id):
    if not isinstance(run_id, str) or not re.fullmatch(r'[0-9a-f]{32}', run_id):
        raise ValueError('Invalid analysis run ID')
    return root()/(run_id+'.json')

@contextmanager
def locked():
    with (root()/'.registry.lock').open('a') as stream:
        fcntl.flock(stream, fcntl.LOCK_EX)
        try: yield
        finally: fcntl.flock(stream, fcntl.LOCK_UN)

def read(run_id):
    value = store.read(path(run_id))
    if value is None: raise ValueError('Unknown analysis run')
    return value

def _cancellation_probe(run_id):
    # Registry writes replace the file atomically. Check each time, decoding
    # the potentially large saved maps only when the registry file changes.
    record=path(run_id)
    previous=None
    stopped=False
    def cancelled():
        nonlocal previous,stopped
        if stopped:return True
        info=record.stat()
        revision=(info.st_ino,info.st_mtime_ns,info.st_ctime_ns,info.st_size)
        if revision!=previous:
            current=read(run_id)
            stopped=current['cancel_requested'] or current['state']=='cancelled'
            previous=revision
        return stopped
    return cancelled

_BOARD={}  # run id -> (what the board reads from the run, board): the last board this process built for a run
BOARD_INPUTS=('project','repository','branch','lang','state','intent','pins','unit_targets','labels','gaps','scope_overviews','unit_overviews','unit_failures')

def _progress(value,board=None):
    excluded={'scope_overviews','overviews','program_observations','resource_targets','saved_overviews','saved_scope_overviews',
              'unit_overviews','units','unit_targets','unit_failures','partial_results','board_base','labels','plan'}
    result={k:v for k,v in value.items() if k not in excluded}
    if (value.get('intent') or {}).get('task')=='full' and 'pins' in value and value.get('state') in TERMINAL|ACTIVE:
        # A write that only counts a call changes nothing the board reads but the call counts: reuse the last board.
        inputs=json.dumps([value.get(k) for k in BOARD_INPUTS],sort_keys=True,default=str);cached=_BOARD.get(value.get('id'))
        try:
            if board is None:board=cached[1] if cached and cached[0]==inputs else unit_board(value['project'],value['repository'],value['branch'],value['lang'],run=value)
            _BOARD.clear();_BOARD[value.get('id')]=(inputs,board)
            result['unit_board']={**board,'announced':value.get('announced'),'used':(value.get('input_stats') or {}).get('by_kind',{})}
        except (ValueError,RunError,*ai_extract.READ_ERRORS):pass
    completed=value.get('completed_tasks',[])
    tasks=value.get('tasks',[])
    if value.get('intent',{}).get('task')=='resources':
        done={(t['repository'],t.get('target')) for t in completed}
        tasks=[t for t in tasks if (t['repository'],t.get('target')) not in done]
    result.update(completed_tasks=len(completed),tasks=len(tasks),map_gaps=bool(value.get('gaps')))
    return result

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

def _progress_revision(record):
    info=record.stat()
    return [info.st_ino,info.st_mtime_ns,info.st_size]

def _save_progress(value,record,board=None):
    summary=_progress(value,board)
    try:store.atomic(record.with_suffix('.progress'),{'revision':_progress_revision(record),'value':summary})
    except OSError:pass  # The canonical record can always regenerate this read cache.
    return summary

def _read_progress(run_id):
    record=path(run_id)
    cached=store.read(record.with_suffix('.progress')) or {}
    if cached.get('revision')==_progress_revision(record):
        value=cached['value']
        if value['state'] in TERMINAL:return value
        # Recovery can write a terminal state. Always recover the original
        # record rather than overwriting it with an abbreviated projection.
        launched=value.get('launch_epoch')
        if launched is None:
            if not value.get('launch_intended') or time.time()-value.get('prepare_epoch',time.time())<=60:return value
        elif time.time()-launched<10:return value
        else:
            with (root()/(run_id+'.worker.lock')).open('a') as stream:
                try:fcntl.flock(stream,fcntl.LOCK_EX|fcntl.LOCK_NB)
                except BlockingIOError:return value
                fcntl.flock(stream,fcntl.LOCK_UN)
    return _save_progress(_recover(read(run_id)),record)

def write(value,board=None):
    if value['state'] in TERMINAL or value.get('cancel_requested') or not value.get('current_task'):
        value.pop('preview',None)
    value['updated_at'] = store.now()
    record=path(value['id'])
    store.atomic(record,value)
    _save_progress(value,record,board)
    return value

def _seal(value):
    """Write an ended run. A full run is shown by the live board; check that it opens first and record why when it does not."""
    board=None
    if (value.get('intent') or {}).get('task')=='full' and not (value.get('intent') or {}).get('only'):
        try:board=unit_board(value['project'],value['repository'],value['branch'],value['lang'],run=value)
        except Exception as error:
            # The ended run is kept; the board that cannot open is named, not hidden.
            value['seal_error']={'type':type(error).__name__,'message':str(error)[:300]}
    return write(value,board)

def failure(value, code, message):
    value.update(state='failed', error={'code':code, 'message':message[:1000]}, finished_at=store.now())
    return _seal(value)

def _cancelled(value):
    value.update(state='cancelled',finished_at=store.now());return value

def _complete(run_id):
    """Seal a run whose work is done, unless a cancel was saved meanwhile."""
    with locked():
        value=read(run_id)
        if value['cancel_requested']:raise Cancelled()
        value.update(state='completed',current_task=None,finished_at=store.now())
        return _seal(value)

def _recover(value):
    """A released worker lock proves interruption; PIDs are never used to kill processes."""
    if value['state'] not in ACTIVE: return value
    started = value.get('launch_epoch')
    # Unstarted preparation is intentionally valid. Starting has a short spawn grace.
    if started is None:
        if value.get('launch_intended') and time.time()-value.get('prepare_epoch',time.time())>60:
            return failure(value,'interrupted','Analysis startup stopped before a worker launched. Retry to finish missing tasks')
        return value
    if time.time()-started < 10:return value
    with (root()/(value['id']+'.worker.lock')).open('a') as stream:
        try: fcntl.flock(stream, fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError: return value
        try:
            value = read(value['id'])
            if value['state'] in ACTIVE:
                if value.get('cancel_requested'):
                    write(_cancelled(value))
                else: failure(value,'interrupted','Analysis worker stopped. Retry to finish missing tasks; saved results were retained')
            return value
        finally: fcntl.flock(stream,fcntl.LOCK_UN)

def _runs(**want):
    """Every run record, recovered. With want (field=value), only the matching runs: a run is judged on its small
    .progress summary first (see _summary), so an unrelated ended run's full record is not read."""
    out=[]
    for p in sorted(root().glob('*.json')):
        if want and any(_summary(p).get(k)!=v for k,v in want.items()):continue
        out.append(_recover(store.read(p)))
    return out

def _summary(record):
    """An ended run's small cached progress while it is current; otherwise the full record, recovered as _runs() does."""
    cached=store.read(record.with_suffix('.progress')) or {}
    if cached.get('revision')==_progress_revision(record) and cached['value']['state'] in TERMINAL:return cached['value']
    return _recover(store.read(record))

def providers():
    import cli_executor
    return {'providers':[cli_executor.availability()]}

def _scope(project, repository, branch, lang):
    store.home(project)  # validates project name without switching ROOT
    if branch not in ('dev','main'): raise ValueError('Choose dev or main')
    if lang not in ('ko','en'): raise ValueError('Choose ko or en')
    if not isinstance(repository,str): raise ValueError('Invalid repository selector')
    return {'project':project,'repository':'' if repository=='*' else repository,'branch':branch,'lang':lang}

def _intent(intent,repository):
    # The map, names, groups and service structure come from 분석하기 (full); the other tasks are details the user asked for.
    intent={'task':'full','targets':[]} if intent is None else intent
    if not isinstance(intent,dict) or intent.get('task') not in ('overview','resources','full','steps','jobs','briefing'):
        raise ValueError('Choose a known analysis task')
    task=intent['task'];targets=intent.get('targets',[])
    if not isinstance(targets,list) or any(not isinstance(t,dict) or set(t)!={'repository','target'} or
            not isinstance(t['repository'],str) or t['repository']=='*' or not isinstance(t['target'],str) or not t['target'] or
            repository and t['repository']!=repository for t in targets):raise ValueError('Choose valid analysis targets')
    if task=='overview':
        if len(targets)>1 or targets and not targets[0]['target'].startswith('/'):raise ValueError('Choose one verified resource scope')
    elif bool(targets)!=(task in ('steps','jobs')):raise ValueError('Detail tasks require explicit targets')
    if task=='full':
        only=intent.get('only')
        if only is not None:
            # Explain the one unit whose card the user opened; it is checked against the catalog in prepare().
            if (not isinstance(only,list) or len(only)!=1 or any(not isinstance(u,dict) or set(u)!={'repository','target'}
                    or not isinstance(u['repository'],str) or u['repository']=='*' or repository and u['repository']!=repository
                    or not isinstance(u['target'],str) or not u['target'] for u in only)
                    ):raise ValueError('Choose one unit to explain')
            return {'task':task,'targets':[],'only':[dict(u) for u in only]}
        return {'task':task,'targets':[]}
    if task=='resources':
        limit=intent.get('max_calls')
        if type(limit)!=int or limit<0:raise ValueError('Confirm the maximum number of resource analysis calls')
        normalized={'task':task,'targets':targets,'max_calls':limit}
        if 'area' in intent:
            area=intent['area']
            if (not isinstance(area,dict) or set(area)!={'repository','prefix','commit','resources'}
                    or not isinstance(area['repository'],str) or repository and area['repository']!=repository
                    or not isinstance(area['prefix'],str) or not area['prefix'].startswith('/')
                    or not isinstance(area['commit'],str) or not re.fullmatch(r'[a-f0-9]{40,64}',area['commit'])
                    or not isinstance(area['resources'],list) or not area['resources']
                    or any(not isinstance(path,str) for path in area['resources'])
                    or len(set(area['resources']))!=len(area['resources'])):
                raise ValueError('Confirm a verified route area and its resources')
            normalized['area']=area
        return normalized
    return {'task':task,'targets':targets}

def _route_area(path):
    parts=[part for part in path.split('/') if part]
    depth=1 if parts[:1]==['api'] else 0
    if depth<len(parts) and re.fullmatch(r'v[0-9]+',parts[depth],re.I):depth+=1
    return '/'+ '/'.join(parts[:depth+1])

def _exclusion(file,size):
    """Why a tracked file never reaches a unit; None means it can be analysed."""
    if _secret(file):return 'secret'
    if PurePosixPath(file).suffix.lower() in BINARY_SUFFIXES:return 'binary'
    name=PurePosixPath(file).name.lower()
    if name in GENERATED_NAMES or name.endswith(GENERATED_SUFFIXES):return 'generated'
    if size>MAX_PROMPT_FILE_BYTES:return 'large'
    return None

@functools.lru_cache(maxsize=8)
def _ls_tree(repo,commit,sizes):
    """The raw recursive tree listing of a commit. A commit never changes, so one read serves every caller in this process."""
    return _git(repo,'ls-tree','-rlz' if sizes else '-rz','--full-tree',commit)

def _blobs(repo,commit,sizes=False):
    """(path, blob size if sizes else blob id) of the regular files of a commit. A path that is not UTF-8 is skipped
    (the structure index counts it as unsupported): saved results and prompts are UTF-8 JSON."""
    for entry in _ls_tree(repo,commit,sizes).split(b'\0'):
        if not entry:continue
        meta,raw_path=entry.split(b'\t',1);mode,kind,*_,last=meta.split()
        if mode in (b'100644',b'100755') and kind==b'blob':
            try:yield raw_path.decode('utf-8'),last
            except UnicodeError:continue

def _tracked(repo,commit):
    return {file:int(size) for file,size in _blobs(repo,commit,True)}

_INDEXES={}

def _pinned_index(repo,selected,head):
    """The structure index of the pinned commit, without AI and without writing project data.

    A saved index is used when it matches. An older collection without a saved index
    is rebuilt from git and cached under .analysis-cache, so the next read in another process is free."""
    import structure_index
    # Languages outside the built-in readers are read with their cached rules (lang_rules); new rules make a new index.
    rules=lang_rules.loaded(lang_rules.needed([f for f,z in _tracked(repo,head).items() if not _exclusion(f,z)]))
    digest=lang_rules.digest(rules)
    saved=(selected or {}).get('structure_index') or {}
    if saved.get('commit')==head and saved.get('version')==structure_index.VERSION and (saved.get('rules') or '')==digest:return saved
    key=mapcore.cache_key(repo,head,structure_index.VERSION,mapcore.code_digest(),digest)
    if _INDEXES.get(repo,(None,))[0]==key:return _INDEXES[repo][1]
    built=mapcore.cache_read('index',key)
    if not built or built.get('commit')!=head or built.get('version')!=structure_index.VERSION:
        built=structure_index.build(repo,head,excluded=_secret,rules=rules)
        mapcore.cache_write('index',key,built)
    _INDEXES[repo]=(key,built)  # one index per repository, so a multi-repository board does not evict its other indexes
    return built


def _unit_catalogs(value,plan,defer=False,context=None):
    """Freeze the AI-free unit catalog of every pinned repository for this run. context: an ai_extract.context the caller already read."""
    catalogs={}
    for rid,pin in plan['pins'].items():
        conf,raw,_,head=context or ai_extract.context(value['project'],rid,value['branch'])
        selected=raw[value['branch']]
        if head!=pin['commit']:raise ValueError('Refresh the local structure before analyzing every unit')
        index=_pinned_index(conf['path'],selected,head)
        screens=selected.get('screens',[]) if ai_extract.same(selected.get('commit'),head) else []
        system=store.branch_bundle(raw,value['branch']).get('system') or {}
        # Programs read from code become units; programs labeled from this very catalog (structure_summary) never feed back into it.
        nodes=system.get('nodes',[]) if system.get('basis')!='structure_summary' else []
        programs=[{'id':n['id'],'name':n.get('name'),'code':n['code']} for n in nodes if n.get('kind','program')=='program' and n.get('code') and n.get('id')]
        sizes=_tracked(conf['path'],head)
        # The local scan read every blob, so it knows which files are text. A file it could not read as UTF-8 text
        # (a compiled catalog, an image without a known suffix) is excluded as binary instead of becoming an empty unit.
        try:text=set(_signals(conf['path'],head,wait=not defer))
        except SignalsPending:text=None
        def exclusion(file,size,text=text):
            reason=_exclusion(file,size)
            return reason if reason or text is None or not size or file in text else 'binary'
        built=analysis_units.catalog(index,sizes,exclusion,screens,programs,local=lambda file:source_signals.kind(file) in ('doc','support'))
        catalogs[rid]={'commit':head,**built}
        if text is None:catalogs[rid]['pending_signals']=True
    return catalogs

SOURCE_ROW_OVERHEAD = 11  # bytes the compact [line,"text"] form adds to each source line

def _eligible(repo,commit,paths=None):
    """(file, blob id) of the regular, non-secret, non-binary-suffix files of a pinned commit."""
    entries=[]
    for file,oid in _blobs(repo,commit):
        if (paths is None or file in paths) and _text_candidate(file):entries.append((file,oid))
    return entries

def _scan(repo,commit,paths=None):
    return source_signals.scan_commit(repo,commit,_eligible(repo,commit,paths),SOURCE_ROW_OVERHEAD)


_SIGNALS={}

class SignalsPending(Exception):
    """The signal scan of this commit is not cached yet and the caller chose not to wait for it."""

def _signals(repo,commit,wait=True):
    """The signal scan of every eligible text file of a pinned commit: windows to send, sizes, tiers.
    Derived data of the commit and the scanner, cached under .analysis-cache (never project data).
    wait=False returns only what is already cached (SignalsPending otherwise) so a board can open before the scan."""
    key=mapcore.cache_key(repo,commit,source_signals.digest(),SOURCE_ROW_OVERHEAD,'signals')
    if _SIGNALS.get(repo,(None,))[0]==key:return _SIGNALS[repo][1]
    rows=mapcore.cache_read('signals',key)
    if not isinstance(rows,dict) or rows.get('commit')!=commit:
        if not wait:raise SignalsPending()
        rows={'commit':commit,'files':{f:source_signals.pack(r) for f,r in _scan(repo,commit).items()}}
        mapcore.cache_write('signals',key,rows)
    files={f:source_signals.unpack(r) for f,r in rows['files'].items()}
    _SIGNALS[repo]=(key,files)
    return files

def _unit(value,rid,target):
    for unit in (value.get('units',{}).get(rid) or {}).get('units',[]):
        if unit['id']==target or unit.get('resource')==target and unit['kind']=='route':return unit
    return None

def _plain_unit(value,rid,target):
    unit=_unit(value,rid,target)
    return unit if unit and unit['kind']!='route' else None


def _plan(value):
    name,branch,lang,repository=(value[k] for k in ('project','branch','lang','repository'))
    intent=value['intent'];chosen=intent['task']
    if chosen=='resources' and 'area' in intent:repository=intent['area']['repository']
    plan=ai_extract.plan(name,branch,lang,repository,overview=True)
    if chosen=='resources':
        if 'expected_pins' in value:_check_pins({'pins':value['expected_pins']},plan)
        import structure_index
        targets=value.get('resource_targets')
        if targets is None:
            targets=[]
            for rid,pin in plan['pins'].items():
                _,raw,_,head=ai_extract.context(name,rid,branch)
                index=raw[branch].get('structure_index') or {}
                if head!=pin['commit'] or index.get('commit')!=head or index.get('version')!=structure_index.VERSION:
                    raise ValueError('Refresh the local structure before analyzing its verified resources')
                service=index['service_flow']
                area=intent.get('area')
                if area:
                    if rid!=area['repository']:continue
                    resources=[g['resource'] for g in service.get('registered_route_groups',[])
                               if _route_area(g['resource'])==area['prefix']]
                    if head!=area['commit'] or set(resources)!=set(area['resources']):
                        raise ValueError('The verified route area changed; refresh and confirm again')
                else:resources=_resource_rows(service)
                targets.extend({'repository':rid,'target':resource} for resource in resources)
            if intent.get('area') and not targets:raise ValueError('The verified route area is unavailable')
        done={(t['repository'],t.get('target')) for t in [*value.get('completed_tasks',[]),*value.get('unavailable_resources',[])]}
        plan['resource_targets']=targets
        plan['tasks']=[{**t,'task':'overview',**plan['pins'][t['repository']]} for t in targets
                       if t['repository'] in plan['pins'] and (t['repository'],t['target']) not in done]
        plan['blocked']=[t for t in plan['blocked'] if t['task']=='analysis']
        return plan
    if chosen=='overview':
        finished={t['repository'] for t in value.get('completed_tasks',[])}
        target=next(iter(intent['targets']),None)
        if target and target['repository'] not in plan['pins']:raise ValueError('Unknown or unavailable target repository')
        plan['tasks']=[{'repository':rid,'task':'overview',**({'target':target['target']} if target else {}),**pin}
                       for rid,pin in plan['pins'].items() if rid not in finished and (not target or target['repository']==rid)]
        plan['blocked']=[t for t in plan['blocked'] if t['task']=='analysis' and (not target or t['repository']==target['repository'])]
        return plan
    if chosen=='briefing':
        full=ai_extract.plan(name,branch,lang,repository)
        full['tasks']=[t for t in full['tasks'] if t['task']=='briefing']
        full['blocked']=[t for t in full['blocked'] if t['task']=='briefing']
        return full
    targets=intent['targets'];repos={t['repository'] for t in targets} if targets else set(plan['pins'])
    if repos-set(plan['pins'])-{t['repository'] for t in plan['skipped']}:raise ValueError('Unknown or unavailable target repository')
    # A detail reads the local map of the pinned commit.
    plan['tasks']=[]
    plan['blocked']=[t for t in plan['blocked'] if t['repository'] in repos and t['task']=='analysis']
    for target in targets:
        rid=target['repository']
        if rid not in plan['pins']:continue
        if chosen=='jobs':
            _,raw,_,_=ai_extract.context(name,rid,branch);selected=store.branch_bundle(raw,branch)
            proposal=selected.get('system.ai') or {}
            if proposal.get('source')=='ai':
                proposed=next((n for n in proposal.get('nodes',[]) if n['id']==target['target']),None)
                actual=next((n for n in (selected.get('system') or {}).get('nodes',[]) if n['id']==target['target']),None)
                if not actual or proposed and actual.get('code')!=proposed.get('code'):
                    plan['blocked'].append({'repository':rid,'task':'jobs','target':target['target'],'review_required':True,'reason':'Review the saved AI structure proposal before analyzing this program.'});continue
        req=ai_extract.task_request(name,chosen,branch,lang,rid,target['target'])
        _,raw,_,head=ai_extract.context(name,rid,branch)
        results=store.analysis_results(raw,branch)[chosen];pin=plan['pins'][rid]
        keys=req['input']['routes'] if chosen=='steps' else [target['target']]
        missing=[k for k in keys if not (results.get(k) and not results[k]['stale'] and results[k].get('language')==lang
                    and ai_extract.same(results[k].get('commit'),head) and results[k].get('configuration')==pin['configuration'])]
        if missing:
            # A screen keeps its path, so the task still knows the screen's own files (callers first, their uses);
            # with only some of its routes missing it asks those by key after the path.
            selected=ai_extract.steps_target(ai_extract.parse_target(target['target'])[0],missing) if chosen=='steps' and missing!=list(keys) else target['target']
            plan['tasks'].append({'repository':rid,'task':chosen,'target':selected,'before':{k:results.get(k) for k in missing},**pin})
    return plan

def _check_pins(value, plan):
    if plan['pins'] != value['pins']:
        raise RunError('pins_changed','Code, repository configuration or collected evidence changed. Start a new analysis')

CALL_KINDS=('rules','labeling','structure','unit')

def _full_scope(value,defer=False):
    """Pins, unit catalogs, summaries and missing reading rules of every repository of a full analysis. No AI."""
    contexts={};plan=ai_extract.plan(value['project'],value['branch'],value['lang'],value['repository'],overview=True,light=True,contexts=contexts)
    out={}
    for rid,pin in plan['pins'].items():
        context=contexts[rid];conf,raw,_,head=context
        catalog=_unit_catalogs(value,{'pins':{rid:pin}},defer,context)[rid]
        index=_pinned_index(conf['path'],raw[value['branch']],head)
        sizes=_tracked(conf['path'],head);files=[f for f,z in sizes.items() if not _exclusion(f,z)]
        spots={}
        whole=analysis_label.summary(catalog,index,index.get('project_description') or '',_known_routes(raw[value['branch']],index,head),spots,
                                     _external_hints(conf['path'],head,defer),_connected_codes(value['project'],rid))
        out[rid]={'pin':pin,'repo':conf['path'],'catalog':catalog,'sizes':sizes,'files':files,
                  'missing':sorted(n for n in lang_rules.needed(files) if not lang_rules.load(n)),
                  'summary':whole,'spots':spots,'flows':analysis_label.edges(index)}
    return out

def _external_hints(repo,commit,defer=False):
    """Outside services the code names (analysis_label.hints), read from the program code files whose signal scan found such a line.
    A board that does not wait for the scan offers none."""
    try:signals=_signals(repo,commit,wait=not defer)
    except SignalsPending:return []
    rows=sorted(f for f,r in signals.items() if r['classes'].get('external') and analysis_label.program_file(f))[:400]
    entries=[e for e in _eligible(repo,commit,set(rows))]
    return analysis_label.hints({file:text for file,text,_ in source_signals.stream(repo,entries)})

def _connected_codes(name,rid):
    """[[other code, 'sends requests to' | 'receives requests from']] from the project's connection settings."""
    repos=(store.config(name) or {}).get('repositories',[])
    names={r['id']:r.get('name') or r['id'] for r in repos}
    mine=next((r for r in repos if r['id']==rid),{})
    return [[names[t],'sends requests to'] for t in mine.get('api_targets',[]) if t in names]+[[names[r['id']],'receives requests from'] for r in repos if rid in r.get('api_targets',[])]

def _known_routes(selected,index,head):
    """The requests the local map knows, keyed "file::function" as the map screen names them: the saved map's mounted
    routes of this commit, then the server routes of the structure index."""
    saved=selected.get('backend_routes',[]) if ai_extract.same(selected.get('commit'),head) else []
    service=index.get('service_flow') or {}
    servers=[{**r['server'],'method':r['method'],'path':r.get('server_path',r['path'])} for r in [*service.get('connections',[]),*service.get('registered_routes',[])] if r.get('server')]
    rows=[{'key':ai_extract.handler(r),'method':r.get('method',''),'path':r.get('path',''),'file':r['file']} for r in saved if r.get('mounted') and r.get('function')]
    rows+=[{'key':ai_extract.handler(r),'method':r['method'],'path':r['path'],'file':r['file']} for r in servers if r.get('function')]
    return list({r['key']:r for r in reversed(rows)}.values())[::-1]

def _spots_of(scope,payload):
    """The evidence and request refs one call's input listed; any other ref in its answer is dropped."""
    listed={d[0] for u in payload.get('units',[]) for d in u[5]}|{d[0] for g in payload.get('groups',[]) for d in g.get('declarations',[])}|{x[0] for x in payload.get('externals',[])}
    asked={r[0] for r in payload.get('requests',[])}
    return {'evidence':{k:v for k,v in scope['spots']['evidence'].items() if k in listed},'requests':{k:v for k,v in scope['spots']['requests'].items() if k in asked}}

def _saved_labels(history,rid):
    """Every labeling part and structure saved for this repository, by the hash of its input (latest wins)."""
    parts={};structures={}
    for record in sorted(history,key=lambda r:r['created_at']):
        saved=(record.get('labels') or {}).get(rid) or {}
        parts.update(saved.get('parts') or {})
        if saved.get('structure'):structures[saved['structure']['key']]=saved['structure']
    return parts,structures

def _slices(scope,partition):
    """The labeling payloads of the announced partition. A payload depends only on the current summary: when it splits
    into as many parts as announced, those parts are used as they are, so a later press with nothing changed makes the
    same keys. Otherwise units the reading rules added after the partition was fixed (routes of another language) join
    the last part in summary order, so the number of calls stays the one announced."""
    whole=scope['summary'];units=scope['catalog']['units']
    fresh=[(p['payload'],p['structure']) for p in analysis_label.parts(whole) if p['kind']=='labeling']
    if len(fresh)==len(partition):return fresh
    placed={i for ids,_ in partition for i in ids}
    return [(analysis_label._slice(whole,[u for u in whole['units'] if units[u[0]]['id'] in set(ids) or n==len(partition)-1 and units[u[0]]['id'] not in placed]),last)
            for n,(ids,last) in enumerate(partition)]

def _full_plan(value,history,defer=False):
    """The calls of a full analysis, known before the start: one per language without reading rules, one per labeling
    part whose summary is not saved, and one structure call for a split summary whose structure is not saved."""
    scopes=_full_scope(value,defer);calls=dict.fromkeys(CALL_KINDS,0);plans={}
    for rid,scope in scopes.items():
        units=scope['catalog']['units']
        parts=analysis_label.parts(scope['summary'])
        partition=[([units[u[0]]['id'] for u in p['payload']['units']],p['structure']) for p in parts if p['kind']=='labeling']
        saved,structures=_saved_labels(history,rid)
        calls['rules']+=len(scope['missing'])
        keys=[analysis_label.key(payload) for payload,_ in _slices(scope,partition)]
        # New reading rules change the summary, so every part is asked again after them.
        todo=len(keys) if scope['missing'] else sum(k not in saved for k in keys)
        calls['labeling']+=todo
        if len(parts)>1:
            ref_of={u['id']:i for i,u in enumerate(units)}
            cached=not todo and analysis_label.key(analysis_label.structure_input(scope['summary'],[saved[k] for k in keys],ref_of)) in structures
            calls['structure']+=0 if cached else 1
        plans[rid]={'partition':partition}
    calls['total']=sum(calls[k] for k in CALL_KINDS)
    return scopes,plans,calls

def _publish_shapes(value,rid,commit,labels,catalog,repo,flows=()):
    """Write groups and system in the shapes the map screen reads, marked as an interpretation of the structure summary."""
    texts={}
    def line(file,number):
        # Local code quotes the cited line of the pinned commit; the model only chose the ref.
        if file not in texts:
            try:texts[file]=_git(repo,'show',f'{commit}:{file}').decode('utf-8','ignore').splitlines()
            except Exception:texts[file]=[]
        return texts[file][number-1] if 0<number<=len(texts[file]) else None
    codes=[r.get('name') or r['id'] for r in (store.config(value['project']) or {}).get('repositories',[]) if r['id']!=rid]
    groups,system=analysis_label.shapes(catalog,labels,line,flows,codes)
    meta={'source':'ai','basis':'structure_summary','provider':'claude-cli','commit':commit,'configuration':value['pins'][rid]['configuration'],'branch':value['branch'],'language':value['lang'],'generated_at':store.now()}
    with store.locked(value['project']):
        _,raw,stored_rid,head=ai_extract.context(value['project'],rid,value['branch'])
        if head!=commit:return
        bundle=store.branch_bundle(raw,value['branch'])
        updated=copy.deepcopy(bundle)
        dest='system.ai' if bundle.get('system') and bundle['system'].get('source')!='ai' else 'system'
        updated[dest]={**meta,**system}
        if groups['groups'] or groups['request_names']:updated['groups']={**meta,**groups}
        store._publish(value['project'],stored_rid,updated,{},collection=False)

def _count(run_id,size,kind):
    """Count one call by its kind in the run record before it is sent; a cancel saved before stops it."""
    with locked():
        current=read(run_id)
        if current['cancel_requested']:raise Cancelled()
        stats=current.setdefault('input_stats',{'calls':0,'bytes':0,'max_prompt_bytes':0,'by_kind':{}})
        stats['calls']+=1;stats['bytes']+=size;stats['max_prompt_bytes']=max(stats['max_prompt_bytes'],size)
        stats.setdefault('by_kind',{})[kind]=stats['by_kind'].get(kind,0)+1
        write(current)

def _counted(run_id,executor,cancelled,kind):
    """The executor, with every call counted by kind in the run record before it is sent."""
    def call(prompt,**_):
        if cancelled():raise Cancelled()
        _count(run_id,len(prompt.encode()),kind)
        return executor(prompt,cancelled=cancelled,timeout=TASK_SECONDS)
    return call

def _ask(call,prompt,check=lambda answer:answer,why=None):
    """One call, retried once when it fails or its answer does not pass check; a rejected answer's retry names the reason.
    None when both fail; why (a list) then gains the last reason."""
    reason=None
    for _ in range(2):
        try:answer=call(prompt if reason is None else RETRY_NOTE.format(' '.join(reason.split()))+prompt)
        except Exception as error:
            if isinstance(error,Cancelled) or getattr(error,'code',None) in FATAL_CODES:raise
            last=str(error)[:300]
            # An answer that is not one JSON object is a rejected answer too; its retry names the parse error.
            if getattr(error,'code',None)=='CLI_INVALID_OUTPUT':reason=last+'; check bracket nesting and escape quotes inside strings'
            continue
        try:return check(_result(answer))
        except Exception as error:
            if isinstance(error,Cancelled) or getattr(error,'code',None) in FATAL_CODES:raise
            reason=last=str(error).removesuffix('; saved results were retained')[:300]
    if why is not None:why.append(last)
    return None

RETRY_NOTE='Your previous answer to this same request was rejected by the local check ({}). Answer again and fix that. '

def _update(run_id,change):
    with locked():
        current=read(run_id)
        if current['cancel_requested']:raise Cancelled()
        change(current);return write(current)

def _gap(rid,part,reason):
    return lambda v:v.setdefault('gaps',[]).append({'repository':rid,'part':part,'reason':reason[:300]})

def _run_full(run_id,executor,cancelled):
    """Reading rules, then labels and structure from the summary; each answer is saved as it arrives."""
    value=read(run_id);history=[r for r in _runs() if r['id']!=run_id and all(r[k]==value[k] for k in ('project','branch','lang'))]
    scopes=_full_scope(value)
    if {rid:s['pin'] for rid,s in scopes.items()}!=value['pins']:raise RunError('pins_changed','The code changed after the analysis was prepared; start again')
    for rid,scope in scopes.items():
        if scope['missing']:
            show=lambda file,repo=scope['repo'],head=scope['pin']['commit']:_git(repo,'show',f'{head}:{file}').decode('utf-8','ignore')
            call=_counted(run_id,executor,cancelled,'rules')
            saved_rule=False;needed=lang_rules.needed(scope['files'])
            for name in scope['missing']:
                rule,_,_=lang_rules.obtain(name,needed[name],scope['sizes'],show,call)
                if not rule:_update(run_id,_gap(rid,'rules:'+name,'No valid reading rules; the connections of these files were not read'))
                else:saved_rule=True
            if saved_rule:store.refresh_project(value['project'],rid)  # the snapshot (확인 범위) reads the rules too; local only, no AI
            _INDEXES.clear();scope.update(_full_scope({**value,'repository':rid})[rid])
        else:
            # Rules saved by an earlier run (or another project) leave this snapshot's index unread by them until a refresh; local only, no AI.
            _,raw,_,_=ai_extract.context(value['project'],rid,value['branch'])
            saved=(raw.get(value['branch']) or {}).get('structure_index') or {}
            if saved.get('commit')==scope['pin']['commit'] and (saved.get('rules') or '')!=lang_rules.digest(lang_rules.loaded(lang_rules.needed(scope['files']))):
                store.refresh_project(value['project'],rid)
        units=scope['catalog']['units'];ref_of={u['id']:i for i,u in enumerate(units)}
        saved,structures=_saved_labels(history,rid)
        labeled=[];structure=None
        for i,(payload,last) in enumerate(_slices(scope,value['plan'][rid]['partition'])):
            key=analysis_label.key(payload)
            if key not in saved:
                why=[];answer=_ask(_counted(run_id,executor,cancelled,'labeling'),analysis_label.prompt('labeling',payload,value['lang'],last and i==0),why=why)
                if answer is None:_update(run_id,_gap(rid,f'labeling:{i}','No usable answer after one retry: '+why[0]));continue
                labels,dropped=analysis_label.check(answer,{u[0]:units[u[0]]['id'] for u in payload['units']},_spots_of(scope,payload))
                saved[key]={**labels,'dropped':dropped}
            part=saved[key]
            _update(run_id,lambda v,key=key,part=part:v.setdefault('labels',{}).setdefault(rid,{'commit':scope['pin']['commit'],'parts':{}})['parts'].__setitem__(key,part))
            labeled.append(part)
            if last and i==0:structure={'key':key,'programs':part['programs'],'links':part['links'],'externals':part.get('externals',[]),'dropped':0}
        if structure is None and labeled:
            payload=analysis_label.structure_input(scope['summary'],labeled,ref_of);key=analysis_label.key(payload)
            structure=structures.get(key)
            if not structure:
                why=[];answer=_ask(_counted(run_id,executor,cancelled,'structure'),analysis_label.prompt('structure',payload,value['lang'],True),why=why)
                if answer is None:_update(run_id,_gap(rid,'structure','No usable answer after one retry: '+why[0]))
                else:
                    labels,dropped=analysis_label.check(answer,{r:units[r]['id'] for g in payload['groups'] for r in g['units']},_spots_of(scope,payload))
                    structure={'key':key,'programs':labels['programs'],'links':labels['links'],'externals':labels['externals'],'dropped':dropped}
        if structure:_update(run_id,lambda v,s=structure:v['labels'][rid].__setitem__('structure',s))
        if labeled:
            merged={'units':{k:v for p in labeled for k,v in p['units'].items()},'groups':[g for p in labeled for g in p['groups']],
                    'programs':(structure or {}).get('programs',[]),'links':(structure or {}).get('links',[]),'externals':(structure or {}).get('externals',[]),
                    'requests':{k:v for p in labeled for k,v in (p.get('requests') or {}).items()}}
            _publish_shapes(value,rid,scope['pin']['commit'],merged,scope['catalog'],scope['repo'],scope['flows'])

def _explain_unit(run_id,executor,cancelled):
    """The explanation of one unit the user opened: one call over its read source lines, saved as soon as it is checked."""
    value=read(run_id);target=value['unit_targets'][0];rid=target['repository']
    task={'repository':rid,'task':'overview','target':target['target']}
    request=_request(value,task)
    if request['commit']!=value['pins'][rid]['commit']:raise RunError('pins_changed','The code changed; open the unit again')
    conf,bundle,_,_=ai_extract.context(value['project'],rid,value['branch'])
    plain=_plain_unit(value,rid,target['target'])
    try:
        packet,finalize=_quick_overview(conf['path'],request,value['lang'],None,cancelled,time.monotonic()+TASK_SECONDS,bundle[value['branch']],None if plain else target['target'],unit=plain,whole=True)
        prompt=_encoded(packet)
        if len(prompt.encode())>MAX_PROMPT_BYTES:raise RunError('source_too_large','The unit sample could not fit one call')
        why=[];overview=_ask(_counted(run_id,executor,cancelled,'unit'),prompt,finalize,why)
        if overview is None:raise RunError('invalid_result','No valid answer after one retry: '+why[0])
    except RunError as error:
        if error.code in FATAL_CODES:raise
        return _update(run_id,lambda v:v.setdefault('unit_failures',[]).append({'repository':rid,'target':target['target'],'attempts':2 if error.code=='invalid_result' else 1,'reason':str(error)[:300]}))
    store_name='unit_overviews' if plain else 'scope_overviews'
    _update(run_id,lambda v:v.setdefault(store_name,{}).setdefault(rid,{}).__setitem__(target['target'],{'repository':rid,**value['pins'][rid],**overview}))

def _new_record(scope,**fields):
    """A prepared run record; a worker launches it later."""
    return {'id':uuid.uuid4().hex,**scope,'state':'preparing','created_at':store.now(),'finished_at':None,'launch_epoch':None,'prepare_epoch':time.time(),
            'tasks':[],'blocked':[],'current_task':None,'completed_tasks':[],'cancel_requested':False,'error':None,'account':None,**fields}

def _prepare_full(scope,history):
    value=_new_record(scope)
    only=scope['intent'].get('only')
    if only:
        plan=ai_extract.plan(scope['project'],scope['branch'],scope['lang'],scope['repository'],overview=True,light=True)
        rid=only[0]['repository']
        if rid not in plan['pins']:raise ValueError('Choose units of the current catalog')
        value.update(pins={rid:plan['pins'][rid]},units=_unit_catalogs(value,{'pins':{rid:plan['pins'][rid]}}))
        unit=_unit(value,rid,only[0]['target'])
        if not unit:raise ValueError('Choose units of the current catalog')
        value.update(unit_targets=[{'repository':rid,'target':unit.get('resource') or unit['id'],'kind':unit['kind']}],announced={**dict.fromkeys(CALL_KINDS,0),'unit':1})
    else:
        scopes,plans,calls=_full_plan(value,history)
        value.update(pins={rid:s['pin'] for rid,s in scopes.items()},plan=plans,announced=calls)
    value['announced']['total']=sum(value['announced'][k] for k in CALL_KINDS)
    return value

def prepare(project, branch='dev', lang='ko', repository='', launch_intended=False, intent=None, resume_from=None, expected_pins=None):
    scope = _scope(project,repository,branch,lang)
    scope['intent']=_intent(intent,scope['repository'])
    with locked():
        history=_runs()
        for current in history:
            if current['state'] in ACTIVE and current['project']==project:
                raise RunError('already_running','Analysis is already prepared or running for this code. Continue or cancel that run')
        if scope['intent']['task']=='full':
            value=_prepare_full(scope,[r for r in history if all(r[k]==scope[k] for k in ('project','branch','lang'))])
            value['launch_intended']=launch_intended
            return write(value)
        if expected_pins is not None:scope['expected_pins']=expected_pins
        plan = _plan(scope)
        scope.pop('expected_pins',None)
        value = _new_record(scope,launch_intended=launch_intended,pins=plan['pins'],tasks=plan['tasks'],blocked=plan['blocked'])
        if resume_from is not None:value['resume_from']=resume_from
        if scope['intent']['task']=='briefing':
            calls=sum(len(_briefing_groups(briefing.context(project,t['repository'],branch))[0]) for t in value['tasks'])
            value['announced']={**dict.fromkeys(CALL_KINDS,0),'briefing':calls,'total':calls}
        resource_run=scope['intent']['task']=='resources'
        if resource_run:value['resource_targets']=plan['resource_targets']
        if scope['intent']['task']=='overview' or resource_run:
            contexts={}
            for old in sorted(history,key=lambda record:record['created_at']):
                if any(old[key]!=scope[key] for key in ('project','lang','branch')):continue
                for task in value['tasks']:
                    rid=task['repository'];pin=plan['pins'][rid];target=task.get('target')
                    overview=(old.get('scope_overviews',{}).get(rid,{}).get(target) if target else old.get('overviews',{}).get(rid))
                    if not overview or overview.get('format')!='overview-v1' or not _overview_current(overview,bool(target)):continue
                    if not all(overview.get(k)==v for k,v in pin.items()):
                        if not target:continue
                        overview=_reuse_scope(overview,pin,scope,rid,contexts,True)
                        if not overview:continue
                    if target:value.setdefault('scope_overviews',{}).setdefault(rid,{})[target]=overview
                    else:value.setdefault('overviews',{})[rid]=overview
            remaining=[]
            for task in value['tasks']:
                rid=task['repository'];target=task.get('target')
                cached=task['task']=='overview' and (target in value.get('scope_overviews',{}).get(rid,{}) if target else rid in value.get('overviews',{}))
                if cached:value['completed_tasks'].append({'task':'overview','repository':rid,'target':target})
                else:remaining.append(task)
            value['tasks']=remaining
            if resource_run:
                if len(remaining)>scope['intent']['max_calls']:raise ValueError('The resource count changed; confirm the new maximum call count')
                value['resource_estimate']={'total':len(plan['resource_targets']),'cached':len(value['completed_tasks']),'max_calls':len(remaining)}
        return write(value)

def status(run_id=None, project=None, repository='', branch='dev', lang='ko',view=None,resource=None):
    if view=='signals':return unit_signals(project,repository,branch,lang)
    if view=='units':
        # Only the run files are read under the lock; the board (git and the local index) is built outside it.
        with locked():runs=_runs(project=project,lang=lang,branch=branch)
        return unit_board(project,repository,branch,lang,runs=runs)
    if view=='units_quick':return unit_quick(project,repository,branch,lang)  # reads git only, no run file
    if view=='unit':
        with locked():runs=_runs(project=project,lang=lang,branch=branch)
        return unit_result(project,repository,branch,lang,resource,runs=runs)
    with locked():
        if view=='progress':return _read_progress(run_id)
        if view=='resource' and (not isinstance(resource,str) or not resource.startswith('/')):raise ValueError('Choose a resource path')
        if run_id: return _recover(read(run_id))
        scope = _scope(project,repository,branch,lang)
        values=[_summary(p) for p in sorted(root().glob('*.json'))] if view=='latest' else _runs(project=project)
        active_project=[v for v in values if v['project']==project and v['state'] in ACTIVE]
        matches=active_project or [v for v in values if all(v[k]==scope[k] for k in scope)]
        if not matches and view in ('catalog','resource'):
            matches=[v for v in values if all(v[k]==scope[k] for k in ('project','branch','lang')) and
                     (repository in v.get('scope_overviews',{}) or repository in v.get('overviews',{}))]
        if not matches:return None
        selected=max(matches,key=lambda v:v['created_at'])
        if view=='latest':return {'id':selected['id'],'state':selected['state']}
        # A later attempt can fail before it produces its own overview. Keep the
        # latest verified sample per repository accessible across app restarts.
        saved={};scoped={};scope_pins={};contexts={}
        for record in sorted(values,key=lambda v:v['created_at']):
            if any(record[k]!=scope[k] for k in ('project','branch','lang')):continue
            for rid,overview in record.get('overviews',{}).items():
                # A record without a repository ID predates project.json; no repository it names exists now.
                if not rid or repository and repository!='*' and rid!=repository:continue
                saved[rid]=overview
            for rid,groups in record.get('scope_overviews',{}).items():
                if not rid or scope['repository'] and rid!=scope['repository']:continue
                if rid not in scope_pins:
                    try:
                        repo=store.selected_repository(project,rid)
                        ref=(repo or {}).get('refs',{}).get(branch)
                        commit=ai_extract.git(repo['path'],'rev-parse','--verify',ref+'^{commit}').strip() if ref else None
                        scope_pins[rid]={'commit':commit,'configuration':store.fingerprint(repo)} if commit else None
                    except ai_extract.READ_ERRORS:scope_pins[rid]=None
                pin=scope_pins[rid]
                entries=([(resource,groups[resource])] if resource in groups else []) if view=='resource' else groups.items()
                for target,overview in entries:
                    if not pin:continue
                    if not all(overview.get(k)==v for k,v in pin.items()):
                        overview=_reuse_scope(overview,pin,scope,rid,contexts)
                    if overview:scoped[rid,target]=overview
        if view=='resource':return scoped.get((scope['repository'],resource))
        if view=='catalog':
            selected={**_progress(selected),**({'program_observations':selected['program_observations']} if selected.get('program_observations') else {})}
            scoped={key:{k:v[k] for k in ('repository','resource','commit','configuration','format','version') if k in v} for key,v in scoped.items()}
        return {**selected,'saved_overviews':list(saved.values()),'saved_scope_overviews':list(scoped.values())}

def active():
    with locked():
        launched=[v for v in _runs() if v['state'] in ACTIVE and v.get('launch_epoch') is not None]
        return {'active':bool(launched)}

def cancel(run_id):
    with locked():
        value = _recover(read(run_id))
        if value['state'] in TERMINAL: return value
        value['cancel_requested'] = True
        # The worker checks this flag before saving under this same registry lock.
        if value['launch_epoch'] is None:
            return _seal(_cancelled(value))
        return write(value)

def retry(run_id, launch_intended=False):
    previous = status(run_id)
    if previous['state'] not in ('failed','cancelled'):
        raise RunError('not_retryable','Only failed or cancelled analysis can be retried')
    expected_pins=previous['pins'] if (previous.get('intent') or {}).get('task') in ('resources','full') else None
    resume=previous.get('resume_from',previous['id'])
    if (previous.get('error') or {}).get('code') in ('invalid_result','analysis_failed'):
        resume=None  # A conflicting final merge may need new findings.
    intent=previous.get('intent')
    return prepare(previous['project'],previous['branch'],previous['lang'],previous['repository'],
                   launch_intended=launch_intended,intent=intent,resume_from=resume,expected_pins=expected_pins)

def _refuse_start(run_id,code,message):
    """Record why a prepared, unlaunched run cannot start, then raise."""
    with locked():
        value=read(run_id)
        if value['state']=='preparing' and value.get('launch_epoch') is None: failure(value,code,message)
    raise RunError(code,message)

def start(run_id, expected_account=None):
    import cli_executor
    provider = cli_executor.availability()
    if not provider.get('available') or not provider.get('authenticated'):
        _refuse_start(run_id,provider.get('error_code') or 'executor_unavailable',provider.get('message') or 'Sign in to the Claude CLI before starting analysis')
    if not isinstance(expected_account,dict) or not expected_account or provider.get('account')!=expected_account:
        _refuse_start(run_id,'CLI_ACCOUNT_CHANGED','The Claude account changed or was not confirmed. Check the connection and start again')
    with locked():
        value = read(run_id)
        if value['state']!='preparing' or value.get('launch_epoch') is not None:
            raise RunError('already_started','This analysis has already started or finished')
        try:
            if value['intent']['task']!='full':_check_pins(value,_plan(value))
        except Exception as error:
            code=getattr(error,'code','preparation_failed')
            failure(value,code,str(error))
            raise RunError(code,str(error)) from None
        value['account']=provider['account']
        value['launch_epoch']=time.time();write(value)
        env=dict(os.environ);env['WHERE_WERE_WE_ROOT']=str(mapcore.ROOT)
        env['WHERE_WERE_WE_SETTINGS']=mapcore.settings_path()
        try:
            child=subprocess.Popen(mapcore.python_command(str(Path(__file__).resolve()),'worker',run_id),
                                   env=env,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,
                                   close_fds=True,start_new_session=True)
        except OSError:
            failure(value,'worker_start_failed','Could not start the analysis worker. Retry the analysis')
            raise RunError('worker_start_failed','Could not start the analysis worker. Retry the analysis') from None
        threading.Thread(target=child.wait,daemon=True).start()
        value['worker_pid']=child.pid
        return write(value)

def _git(repo,*args, text=False):
    try:
        return subprocess.run(['git','-C',repo,*args],check=True,capture_output=True,text=text,timeout=30).stdout
    except (subprocess.SubprocessError,OSError):
        raise RunError('source_unavailable','The pinned source could not be read; reconnect code and start again') from None

_secret=source_signals.secret
BINARY_SUFFIXES=source_signals.BINARY_SUFFIXES

def _text_candidate(file):
    """Not a credential file and not a binary suffix: a file whose text may be read."""
    return not _secret(file) and PurePosixPath(file).suffix.lower() not in BINARY_SUFFIXES

def _checkpoint(cancelled=None,deadline=None):
    if cancelled and cancelled(): raise Cancelled()
    if deadline is not None and time.monotonic()>deadline:
        raise RunError('timeout','Analysis reached its time limit; saved results were retained')

def _prefix(repo,oid,cancelled=None,deadline=None):
    env={**os.environ,'GIT_NO_LAZY_FETCH':'1'}
    process=subprocess.Popen(['git','-C',repo,'cat-file','blob',oid],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,env=env)
    selector=selectors.DefaultSelector();prefix=bytearray();until=time.monotonic()+30
    try:
        os.set_blocking(process.stdout.fileno(),False);selector.register(process.stdout,selectors.EVENT_READ)
        while len(prefix)<8192:
            _checkpoint(cancelled,deadline)
            if time.monotonic()>until:raise RunError('source_unavailable','The pinned source could not be read')
            if selector.select(.1):
                chunk=os.read(process.stdout.fileno(),8192-len(prefix))
                if not chunk:break
                prefix.extend(chunk)
        return bytes(prefix)
    finally:
        selector.close();process.stdout.close()
        if process.poll() is None:process.terminate()
        try:process.wait(timeout=2)
        except subprocess.TimeoutExpired:process.kill();process.wait()

def _blob_lines(repo,oid,cancelled=None,deadline=None):
    """Numbered lines of a text blob, or the reason it is not text."""
    if int(_git(repo,'cat-file','-s',oid,text=True))>MAX_PROMPT_FILE_BYTES:
        prefix=_prefix(repo,oid,cancelled,deadline)
        try:codecs.getincrementaldecoder('utf-8')().decode(prefix,final=False)
        except UnicodeDecodeError:return 'binary'
        if b'\x00' in prefix:return 'binary'
    try:text=_git(repo,'cat-file','blob',oid).decode('utf-8')
    except UnicodeDecodeError:return 'binary'
    if '\x00' in text:return 'binary'
    return _numbered(text)

def _numbered(text):return [{'line':i,'text':line} for i,line in enumerate(text.splitlines(),1)]

PREFETCH_MIN = 16  # files; fewer are read one by one

def _prefetch(repo,entries,blobs,selected):
    """Fill blobs with the numbered lines of many eligible files through one git cat-file stream (what _blob_lines gives one file at a time)."""
    wanted={}
    for entry in entries:
        if not entry:continue
        meta,raw_file=entry.split(b'\t',1);mode,kind,oid=meta.split()
        try:file=raw_file.decode('utf-8')
        except UnicodeError:continue
        if oid in blobs or selected is not None and file not in selected:continue
        if mode in (b'100644',b'100755') and kind==b'blob' and _text_candidate(file):wanted[oid]=file
    if len(wanted)<PREFETCH_MIN:return
    rows=[(file,oid) for oid,file in wanted.items()]
    by_file={file:oid for oid,file in wanted.items()}
    for file,text,_ in source_signals.stream(repo,rows):
        blobs[by_file[file]]=_numbered(text)
    for oid in wanted:blobs.setdefault(oid,'binary')  # the stream skips blobs that are not UTF-8 text without NUL

def export_source(repo, commit, cancelled=None, deadline=None, selected=None):
    """Export immutable regular text blobs only. Never inspect the checkout or follow symlinks."""
    _checkpoint(cancelled,deadline)
    entries=_git(repo,'ls-tree','-rz','--full-tree',commit).split(b'\0');blobs={}
    _prefetch(repo,entries,blobs,selected.get(commit,set()) if selected is not None else None)
    files=[];omitted=[]
    for entry in entries:
        _checkpoint(cancelled,deadline)
        if not entry: continue
        meta,raw_file=entry.split(b'\t',1)
        mode,kind,oid=meta.split()
        try:file=raw_file.decode('utf-8')
        except UnicodeError:continue  # as _blobs: a path that is not UTF-8 cannot be cited
        if selected is not None and file not in selected.get(commit,set()):continue
        if _secret(file): omitted.append({'file':file,'reason':'credential_file'});continue
        if mode not in (b'100644',b'100755') or kind!=b'blob':
            omitted.append({'file':file,'reason':'not_regular_source'});continue
        if PurePosixPath(file).suffix.lower() in BINARY_SUFFIXES:
            omitted.append({'file':file,'reason':'binary_asset'});continue
        lines=blobs.get(oid)
        if lines is None:lines=blobs[oid]=_blob_lines(repo,oid.decode(),cancelled,deadline)
        if isinstance(lines,str):omitted.append({'file':file,'reason':lines});continue
        files.append({'file':file,'lines':lines})
    return [{'commit':commit,'files':files,'omitted':omitted}]

def _request(value,task):
    args=(value['project'],value['branch'],value['lang'],task['repository'])
    if task['task']=='overview' and (task.get('target') or task.get('pack_targets')) and (value.get('intent') or {}).get('task')=='full':
        # A unit explanation depends only on the pinned commit and configuration, not on the saved map base:
        # skip the whole-tree read that the map and first overview need.
        pin=ai_extract.pin_request(value['project'],value['branch'],task['repository'])
        return {'commit':pin['commit'],'record_arguments':{'project':value['project'],'repository':task['repository'],'branch':value['branch'],
                                                          'lang':value['lang'],'commit':pin['commit'],'configuration':pin['record_arguments']['configuration']}}
    if task['task'] in ('analysis','overview'): return ai_extract.request(*args,overview=True)
    if task['task']=='briefing': return briefing.request(value['project'],task['repository'],value['branch'],value['lang'])
    return ai_extract.task_request(value['project'],task['task'],value['branch'],value['lang'],task['repository'],task.get('target',''),overview=True)

# Moved to analysis_packets.py and re-exported here, so analysis_run.<name> keeps working for callers and tests.
# Run as a script this module is __main__; registering it under its own name keeps the moved modules on this one copy.
sys.modules.setdefault('analysis_run',sys.modules[__name__])
from analysis_packets import (  # noqa: E402,F401
    BRIEF_BODY_CHARS, BRIEF_STRUCTURE_CHARS, CALLER_LINES, DETAIL_BYTES, LEFT_OUT, MAX_BRIEFING_CALLS,
    MAX_JOB_FILES, MAX_STEPS_CALLS, NOT_ANSWERED, NOT_READ, PREAMBLE, REF_RULE,
    ROUTE_BYTES, UNIT_BYTES, USE_FILE_BYTES, USE_FILE_RULE, USE_LINES, _REGULAR,
    _around, _briefing_groups, _changed, _cited, _detail, _encoded,
    _endpoints, _feature_groups, _file_maps, _fill_rows, _first_files, _flow_details,
    _overview_anchors, _overview_cli, _overview_current, _overview_workspace, _pack_envelope, _quick_overview,
    _ref_schema, _regular_files, _resource_rows, _result, _reuse_scope, _reuse_unit,
    _row_cost, _rows, _same_unit, _save, _scope_evidence_digest, _size,
    _spans, _strict_jobs, _strict_result, _unit_anchors)

FATAL_CODES = cli_executor.FATAL_CODES


def generate(value,task,request,executor,cancelled,deadline,check):
    """One task the user asked for: a unit or route explanation (one call over bounded lines, _quick_overview),
    or a detail task (steps, jobs, briefing; _detail)."""
    repo=None;raw=None
    if task['task']!='briefing':
        conf,bundle,_,_=ai_extract.context(value['project'],task['repository'],value['branch'])
        repo=conf['path'];raw=bundle[value['branch']]
    def validate(result):
        pins=request['record_arguments']
        for key in ('commit','configuration','base','snapshot','branch','lang'):
            if key in result and result[key]!=pins.get(key):raise RunError('pins_changed','Analysis response named a different source pin')
        if 'language' in result and result['language']!=pins.get('lang'):raise RunError('pins_changed','Analysis response named a different language')
        if repo:
            try:_strict_result(task['task'],result,repo,request['commit'],request,raw)
            except RunError:raise
            except (KeyError,TypeError,ValueError):raise InvalidClaim('An analysis claim did not match the task schema') from None
    def invoke(payload):
        check();prompt=_encoded(payload);size=len(prompt.encode())
        if size>MAX_PROMPT_BYTES:raise RunError('source_too_large','An analysis context could not fit a bounded input')
        _count(value['id'],size,task['task'])
        reply=executor(prompt,cancelled=cancelled,timeout=min(TASK_SECONDS,max(1,int(deadline-time.monotonic()))))
        check()
        return _result(reply)
    if task.get('pack_targets'):
        prepared=[]
        for i,target in enumerate(task['pack_targets']):
            try:
                # Each scope supplies at most 4 × 24 line refs. Disjoint ranges
                # make another scope's otherwise valid citation fail validation.
                packet,finalize=_quick_overview(repo,request,value['lang'],None,cancelled,deadline,raw,target if not _plain_unit(value,task['repository'],target) else None,ref_offset=i*100,unit=_plain_unit(value,task['repository'],target))
            except RunError as error:
                if not prepared or error.code!='scope_unavailable':raise
                break
            candidate=[p for _,p,_ in prepared]+[packet]
            if len(candidate)>RESOURCE_PACK_SIZE and not all(_plain_unit(value,task['repository'],t) for t in task['pack_targets']):
                # An ordinary four-scope packet can carry eight endpoint pairs
                # and 384 source rows. Extend only one-endpoint registrations
                # without action/data traces, within the same evidence budget.
                if any(len(p.get('connections',[]))!=1 or
                       p['connections'][0].get('kind')!='server_registration' or
                       p['connections'][0].get('details') for p in candidate):break
                if sum(len(f['lines']) for p in candidate for f in p['sources'])>4*4*24:break
            envelope=_pack_envelope(candidate)
            if len(_encoded(envelope).encode())>MAX_PROMPT_BYTES and prepared:break
            prepared.append((target,packet,finalize))
            payload=envelope
        if len(prepared)==1:
            target,packet,finalize=prepared[0]
            return {'packed_overviews':{target:finalize(invoke(packet))}}
        rows=invoke(payload).get('results')
        if not isinstance(rows,list):raise InvalidClaim('Missing independent resource results')
        verified={};invalid=[]
        for target,_,finalize in prepared:
            matches=[row for row in rows if isinstance(row,dict) and row.get('resource')==target]
            if len(matches)!=1:
                invalid.append(target)
                continue
            try:verified[target]=finalize(matches[0])
            except InvalidClaim:invalid.append(target)
        return {'packed_overviews':verified,'invalid_scopes':invalid}
    if task['task']=='overview':
        target=task.get('target');plain=_plain_unit(value,task['repository'],target) if target else None
        return _quick_overview(repo,request,value['lang'],invoke,cancelled,deadline,raw,None if plain else target,unit=plain)
    counted=_counted(value['id'],executor,cancelled,task['task'])
    def ask(prompt):
        check();reply=counted(prompt);check()
        return reply
    return _detail(value,task,request,ask,validate)

# A refresh fixes these briefing preconditions (briefing.request); a running refresh or update only needs waiting out (project.locked).
REFRESHABLE = ('Code version changed','Collect again using','Collect this project again')
BUSY = 'This project is already being updated'

def _ready_briefing(run_id, cancelled, refresh=None, wait=None):
    """Before a changes analysis: wait out a running refresh, refresh at most once when the collected code is behind,
    then pin the run to the evidence that exists now. Anything still blocked fails in the task loop with its reason."""
    refresh=refresh or store.refresh_project;wait=wait or time.sleep
    refreshed=False;until=time.monotonic()+REFRESH_WAIT_SECONDS
    while True:
        if cancelled(): raise Cancelled()
        with locked():value=read(run_id)
        plan=_plan(value)
        reason=next((str(t.get('reason','')) for t in plan['blocked'] if t['task']=='briefing'),'')
        step='wait_refresh' if reason.startswith(BUSY) and time.monotonic()<until else 'refresh' if reason.startswith(REFRESHABLE) and not refreshed else None
        if step is None:break
        with locked():
            value=read(run_id);value.update(current_task=step);write(value)
        if step=='wait_refresh':wait(2)
        else:refresh(value['project'],value['repository']);refreshed=True
    with locked():
        value=read(run_id)
        value.update(pins=plan['pins'],tasks=plan['tasks'],blocked=plan['blocked'],current_task=None)
        calls=sum(len(_briefing_groups(briefing.context(value['project'],t['repository'],value['branch']))[0]) for t in plan['tasks'])
        value['announced']={**dict.fromkeys(CALL_KINDS,0),'briefing':calls,'total':calls}
        write(value)

def run(run_id, executor=None):
    """Synchronous worker entry; executor(prompt, cancelled=callable, timeout=seconds) is injectable."""
    with (root()/(run_id+'.worker.lock')).open('a') as worker_lock:
        try: fcntl.flock(worker_lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError: raise RunError('already_running','This analysis worker is already running') from None
        with locked():
            value=read(run_id)
            if value['state'] in TERMINAL: return value
            if value['state']!='preparing':
                # Acquiring this lock means the previous worker has gone.
                # Its last model request may already have reached the provider.
                if value.get('cancel_requested'):
                    return write(_cancelled(value))
                return failure(value,'interrupted','Analysis worker stopped. Retry to finish missing tasks; saved results were retained')
            value.update(state='running',launch_epoch=time.time());write(value)
        started=time.monotonic()
        cancelled=_cancellation_probe(run_id)
        try:
            if executor is None:
                import cli_executor
                if not value.get('account'): raise RunError('CLI_ACCOUNT_CHANGED','Check the Claude connection and start analysis from the app')
                executor=lambda prompt,**kwargs:cli_executor.execute(prompt,expected_account=value['account'],**kwargs)
            if (value.get('intent') or {}).get('task')=='full':
                (_explain_unit if value['intent'].get('only') else _run_full)(run_id,executor,cancelled)
                return _complete(run_id)
            if (value.get('intent') or {}).get('task')=='briefing': _ready_briefing(run_id,cancelled)
            resource_run=(value.get('intent') or {}).get('task')=='resources'
            task_limit=len(value['tasks'])+1 if resource_run else MAX_TASKS
            deadline=started+(max(MAX_SECONDS,task_limit*TASK_SECONDS) if resource_run else MAX_SECONDS)
            for _ in range(task_limit):
                if cancelled(): raise Cancelled()
                if time.monotonic()>deadline: raise RunError('timeout','Analysis reached its time limit. Retry to finish remaining tasks')
                with locked():value=read(run_id)  # failures recorded by the previous task count in this plan
                plan=_plan(value);_check_pins(value,plan)
                with locked():
                    value=read(run_id)
                    value.update(tasks=plan['tasks'],blocked=plan['blocked']);write(value)
                if not plan['tasks']:
                    if value.get('unavailable_resources'):
                        raise RunError('analysis_blocked','Saved all eligible resource explanations; '+str(len(value['unavailable_resources']))+' resource scopes had no eligible source evidence')
                    if plan['blocked']: raise RunError('analysis_blocked','Some analysis is blocked: '+str(plan['blocked'][0].get('reason','Review project settings')))
                    return _complete(run_id)
                task=plan['tasks'][0]
                if resource_run and len(value['resource_targets'])>=RESOURCE_PACK_SIZE:
                    targets=[t['target'] for t in plan['tasks'][:SIMPLE_RESOURCE_PACK_SIZE] if t['repository']==task['repository']]
                    if len(targets)>1:task={**task,'pack_targets':targets}
                request=_request(value,task)
                args=request['record_arguments']
                if task['task']=='briefing':
                    if args['input_hash']!=value['pins'].get('@briefing',{}).get('input_hash'): raise RunError('pins_changed','Briefing evidence changed; start again')
                elif any(args[k]!=value['pins'].get(task['repository'],{}).get(k) for k in ('commit','configuration')):
                    raise RunError('pins_changed','Task source changed; start again')
                with locked():
                    value=read(run_id)
                    if value['cancel_requested']: raise Cancelled()
                    _check_pins(value,_plan(value))
                    value.update(state='running',current_task=task);write(value)
                def check():
                    _checkpoint(cancelled,deadline)
                    try:
                        _check_pins(value,_plan(value))
                        current=_request(value,task)['record_arguments']
                    except RunError:raise
                    # A detail request refuses a map of another commit: the source moved during the call.
                    except ValueError as error:raise RunError('pins_changed',str(error)) from None
                    if current!=request['record_arguments']:raise RunError('pins_changed','The analysis input or saved base changed')
                try:
                    result=generate(value,task,request,executor,cancelled,deadline,check)
                except RunError as error:
                    if not resource_run or error.code!='scope_unavailable':raise
                    with locked():
                        value=read(run_id)
                        if value['cancel_requested']:raise Cancelled()
                        _check_pins(value,_plan(value))
                        value.setdefault('unavailable_resources',[]).append({'repository':task['repository'],'target':task['target'],'reason':str(error)})
                        value.update(current_task=None);write(value)
                    continue
                if time.monotonic()>deadline: raise RunError('timeout','Analysis reached its time limit; late output was not saved')
                if isinstance(result,dict): result=json.dumps(result,ensure_ascii=False)
                if not isinstance(result,str) or len(result)>8_000_000: raise RunError('invalid_result','The analysis executor returned invalid output; saved results were retained')
                with locked():
                    value=read(run_id)
                    if value['cancel_requested']: raise Cancelled()
                    _check_pins(value,_plan(value))
                    value['state']='saving';write(value)
                    if task.get('pack_targets'):
                        rid=task['repository']
                        packed=json.loads(result)
                        for target,overview in packed['packed_overviews'].items():
                            store_name='unit_overviews' if _plain_unit(value,rid,target) else 'scope_overviews'
                            value.setdefault(store_name,{}).setdefault(rid,{})[target]={'repository':rid,**value['pins'][rid],**overview}
                            value['completed_tasks'].append({'repository':rid,'task':'overview','target':target})
                        value.update(state='running',current_task=None);write(value)
                        if packed.get('invalid_scopes'):raise InvalidClaim('Some resource results did not match their own evidence; verified resources were saved')
                        continue
                    if task['task']=='overview':
                        rid=task['repository']
                        overview={'repository':rid,**value['pins'][rid],**json.loads(result)}
                        if task.get('target'):value.setdefault('unit_overviews' if _plain_unit(value,rid,task['target']) else 'scope_overviews',{}).setdefault(rid,{})[task['target']]=overview
                        else:value.setdefault('overviews',{})[rid]=overview
                    else:_save(task,request,result)
                    value['completed_tasks'].append({k:task.get(k) for k in ('repository','task','target')})
                    value.update(state='running',current_task=None);write(value)
            raise RunError('task_limit','Analysis reached its task limit. Retry to finish remaining tasks')
        except Exception as error:
            with locked():
                value=read(run_id)
                if isinstance(error,Cancelled) or value['cancel_requested']:
                    value['error']=None;return _seal(_cancelled(value))
                # Never persist raw subprocess output (it may contain credentials/source).
                code=getattr(error,'code',None) or 'analysis_failed'
                message=str(error) if isinstance(error,(ValueError,RunError)) else 'Analysis could not finish. Retry to finish missing tasks; saved results were retained'
                return failure(value,code,message)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command',choices=('prepare','start','status','cancel','retry','worker','providers','active'))
    parser.add_argument('value',nargs='?');parser.add_argument('--project');parser.add_argument('--run-id')
    parser.add_argument('--repository',default='');parser.add_argument('--branch',default='dev');parser.add_argument('--lang',default='ko')
    parser.add_argument('--view',choices=('progress','catalog','resource','units','units_quick','unit','signals','latest'));parser.add_argument('--resource')
    parser.add_argument('--intent',type=json.loads);parser.add_argument('--expected-account')
    args=parser.parse_args()
    if args.command=='providers': result=providers()
    elif args.command=='active': result=active()
    elif args.command in ('prepare','start'):
        prepared=prepare(args.value or args.project,args.branch,args.lang,args.repository,launch_intended=args.command=='start',intent=args.intent)
        result=start(prepared['id'],json.loads(args.expected_account) if args.expected_account else None) if args.command=='start' else prepared
    elif args.command=='status':
        result=status(args.run_id or args.value,project=args.project,repository=args.repository,branch=args.branch,lang=args.lang,view=args.view,resource=args.resource)
    elif args.command=='retry': result=start(retry(args.run_id or args.value,launch_intended=True)['id'],json.loads(args.expected_account) if args.expected_account else None)
    else: result={'cancel':cancel,'worker':run}[args.command](args.run_id or args.value)
    print(json.dumps(result,ensure_ascii=False))

if __name__=='__main__':
    try: main()
    except Exception as error:
        print(json.dumps({'error':{'code':getattr(error,'code','invalid_request'),'message':str(error)[:1000]}},ensure_ascii=False),file=sys.stderr)
        sys.exit(1)

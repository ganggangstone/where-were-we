"""Project configuration, repository snapshots, and a shared UI/MCP read model."""
from contextlib import contextmanager, nullcontext
from datetime import datetime, timezone
import argparse
import copy
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import threading
import time
import shutil
import subprocess
import sys
import tempfile
import uuid
from urllib.parse import urlsplit
sys.path.insert(0, str(Path(__file__).resolve().parent))

NAMES = ('dev', 'main', 'dev.prev', 'main.prev', 'status', 'changes', 'groups', 'flows', 'system', 'system.ai', 'jobs', 'tests')
LOGIN = r'[a-zA-Z0-9][a-zA-Z0-9-]{0,38}'  # a GitHub login
STATUS_LISTS = ('open_prs','merged_prs','branches','worktrees','issues','overlaps')

def now():return datetime.now(timezone.utc).isoformat()
def digest(value):return hashlib.sha256(json.dumps(value,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
def same(a,b):return bool(a and b) and (str(a).startswith(str(b)) or str(b).startswith(str(a)))  # one commit, short or full
def home(name):
    import mapcore
    if not isinstance(name,str) or not name or name in ('.','..') or any(x in name for x in ('/','\\','\x00')):
        raise ValueError('Invalid project name')
    return Path(mapcore.ROOT)/name

def read(path, default=None):
    if not path.exists():return copy.deepcopy(default)
    return json.loads(path.read_text())

def atomic(path, value):
    path.parent.mkdir(parents=True,exist_ok=True)
    fd, temp = tempfile.mkstemp(prefix='.write-',dir=path.parent)
    try:
        with os.fdopen(fd,'w') as stream:
            json.dump(value,stream,ensure_ascii=False,indent=1);stream.flush();os.fsync(stream.fileno())
        os.replace(temp,path)
    finally:
        if os.path.exists(temp):os.unlink(temp)

_HELD=set()  # (thread, project root) pairs: the MCP server runs tools in threads, and only the holding thread may skip the lock
LOCK_WAIT=3  # seconds a lock request waits for another holder before it reports the project busy
@contextmanager
def locked(name):
    root=home(name);root.mkdir(parents=True,exist_ok=True)
    with (root/'.project.lock').open('a') as stream:
        # A short read elsewhere (the board, a status check) holds the lock for a moment; wait it out instead of failing a pin read.
        until=time.monotonic()+LOCK_WAIT
        while True:
            try:fcntl.flock(stream,fcntl.LOCK_EX|fcntl.LOCK_NB);break
            except BlockingIOError:
                if time.monotonic()>=until:raise ValueError('This project is already being updated; try again after it finishes')
                time.sleep(.05)
        held=(threading.get_ident(),root);_HELD.add(held)
        try:yield
        finally:_HELD.discard(held);fcntl.flock(stream,fcntl.LOCK_UN)

def config(name):
    migrate(name)
    value=read(home(name)/'project.json')
    return validate(value) if value is not None else None

MIGRATED='original'  # the one repository of a project made before project.json
OLD_FILES='.before-project-json'
def migrate(name):
    """A folder from before project.json keeps one code's map files in the folder itself. Make it a current project with one
    repository: the snapshot is published first and project.json written last, so a crash leaves the old files in charge; the old
    files move to OLD_FILES only once the snapshot reads them back. Repeats harmlessly. No AI, no network."""
    root=home(name)
    # A collection stage folder holds one repository's files by design.
    if os.environ.get('WHERE_WERE_WE_COLLECTION_STAGE') or not any((root/(key+'.json')).exists() for key in NAMES):return
    with nullcontext() if (threading.get_ident(),root) in _HELD else locked(name):  # an update that holds the lock migrates inside it
        if not (root/'project.json').exists():
            raw={key:read(root/(key+'.json')) for key in NAMES}
            m=raw['dev'] or raw['main']
            if not m:return
            import mapcore
            refs={role:raw[role].get('ref') or mapcore.configured_refs().get(role) if raw[role] else None for role in ('dev','main')}  # a role without a map was not collected
            old_github=states(name).get('@github',{})
            item={'id':MIGRATED,'name':name,'path':m['repo'],'refs':refs,'layout':{}}
            if old_github.get('path')==m['repo'] and (old_github.get('github') or {}).get('account'):item['github']=old_github['github']
            conf=validate({'repositories':[item]});repo=conf['repositories'][0]
            # Saved AI results name the one-branch configuration the old layout read them with.
            old={fingerprint({'path':m['repo'],'refs':{role:refs[role]},'layout':{}}) for role in ('dev','main') if raw[role]}
            def pin(value):
                if isinstance(value,dict):return {k:fingerprint(repo) if k=='configuration' and v in old else pin(v) for k,v in value.items()}
                return [pin(v) for v in value] if isinstance(value,list) else value
            shutil.rmtree(root/'repositories'/MIGRATED,ignore_errors=True)  # a snapshot left by a crash before the switch
            _publish(name,MIGRATED,pin(raw),{'fingerprint':fingerprint(repo)},collection=False)
            atomic(root/'project.json',conf)
        repo=next((r for r in validate(read(root/'project.json'))['repositories'] if r['id']==MIGRATED),None)
        folder=repository_folder(name,repo,states(name)) if repo else None
        names=[key+'.json' for key in NAMES if (root/(key+'.json')).exists()]
        if not folder or any(read(folder/n) is None for n in names):return  # not verified: the old files stay where they are
        (root/OLD_FILES).mkdir(exist_ok=True)
        # Kept rather than deleted: the only copy of the user's data before this change. The comparison caches are rebuilt.
        for path in [*(root/n for n in names),*root.glob('*.base.json'),*root.glob('*.current-basic.json')]:os.replace(path,root/OLD_FILES/path.name)
        state=states(name);state.pop('@github',None)
        state['@review']={(MIGRATED+key if key.startswith(':') else key):v for key,v in state.get('@review',{}).items()}
        if not state['@review']:state.pop('@review')
        atomic(root/'repository-state.json',state)
def fingerprint(repo):
    return hashlib.sha256(json.dumps({k:repo.get(k) for k in ('path','refs','layout')},sort_keys=True).encode()).hexdigest()

def github_origin(path):
    result=subprocess.run(['git','-C',path,'remote','get-url','origin'],capture_output=True,text=True)
    if result.returncode:return None
    remote=result.stdout.strip()
    match=re.fullmatch(r'(?:[^@/]+@)?([^:/]+):([^\s]+)',remote) if '://' not in remote else None
    parsed=urlsplit(remote if '://' in remote else '')
    host,slug=(match.group(1),match.group(2)) if match else (parsed.hostname,parsed.path.lstrip('/'))
    if not host or not re.fullmatch(r'[a-zA-Z0-9.-]+',host) or not slug or len(slug.removesuffix('.git').split('/'))!=2:return None
    # Non-GitHub remotes retain their own Git authentication.
    if host!='github.com':return None
    return {'host':host,'repository':slug.removesuffix('.git'),'https':parsed.scheme=='https'}

def github_error(identity,kind):
    return ValueError('GITHUB_ACCESS|'+identity.get('host','github.com')+'|'+identity.get('account','')+'|'+kind)

def github_run(args,env,identity,kind):
    try:result=subprocess.run(['gh',*args],env=env,capture_output=True,text=True,timeout=30)
    except (OSError,subprocess.TimeoutExpired):raise github_error(identity,kind) from None
    if result.returncode:raise github_error(identity,kind)
    return result.stdout.strip()

def github_environment(repo,check_access=True,origin=None):
    """Credentials live only in the collection child, never argv/config/logs."""
    env=dict(os.environ)
    for key in ('GH_REPO','GH_HOST','GH_DEBUG','DEBUG','GIT_TRACE','GIT_TRACE_CURL','GIT_CURL_VERBOSE','WHERE_WERE_WE_GITHUB'):
        env.pop(key,None)
    origin=origin or (github_origin(repo['path']) if repo.get('path') else None)
    identity=repo.get('github') or {}
    if not origin:return env
    if identity and identity['host']!=origin['host']:raise github_error(identity,'remote_changed')
    identity=identity or {'host':origin['host']}
    host=identity['host'];env['GH_HOST']=host;env['GH_PROMPT_DISABLED']='1';env['GIT_TERMINAL_PROMPT']='0'
    account=identity.get('account')
    if account:
        # Ignore credentials inherited from an unrelated terminal/agent task.
        stored=dict(env)
        for key in ('GH_TOKEN','GITHUB_TOKEN','GH_ENTERPRISE_TOKEN','GITHUB_ENTERPRISE_TOKEN'):stored.pop(key,None)
        token=github_run(['auth','token','--hostname',host,'--user',account],stored,identity,'login')
        env=stored;env['GH_TOKEN']=token
    actual=github_run(['api','user','--hostname',host,'--jq','.login'],env,identity,'login')
    if not re.fullmatch(LOGIN,actual) or account and actual.lower()!=account.lower():raise github_error(identity,'login')
    identity={'host':host,'account':actual}
    if check_access:
        github_run(['repo','view',host+'/'+origin['repository'],'--json','nameWithOwner'],env,identity,'repository')
    # A command-scoped helper replaces any active-account credential helper.
    # SSH remotes continue to use the user's existing SSH keys.
    if origin['https']:
        count=int(env.get('GIT_CONFIG_COUNT','0'))
        for value in ('','!gh auth git-credential'):
            env['GIT_CONFIG_KEY_'+str(count)]='credential.https://'+host+'.helper'
            env['GIT_CONFIG_VALUE_'+str(count)]=value;count+=1
        env['GIT_CONFIG_COUNT']=str(count)
    env['WHERE_WERE_WE_GITHUB']=json.dumps(identity)
    return env

def refresh_environment(repo):
    origin=github_origin(repo['path'])
    if not origin:
        return dict(os.environ,WHERE_WERE_WE_GITHUB='',WHERE_WERE_WE_REMOTE_STATUS='not_configured')
    try:
        return dict(github_environment(repo,origin=origin),WHERE_WERE_WE_REMOTE_STATUS='available',WHERE_WERE_WE_REMOTE_REPOSITORY=origin['repository'])
    except ValueError as error:
        if repo.get('managed') or not str(error).startswith('GITHUB_ACCESS|'):raise
        return dict(os.environ,WHERE_WERE_WE_GITHUB='',WHERE_WERE_WE_REMOTE_STATUS='unavailable',WHERE_WERE_WE_REMOTE_REPOSITORY=origin['repository'])

def capture_github(repo):
    if repo.get('github'):return repo
    try:
        env=github_environment(repo,check_access=False)
        if env.get('WHERE_WERE_WE_GITHUB'):repo['github']=json.loads(env['WHERE_WERE_WE_GITHUB'])
    except ValueError:pass  # Offline registration is valid; first refresh retries.
    return repo

def github_repository(name,rid):
    conf=config(name)
    if conf:
        repo=next((r for r in conf['repositories'] if r['id']==rid),None)
        if not repo:raise ValueError('Unknown repository')
        return repo
    raise ValueError('Refresh or connect code first')

def remember_github(name,repo):
    capture_github(repo)
    if not repo.get('github'):return
    conf=config(name)
    for item in conf['repositories']:
        if item['id']==repo['id']:item['github']=repo['github']
    atomic(home(name)/'project.json',conf)

def github_accounts(name,rid):
    repo=github_repository(name,rid);origin=github_origin(repo['path'])
    if not origin:raise ValueError('This code does not use a github.com origin')
    env=dict(os.environ)
    for key in ('GH_TOKEN','GITHUB_TOKEN','GH_DEBUG','DEBUG'):env.pop(key,None)
    identity=repo.get('github') or {'host':origin['host']}
    value=github_run(['auth','status','--hostname',origin['host'],'--json','hosts','--jq','[.hosts[][] | .login] | unique'],env,identity,'login')
    accounts=json.loads(value)
    return {'accounts':[a for a in accounts if isinstance(a,str) and re.fullmatch(LOGIN,a)],'selected':identity.get('account','')}

def set_github_account(name,rid,account):
    if not re.fullmatch(LOGIN,account):raise ValueError('Choose a GitHub account')
    with locked(name):
        repo=github_repository(name,rid);origin=github_origin(repo['path'])
        if not origin:raise ValueError('This code does not use a github.com origin')
        repo['github']={'host':origin['host'],'account':account}
        github_environment(repo)  # Check identity and access before saving.
        remember_github(name,repo)
    return 'GitHub account saved'

def validate(data):
    if not isinstance(data,dict) or not isinstance(data.get('repositories'),list) or not data['repositories']:
        raise ValueError('Add at least one repository')
    result={'version':1,'repositories':[],'shared_data':copy.deepcopy(data.get('shared_data',[]))}
    ids=set();paths=set()
    for item in data['repositories']:
        rid=item.get('id','')
        if not re.fullmatch(r'[a-z][a-z0-9-]{0,47}',rid) or rid in ids:raise ValueError('Repository IDs must be unique lowercase names')
        raw=item.get('path','')
        if not isinstance(raw,str) or not raw or not os.path.isabs(os.path.expanduser(raw)):raise ValueError('Use an absolute repository folder path')
        path=os.path.realpath(os.path.expanduser(raw))
        if path in paths:raise ValueError('This repository folder is already registered')
        refs=item.get('refs',{'dev':'origin/dev','main':'origin/main'})
        if not isinstance(refs,dict):raise ValueError('Invalid refs')
        refs={key:refs.get(key) for key in ('dev','main')}
        if not any(refs.values()) or any(v is not None and (not isinstance(v,str) or not v or v.startswith('-') or any(c in v for c in '\n\r\x00')) for v in refs.values()):raise ValueError('Choose at least one valid branch ref')
        layout=item.get('layout',{})
        if not isinstance(layout,dict) or any(k not in ('frontend','backend') for k in layout):raise ValueError('Invalid source roots')
        for v in layout.values():
            if v is not None and (not isinstance(v,str) or not v or v.startswith('/') or '..' in v.split('/') or '\\' in v):raise ValueError('Source roots must be repository-relative paths')
        entry={'id':rid,'name':str(item.get('name') or rid),'path':path,'refs':refs,'layout':layout,'api_targets':item.get('api_targets',[])}
        if item.get('url'):
            import connections
            entry.update(url=connections.parse_url(item['url']),managed=bool(item.get('managed')))
        if item.get('github'):
            identity=item['github']
            if not isinstance(identity,dict) or identity.get('host')!='github.com' or not isinstance(identity.get('account'),str) or not re.fullmatch(LOGIN,identity['account']):raise ValueError('Choose a GitHub account')
            entry['github']={'host':identity['host'],'account':identity['account']}
        result['repositories'].append(entry);ids.add(rid);paths.add(path)
    for item in result['repositories']:
        targets=item['api_targets']
        if not isinstance(targets,list) or len(targets)!=len(set(targets)) or any(t not in ids or t==item['id'] for t in targets):raise ValueError('API destinations must name other registered repositories')
    shared=set();members=set()
    if not isinstance(result['shared_data'],list):raise ValueError('Invalid shared data mapping')
    for store in result['shared_data']:
        sid=store.get('id','')
        if not re.fullmatch(r'[a-z][a-z0-9-]{0,47}',sid) or sid in shared:raise ValueError('Invalid shared data ID')
        shared.add(sid)
        for member in store.get('members',[]):
            key=(member.get('repository'),member.get('table'))
            if key[0] not in ids or not isinstance(key[1],str) or not key[1] or key in members:raise ValueError('Invalid or duplicate shared data member')
            members.add(key)
    return result

def configure(name, data):
    import connections
    proposed=connections.prepare(name,data)
    config(name)  # an older folder becomes a project first, so its repository is kept as configured
    with locked(name):
        existing=read(home(name)/'project.json')
        for repo in proposed['repositories']:
            previous=next((r for r in (existing or {}).get('repositories',[]) if r['id']==repo['id'] and r['path']==repo['path']),{})
            if previous.get('github') and not repo.get('github'):repo['github']=previous['github']
            if repo.get('managed'):
                try:connections.ensure(name,repo)
                except ValueError as error:raise ValueError(str(error)+'|'+repo['id']) from None
            else:capture_github(repo)
        atomic(home(name)/'project.json',proposed)
    return proposed

def states(name):return read(home(name)/'repository-state.json',{})
def _publish(name,rid, bundle, meta, collection=True):
    root=home(name);generation=uuid.uuid4().hex
    folder=root/'repositories'/rid/'snapshots'/generation
    folder.mkdir(parents=True)
    for key,value in bundle.items():
        if key in NAMES and value is not None:atomic(folder/(key+'.json'),value)
    state=states(name);record={**state.get(rid,{}),**meta,'generation':generation}
    if collection:record.update(last_attempt=now(),last_success=now(),error=None,in_progress=False)
    state[rid]=record
    atomic(root/'repository-state.json',state)
    _prune(name,rid,state)

SNAPSHOT_KEEP=3  # newest generations kept per repository: a reader that took the previous pointer without the lock still finds its folder
def _prune(name,rid,state):
    """Remove superseded snapshot generations of one repository, under the caller's project lock. A generation
    repository-state.json names is never removed. Analysis runs pin a commit and configuration, not a generation."""
    named={record.get('generation') for record in state.values() if isinstance(record,dict)}
    folders=[p for p in (home(name)/'repositories'/rid/'snapshots').iterdir() if p.is_dir() and re.fullmatch(r'[a-f0-9]{32}',p.name)]
    folders.sort(key=lambda p:(p.stat().st_mtime_ns,p.name),reverse=True)
    for folder in folders[SNAPSHOT_KEEP:]:
        if folder.name not in named:shutil.rmtree(folder,ignore_errors=True)

def publish(name,rid,bundle,meta):
    with locked(name):
        if rid not in {r['id'] for r in (config(name) or {}).get('repositories',[])}:raise ValueError('Unknown repository')
        _publish(name,rid,bundle,meta)

FAILURE_CHARS=1600  # the end of a collection child's output kept as its failure reason
_SECRETS=((re.compile(r'\b([a-zA-Z][a-zA-Z0-9+.-]*://)[^/\s@]+@'),r'\1***@'),  # user:token@ in a URL
          (re.compile(r'\b(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})'),'***'),
          (re.compile(r'(?i)\b(x-access-token:)[^@\s]+'),r'\1***'),
          (re.compile(r'(?i)\b(authorization:\s*(?:bearer|token|basic)\s+)\S+'),r'\1***'))
def failure_text(text):
    """A failure reason safe to save and show: credentials masked first, then only the last non-blank lines that fit FAILURE_CHARS."""
    text='\n'.join(line.rstrip() for line in str(text).splitlines() if line.strip())
    for pattern,replacement in _SECRETS:text=pattern.sub(replacement,text)
    return text[-FAILURE_CHARS:]

def _failed(name,rid,error):
    state=states(name);state[rid]={**state.get(rid,{}),'last_attempt':now(),'error':failure_text(error),'in_progress':False}
    atomic(home(name)/'repository-state.json',state)

def failed(name,rid,error):
    with locked(name):_failed(name,rid,error)

def repository_folder(name,repo,state):
    generation=state.get(repo['id'],{}).get('generation')
    if generation:
        if not re.fullmatch(r'[a-f0-9]{32}',generation):raise ValueError('Invalid snapshot generation')
        return home(name)/'repositories'/repo['id']/'snapshots'/generation
    return None

def raw_bundle(folder):
    bundle={key:read(folder/(key+'.json')) for key in NAMES} if folder else {key:None for key in NAMES}
    # Session tracking is outside scope; omit legacy fields at the shared read
    # boundary without rewriting the user's existing snapshot files.
    for worktree in (bundle.get('status') or {}).get('worktrees',[]):
        worktree.pop('sessions',None);worktree.pop('session_count',None)
    return bundle
def empty_map():return {'repo':'','commit':'','screens':[],'api_functions':[],'backend_routes':[],'backend_routes_without_screen':[],'unresolved_calls':[],'models':{},'file_screens':{}}
def analysis_results(raw,branch):
    selected=branch_bundle(raw,branch)
    current=raw.get(branch) or {}
    import mapcore
    def metadata(value,worded=False):
        if not value or value.get('source')!='ai':return None
        stamp={key:value.get(key) for key in ('generated_at','source','provider','commit','branch','language')}
        return {'version':digest(stamp),
                'commit':value.get('commit'),'generated_at':value.get('generated_at'),'language':value.get('language'),'configuration':value.get('configuration'),
                'stale':bool(value.get('stale') or worded and (value.get('wording')!=mapcore.WORDING or value.get('steps_wording',1)!=mapcore.STEPS_WORDING) or (current.get('analysis') or {}).get('stale') or
                             value.get('commit') and current.get('commit') and not same(value['commit'],current['commit']))}
    return {'analysis':metadata((raw.get(branch) or {}).get('analysis')),
            'groups':metadata(selected.get('groups')),
            'system':({**metadata(selected['system.ai']),'proposal':True} if (selected.get('system.ai') or {}).get('source')=='ai' else metadata(selected.get('system'))),
            'steps':{key:metadata(value,True) for key,value in (selected.get('flows') or {}).get('routes',{}).items()},
            'jobs':{key:metadata(value,True) for key,value in (selected.get('jobs') or {}).get('nodes',{}).items()}}
def analysis_scope(snapshot,layout):
    """Describe what was established; successful collection does not prove completeness."""
    if not snapshot:return None
    analysis=snapshot.get('analysis') or {};ai=analysis.get('source')=='ai'
    result={'source':'ai' if ai else 'basic','unknown':list(analysis.get('unknown',[]))}
    for area,key in (('frontend','screens'),('backend','backend_routes')):
        if area in layout and layout[area] is None:status='disabled'
        # AI analysis that kept deterministic collector items is reported as mixed, never as wholly AI-analyzed.
        elif ai:status=('mixed' if any(x.get('source')=='basic' for x in snapshot[key]) else 'ai') if snapshot.get(key) else 'not_established'
        elif (snapshot.get('coverage') or {}).get(area) is False:status='needs_analysis'
        elif snapshot.get(key):status='basic'
        elif (snapshot.get('coverage') or {}).get(area) is True:status='needs_analysis'
        else:status='unknown'
        result[area]=status
    return result
def qfile(rid,value):return rid+'/'+value if value else value
def qscreen(rid,value):
    if not value:return value
    return '/m/@'+rid+(value[2:] or '/') if value=='/m' or value.startswith('/m/') else '/@'+rid+(value if value.startswith('/') else '/'+value)

def local_screen(rid,value):
    """A full-map screen path (/@rid/x, /m/@rid/x) of this code as the code's own path; other values unchanged."""
    for head,base in (('/m/@'+rid,'/m'),('/@'+rid,'')):
        if value==head or value.startswith(head+'/'):return base+(value[len(head):] or ('' if base else '/'))
    return value

def qualify_map(source,repo,table_ids):
    m=copy.deepcopy(source or empty_map());rid=repo['id'];m['repository']=rid
    file=lambda value:qfile(rid,value)
    screen=lambda value:qscreen(rid,value)
    for s in m['screens']:
        s.update(repository=rid,source_path=s['path'],source_file=s.get('file'))
        s['path']=screen(s['path']);s['file']=file(s.get('file'))
        for ev in [*(s.get('evidence') or []),*(s.get('dependencies') or [])]:
            if isinstance(ev,dict):ev['file']=file(ev.get('file'))
        if s.get('dependency_files'):s['dependency_files']=[file(f) for f in s['dependency_files']]
        for ref in s.get('api_functions',[]):
            ref['file']=file(ref['file']);ref['via']=file(ref.get('via'))
        for a in s.get('actions',[]):
            a['file']=file(a.get('file'));a['via']=file(a.get('via'))
            for t in a.get('targets',[]):
                if t.get('to'):t['to']=screen(t['to'])
    for f in m['api_functions']:
        f.update(repository=rid,source_file=f['file']);f['file']=file(f['file'])
        for call in f.get('calls',[]):
            if call.get('file'):call['file']=file(call['file'])
            for b in call.get('backend',[]):b['file']=file(b['file'])
    for r in m['backend_routes']:
        r.update(repository=rid,source_file=r['file']);r['file']=file(r['file'])
        r['services']=[file(x) for x in r.get('services',[])]
        for ev in [e for k in ('evidence','table_evidence','service_evidence','external_evidence','dependencies') for e in r.get(k) or []]:
            if isinstance(ev,dict):ev['file']=file(ev.get('file'))
        if r.get('flow'):
            r['flow']['file']=file(r['flow'].get('file'))
            for step in r['flow'].get('steps',[]):
                step['file']=file(step.get('file'))
                if isinstance(step.get('screen'),str):step['screen']=screen(step['screen'])
        r['tests']=[file(x) for x in r.get('tests',[])]
        r['source_tables']=r.get('tables',[])
        r['tables']=[table_ids.get((rid,t),rid+'::'+t) for t in r.get('tables',[])]
    m['backend_routes_without_screen']=[copy.deepcopy(next((r for r in m['backend_routes'] if r['source_file']==o['file'] and r['line']==o['line']),o)) for o in m.get('backend_routes_without_screen',[])]
    for u in m.get('unresolved_calls',[]):u['api_function']=file(u['api_function']);u['repository']=rid
    m['models']={file(k):table_ids.get((rid,v),rid+'::'+v) for k,v in m.get('models',{}).items()}
    m['file_screens']={file(k):[screen(p) for p in v] for k,v in m.get('file_screens',{}).items()}
    return m

DETAILS=('groups','flows','system','system.ai','jobs')

def branch_bundle(raw,branch):
    """Select task results stored with a branch map; otherwise the repository's shared files."""
    outputs=(raw.get(branch) or {}).get('task_outputs',{})
    return {**raw,**{key:outputs.get(key,raw.get(key)) for key in DETAILS}}

def _configured_connections(repositories, raws, role, selected, state):
    """Join only fixed request paths and complete, explicitly configured destination maps."""
    if not any(r['id'] in selected and r.get('api_targets') for r in repositories):
        return []
    import structure_index
    maps = {}
    for repo in repositories:
        rid = repo['id']
        snapshot = raws[rid].get(role) or {}
        index = snapshot.get('structure_index') or {}
        pin = index.get('commit') or ''
        observed = (snapshot.get('inventory') or {}).get('commit') or snapshot.get('commit')
        if (index.get('version') != structure_index.VERSION or not re.fullmatch(r'(?:[a-f0-9]{40}|[a-f0-9]{64})', pin)
                or observed != pin
                or state.get(rid, {}).get('fingerprint',fingerprint(repo)) != fingerprint(repo)):
            continue
        graph = index.get('service_flow') or {}
        routes = graph.get('registered_routes', [])
        coverage = index.get('coverage') or {}
        # HTML is read only for the requests it sends, so a skipped HTML file never hides a registered route.
        # ponytail: a partly parsed script (coverage partial_files) may hide a route; block on it if a wrong match shows up.
        script_skips = sum(v['candidate_files'] - v['indexed_files'] for k,v in (coverage.get('languages') or {}).items() if k != 'html')
        if (script_skips or coverage.get('skipped_files') is None or coverage.get('unavailable_languages')
                or (graph.get('coverage') or {}).get('routes') != len(routes)):
            continue
        maps[rid] = (pin, graph, repo.get('layout') or {})

    def inside(path, layout, role):
        return role not in layout or layout[role] is not None and path.startswith(layout[role].rstrip('/') + '/')

    def matches(route, method, path):
        if route['method'] != method:
            return False
        segments = route['path'].split('/')
        request = path.split('/')
        return len(segments) == len(request) and all(
            a == b or bool(b) and (route.get('express_parameters') and a.startswith(':')
                                   or route.get('fastapi_parameters') and a.startswith('{'))
            for a,b in zip(segments, request))

    def shape(path):
        return [s.startswith((':','{')) for s in path.split('/')]

    connections = []
    for repo in repositories:
        source = repo['id']
        targets = repo.get('api_targets', [])
        if source not in selected or source not in maps or not targets or any(t not in maps for t in targets):
            continue
        pin, graph, layout = maps[source]
        for request in graph.get('literal_requests', []):
            method, path, client = request['method'], request['path'], request['client']
            if not inside(client['file'],layout,'frontend') or any(matches(r,method,path) for r in graph['registered_routes']):
                continue
            hits = [(dest,route) for dest in targets for route in maps[dest][1]['registered_routes']
                    if matches(route,method,path)]
            if len(hits) != 1:
                continue
            dest, route = hits[0]
            server = route['server']
            # A request path template joins only a route whose parameters sit in exactly its value segments.
            exact = route['path'] == path and not route.get('express_parameters') and not route.get('fastapi_parameters')
            if (not exact and not (request.get('basis') == 'path_template' and shape(route['path']) == shape(path))
                    or route.get('basis') or not inside(server['file'],maps[dest][2],'backend')):
                continue
            connections.append({'method':method,'path':path,'basis':'configured',
                                'client':{**client,'repository':source,'commit':pin},
                                'server':{**server,'repository':dest,'commit':maps[dest][0]}})
            if len(connections) == 256:
                return connections
    return connections


def _compose(name, conf, state, raws, repository='', branch='dev', maps=None):
    """maps, when given, keeps the four role maps by role: they do not depend on branch, so a second call reuses them."""
    maps={} if maps is None else maps
    result_metadata={rid:{role:analysis_results(raw,role) for role in ('dev','main')} for rid,raw in raws.items()}
    raws={rid:branch_bundle(raw,branch) for rid,raw in raws.items()}
    selected=[r for r in conf['repositories'] if not repository or r['id']==repository]
    if repository and not selected:raise ValueError('Unknown repository')
    ids={r['id'] for r in selected};allids={r['id'] for r in conf['repositories']}
    metadata=[];tables={}
    for store in conf.get('shared_data',[]):
        for member in store['members']:tables[(member['repository'],member['table'])]='shared::'+store['id']
    for repo in conf['repositories']:
        st=state.get(repo['id'],{});raw=raws[repo['id']]
        interrupted = st.get('in_progress') and not collection_running(name)
        if interrupted:st={**st,'error':'Previous collection was interrupted; last successful snapshot retained','in_progress':False}
        metadata.append({**repo,**st,'configured_path':repo['path'],'path':(raw.get('dev') or raw.get('main') or {}).get('repo',repo['path']),'collected':bool(raw.get('dev') or raw.get('main')),
            'results':result_metadata[repo['id']],
            'github_collection':((raw.get('status') or {}).get('collection') or {}).get('github'),
            'analysis':{role:(raw.get(role) or {}).get('analysis') for role in ('dev','main')},
            'analysis_scope':{role:analysis_scope(raw.get(role),repo['layout']) for role in ('dev','main')},
            'config_changed':bool(st.get('fingerprint') and st['fingerprint']!=fingerprint(repo)),
            'tables':sorted({v for role in ('dev','main') for v in ((raw.get(role) or {}).get('models') or {}).values()} | {t for role in ('dev','main') for route in (raw.get(role) or {}).get('backend_routes',[]) for t in route.get('tables',[])}),
            'commits':{role:(raw.get(role) or {}).get('commit') for role in ('dev','main')}})
    bundle={'project':{'name':name,'repositories':metadata,'selected':repository,'shared_data':conf.get('shared_data',[])},
        'status':{k:[] for k in STATUS_LISTS},'groups':{'names':{},'request_names':{},'groups':[]},
        'flows':{'routes':{}},'system':{'nodes':[],'links':[],'externals':[],'others':[],'unknown':[],'written':'','checked':''},
        'jobs':{'nodes':{}},'changes':{'last_refresh':'','entries':[]}}
    for role in ('dev','main','dev.prev','main.prev'):
        if role in maps:bundle[role]=maps[role];continue
        result=empty_map();result['repositories']=metadata;result['multi_repo']=True;result['connection_candidates']=[]
        result['cross_repository_connections'] = _configured_connections(conf['repositories'],raws,role,ids,state)
        qualified={r['id']:qualify_map(raws[r['id']].get(role) or (raws[r['id']].get(role.removesuffix('.prev')) if role.endswith('.prev') else None),r,tables) for r in conf['repositories']}
        for repo in conf['repositories']:
            rid=repo['id'];source=qualified[rid]
            if rid in ids:
                if source.get('structure_index'):
                    result.setdefault('structure_indexes', []).append({'repository': rid, **source['structure_index']})
                if source.get('inventory'):
                    result.setdefault('inventories', []).append({'repository': rid, **source['inventory']})
                for k in ('screens','api_functions','unresolved_calls'):result[k]+=source.get(k,[])
                result['file_screens'].update(source['file_screens'])
            # Keep target routes available while filtering source screens.
            result['backend_routes']+=source['backend_routes'];result['models'].update(source['models'])
        route_index={}
        for r in result['backend_routes']:
            if r.get('mounted'):route_index.setdefault((r['method'],r['path']),[]).append(r)
        for fn in result['api_functions']:
            owner=next(r for r in conf['repositories'] if r['id']==fn['repository'])
            for call in fn.get('calls',[]):
                if call.get('backend') or not call.get('path'):continue
                hits=[r for r in route_index.get((call['method'],call['path']),[]) if r['repository']!=fn['repository']]
                allowed=[r for r in hits if r['repository'] in owner['api_targets']]
                if len(allowed)==1:
                    hit=allowed[0];call['backend']=[{'file':hit['file'],'line':hit['line'],'function':hit['function']}]
                    call['connection_basis']='configured';call['target_repository']=hit['repository']
                    # PR impact needs the frontend screen set for the target files too.
                    for screen in result['screens']:
                        if any(x['file']==fn['file'] and x['name']==fn['name'] for x in screen.get('api_functions',[])):
                            for f in [hit['file'],*hit.get('services',[])]:
                                result['file_screens'].setdefault(f,[])
                                if screen['path'] not in result['file_screens'][f]:result['file_screens'][f].append(screen['path'])
                elif hits:
                    result['connection_candidates'].append({'repository':fn['repository'],'file':fn['file'],'function':fn['name'],
                        'method':call['method'],'path':call['path'],'targets':[{'repository':r['repository'],'file':r['file'],'line':r['line']} for r in hits]})
        used={(b['file'],b['line']) for f in result['api_functions'] for c in f['calls'] for b in c.get('backend',[])}
        result['backend_routes_without_screen']=[r for r in result['backend_routes'] if r.get('mounted') and (r['file'],r['line']) not in used and r['repository'] in ids]
        result['unresolved_calls']=[u for u in result['unresolved_calls'] if any(f['file']+':'+f['name']==u['api_function'] and any(not c.get('backend') and c.get('path')==u.get('path') for c in f['calls']) for f in result['api_functions'])]
        result['available']=any(raws[rid].get(role) for rid in ids)
        result['commit']=hashlib.sha256(json.dumps({rid:(raws[rid].get(role) or {}).get('commit') for rid in sorted(allids)},sort_keys=True).encode()).hexdigest()[:12]
        result['ref']=role;bundle[role]=maps[role]=result
    active=bundle['dev'] if bundle['dev']['available'] else bundle['main'];active_paths={s['path'] for s in active['screens']}
    for repo in conf['repositories']:
        rid=repo['id'];raw=raws[rid];file=lambda x:qfile(rid,x);screen=lambda x:qscreen(rid,x)
        # The repository prefix only tells repositories apart, so the one shown code and a one-repository project keep plain names.
        tag=(lambda text,name=repo['name']:'['+name+'] '+text) if len(conf['repositories'])>1 and ids!={rid} else (lambda text:text)
        related_issues={}
        for pr in [*(raw.get('status') or {}).get('open_prs',[]),*(raw.get('status') or {}).get('merged_prs',[])]:
            affected={p for f in pr.get('files',[]) for p in active['file_screens'].get(file(f),[])}
            for number in {i['number'] for i in pr.get('issues',[])} | set(pr.get('refs',[])):
                if number!=pr['number']:related_issues.setdefault(number,set()).update(affected)
        for k in STATUS_LISTS:
            for item in (raw.get('status') or {}).get(k,[]):
                x=copy.deepcopy(item);x['repository']=rid
                if 'title' in x:x['title']=tag(x['title'])
                if 'files' in x:x['files']=[file(f) for f in x['files']]
                # Recompute cross-repository file impact from the composed map.
                x['screens']=sorted(set([screen(p) for p in x.get('screens',[])]+[p for f in [*x.get('files',[]),*[file(f) for f in x.get('uncommitted',[])]] for p in active['file_screens'].get(f,[])]))
                if k=='issues' and x.get('via')=='pr':
                    x['screens']=sorted(set(x['screens']) | related_issues.get(x['number'],set()))
                if rid in ids or any(p in active_paths for p in x['screens']):bundle['status'][k].append(x)
        g=raw.get('groups') or {}
        bundle['groups']['names'].update({screen(k):v for k,v in g.get('names',{}).items()})
        bundle['groups']['request_names'].update({file(k):v for k,v in g.get('request_names',{}).items()})
        if rid in ids:bundle['groups']['groups'] += [{**g,'name':tag(g['name']),'screens':[screen(p) for p in g['screens']]} for g in (raw.get('groups') or {}).get('groups',[])]
        for key,value in (raw.get('flows') or {}).get('routes',{}).items():
            flow=copy.deepcopy(value)
            if flow.get('file'):flow['file']=file(flow['file'])
            for step in flow.get('steps',[]):
                if step.get('file'):step['file']=file(step['file'])
                if isinstance(step.get('screen'),str):step['screen']=screen(step['screen'])
            bundle['flows']['routes'][file(key)]=flow
        sy=copy.deepcopy(raw.get('system') or {});prefix=rid+'::'
        def evidence(obj):
            if isinstance(obj,dict):
                if 'file' in obj and ('line' in obj or 'quote' in obj):obj['file']=file(obj['file']);obj['repository']=rid
                for value in obj.values():evidence(value)
            elif isinstance(obj,list):
                for value in obj:evidence(value)
        evidence(sy)
        nodes=sy.get('nodes',[])
        if not nodes:
            nodes=[{'id':'repository','name':repo['name'],'kind':'repository','origin':'repo','origin_text':repo['path'],
                'what':'Repository · '+str(len((raw.get('dev') or {}).get('screens',[])))+' screens',
                'code':[],'uses':[],'ev':[],'unknown':[]}]
        for n in nodes:
            x=copy.deepcopy(n);x.update(id=prefix+n['id'],repository=rid,name=tag(n['name']))
            x['code']=[file(v) for v in n.get('code',[])];x['uses']=[prefix+v for v in n.get('uses',[])]
            x['tables']=[tables.get((rid,t),rid+'::'+t) for t in n.get('tables',[])]
            for c in x.get('copies',[]):
                for f in c.get('files',[]):f['path']=file(f['path'])
            bundle['system']['nodes'].append(x)
        bundle['system']['others'] += sy.get('others',[])
        bundle['system']['links'] += [{**l,'from':prefix+l['from'],'to':prefix+l['to']} for l in sy.get('links',[])]
        bundle['system']['externals'] += [{**e,'id':prefix+e['id']} for e in sy.get('externals',[])]
        bundle['system']['unknown'] += sy.get('unknown',[])
        for nid,value in (raw.get('jobs') or {}).get('nodes',{}).items():
            x=copy.deepcopy(value);evidence(x)
            for j in x.get('jobs',[]):
                for r in j.get('routes',[]):r['key']=file(r['key'])
            bundle['jobs']['nodes'][prefix+nid]=x
        if rid in ids:
            ch=raw.get('changes') or {}
            bundle['changes']['last_refresh']=max(bundle['changes']['last_refresh'],ch.get('last_refresh',''))
            if ch.get('last_result'):
                bundle['changes'].setdefault('last_results',[]).append({**copy.deepcopy(ch['last_result']),'repository':rid})
            for entry in ch.get('entries',[]):
                e=copy.deepcopy(entry);e['repository']=rid
                for delta in e.get('branches',{}).values():
                    for key in ('screens_added','screens_removed'):
                        for v in delta.get(key,[]):v['path']=screen(v['path']);v['name']=tag(v['name'])
                    for key in ('requests_added','requests_removed'):
                        for v in delta.get(key,[]):v['screen']=screen(v['screen'])
                    for key in ('flows_added','flows_removed'):
                        for v in delta.get(key,[]):v['from']=screen(v['from']);v['to']=screen(v['to'])
                for pr in e.get('prs',[]):pr['repository']=rid;pr['title']=tag(pr['title']);pr['screens']=[screen(p) for p in pr.get('screens',[])]
                bundle['changes']['entries'].append(e)
    # A request whose fixed path matches one configured destination route joins the programs holding the two lines;
    # other configured destinations are drawn as settings, not claimed as code-proven.
    def holder(rid,path):
        own=[n for n in bundle['system']['nodes'] if n['repository']==rid]
        fits=[(len(c),n) for n in own for c in n.get('code',[]) if c==rid+'/.' or path.startswith(c+'/')]
        return max(fits,key=lambda x:x[0])[1] if fits else own[0] if own else None
    proven={}
    for c in active['cross_repository_connections']:
        if copy_folder(c['client']['file']):continue
        a,b=holder(c['client']['repository'],qfile(c['client']['repository'],c['client']['file'])),holder(c['server']['repository'],qfile(c['server']['repository'],c['server']['file']))
        if a and b:
            row=proven.setdefault((a['id'],b['id']),[])
            if len(row)<3:row.append({'file':qfile(c['client']['repository'],c['client']['file']),'line':c['client']['line'],'quote':c['method']+' '+c['path'],'origin':'local_link','repository':c['client']['repository']})
    # A line backed only by lines inside a release copy of the code (a releases/dist/build/vendor/snapshot folder) is not
    # how the program connects; a line from a program holding screen requests to one holding server routes is backed by
    # those requests only, never by an import (a frontend entry importing a component does not call the server).
    ai_links=[]
    requested={}
    for f in active['api_functions']:
        for c in f.get('calls',[]):
            for target in c.get('backend') or []:
                a,b=holder(f['repository'],f['file']),holder(c.get('target_repository') or f['repository'],target['file'])
                if a and b and a['id']!=b['id'] and a['repository']==b['repository']:
                    row=requested.setdefault((a['id'],b['id']),[])
                    if len(row)<3 and not copy_folder(f['file']):row.append({'file':f['file'],'line':c.get('line') or f['line'],'quote':c['method']+' '+c['path'],'origin':'local_link','repository':f['repository']})
    servers={h['id'] for r in active['backend_routes'] if (h:=holder(r['repository'],r['file']))}
    callers={a for a,_ in requested}
    for l in bundle['system']['links']:
        if l['from'] in callers and l['to'] in servers:
            if not requested.get((l['from'],l['to'])):continue
            l=dict(l,ev=requested.pop((l['from'],l['to'])))
        elif l.get('ev'):
            ev=[e for e in l['ev'] if not copy_folder(e.get('file',''))]
            if not ev:continue
            l=dict(l,ev=ev)
        ai_links.append(l)
    ai_links+=[{'from':a,'to':b,'label':'Screen requests matched','style':'solid','sure':True,'ev':ev} for (a,b),ev in requested.items() if ev]
    bundle['system']['links']=ai_links
    bundle['system']['links']+=[{'from':a,'to':b,'label':'Requests matched across codes','style':'solid','sure':True,'ev':ev} for (a,b),ev in proven.items()]
    kept,alias=__import__('analysis_label').merge_externals(bundle['system']['externals'])
    bundle['system']['externals']=kept
    for n in bundle['system']['nodes']:n['uses']=list(dict.fromkeys(alias.get(u,u) for u in n.get('uses',[]) if alias.get(u,u)))
    joined={(n['repository'],m['repository']) for a,b in proven for n in bundle['system']['nodes'] if n['id']==a for m in bundle['system']['nodes'] if m['id']==b}
    for repo in conf['repositories']:
        for target in repo['api_targets']:
            source_node=next((n for n in bundle['system']['nodes'] if n['repository']==repo['id']),None)
            target_node=next((n for n in bundle['system']['nodes'] if n['repository']==target),None)
            if source_node and target_node and (repo['id'],target) not in joined:bundle['system']['links'].append({'from':source_node['id'],'to':target_node['id'],'label':'Configured API destination','sure':'doc','ev':[]})
    if repository:
        selected_nodes={n['id'] for n in bundle['system']['nodes'] if n['repository']==repository}
        related=set(selected_nodes)
        for link in bundle['system']['links']:
            if link['from'] in selected_nodes or link['to'] in selected_nodes:related.update((link['from'],link['to']))
        bundle['system']['nodes']=[n for n in bundle['system']['nodes'] if n['id'] in related]
        bundle['system']['links']=[l for l in bundle['system']['links'] if l['from'] in related and l['to'] in related]
        used={e for n in bundle['system']['nodes'] for e in n.get('uses',[])}
        bundle['system']['externals']=[e for e in bundle['system']['externals'] if e['id'] in used]
    for role in ('dev','main','dev.prev','main.prev'):
        if not bundle[role]['available']:bundle[role]=None
    bundle['changes']['entries'].sort(key=lambda e:e['at'],reverse=True)
    return bundle

RELEASE_COPIES={'release','releases','dist','build','vendor','snapshot','snapshots'}
def copy_folder(path):
    """Whether a file sits in a release copy of the code: a folder named release(s), dist, build, vendor or snapshot(s)."""
    return any(part.lower() in RELEASE_COPIES for part in str(path).split('/')[:-1])

def collection_running(name):
    path=home(name)/'.project.lock'
    if not path.exists():return False
    with path.open('r') as stream:
        try:fcntl.flock(stream,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:return True
        fcntl.flock(stream,fcntl.LOCK_UN);return False

def read_bundle(name, repository='', branch='dev', briefings=True):
    conf=config(name)
    if not conf:
        # A folder without project.json: a collection stage or code not connected yet.
        if repository:raise ValueError('Unknown repository')
        raw=raw_bundle(home(name));result=branch_bundle(raw,branch)
        result['project']={'name':name,'repositories':[],'selected':'',
                           'results':{role:analysis_results(raw,role) for role in ('dev','main')},
                           'analysis_scope':{role:analysis_scope(raw.get(role),{}) for role in ('dev','main')}}
        result['branch_details']={role:{key:branch_bundle(raw,role).get(key) for key in DETAILS} for role in ('dev','main')}
        if briefings:result['briefings']=__import__('briefing').project_views(name,repository)
        return result
    state=states(name)
    raws={r['id']:raw_bundle(repository_folder(name,r,state)) for r in conf['repositories']}
    branch=branch if any(raw.get(branch) for raw in raws.values()) else 'main'
    maps={};result=_compose(name,conf,state,raws,repository,branch,maps)
    result['branch_details']={}
    for role in ('dev','main'):
        detail=result if role==branch else _compose(name,conf,state,raws,repository,role,maps)
        result['branch_details'][role]={key:detail.get(key) for key in DETAILS}
    if briefings:result['briefings']=__import__('briefing').project_views(name,repository,(conf,state,raws))
    return result

def child_environment(root,repo,refresh=False,keep_changes=False):
    import mapcore
    env=dict(refresh_environment(repo) if refresh else github_environment(repo),WHERE_WERE_WE_KEEP_CHANGES='1' if keep_changes else '',WHERE_WERE_WE_MANAGED_CODE='1' if repo.get('managed') else '',WHERE_WERE_WE_ROOT=str(root),WHERE_WERE_WE_REFS=json.dumps(repo['refs']),WHERE_WERE_WE_LAYOUT=json.dumps(repo['layout']),WHERE_WERE_WE_SETTINGS=mapcore.settings_path(),WHERE_WERE_WE_COLLECTION_STAGE='1',WHERE_WERE_WE_LANG_RULES=str(__import__('lang_rules').folder()))
    return env

def _transaction(name,repo,command, reset=False, keep_changes=False):
    import mapcore
    state=states(name);previous=repository_folder(name,repo,state)
    with tempfile.TemporaryDirectory(prefix='.collect-',dir=home(name)) as temp:
        childroot=Path(temp);stage=childroot/repo['id'];stage.mkdir()
        if previous:
            for key in NAMES:
                path=previous/(key+'.json')
                if path.exists():shutil.copyfile(path,stage/path.name)
        if reset:
            for key in ('dev','main','dev.prev','main.prev','status','changes'):
                (stage/(key+'.json')).unlink(missing_ok=True)
        result=subprocess.run(mapcore.python_command(Path(__file__).with_name(command[0]),repo['id'],*command[1:]),
            env=child_environment(childroot,repo,refresh=command[0]=='refresh.py',keep_changes=keep_changes),capture_output=True,text=True,timeout=1800)
        if result.returncode:raise ValueError(failure_text(result.stderr or result.stdout) or 'Collection failed')
        _publish(name,repo['id'],raw_bundle(stage),{'fingerprint':fingerprint(repo)} if command[0]=='refresh.py' else {},collection=command[0]=='refresh.py')
        return result.stdout

def refresh_project(name, repository='', since='7', keep_changes=False):
    """keep_changes: a refresh an analysis makes for itself; changes.json (last_refresh, the change entries) stays as the user's last refresh left it."""
    with locked(name):
        conf=config(name)
        if not conf:raise ValueError('Configure a project first')
        repos=[r for r in conf['repositories'] if not repository or r['id']==repository]
        if not repos:raise ValueError('Unknown repository')
        messages=[]
        for repo in repos:
            old=states(name).get(repo['id'],{})
            state=states(name);state[repo['id']]={**old,'last_attempt':now(),'in_progress':True};atomic(home(name)/'repository-state.json',state)
            try:
                if repo.get('managed'):
                    import connections
                    connections.ensure(name,repo)
                remember_github(name,repo)
                _transaction(name,repo,['refresh.py',repo['path'],since],reset=old.get('fingerprint')!=fingerprint(repo),keep_changes=keep_changes)
                messages.append(repo['id']+': refreshed')
            except Exception as error:
                _failed(name,repo['id'],str(error));messages.append(repo['id']+': FAILED: '+failure_text(error))
        return '\n'.join(messages)

def selected_repository(name,rid=''):
    conf=config(name)
    if not conf:return None
    repos=conf['repositories']
    if not rid and len(repos)==1:return repos[0]
    hit=next((r for r in repos if r['id']==rid),None)
    if not hit:raise ValueError('Choose a repository: '+', '.join(r['id'] for r in repos))
    return hit

ACTION_TASKS={'group.py':'groups','system.py':'system','jobs.py':'jobs','steps.py':'steps'}  # terminal scripts → AI task; ai_extract.py is the map analysis
def action(name,rid,script,args=()):
    with locked(name):
        repo=selected_repository(name,rid)
        if not repo:raise ValueError('Configure a project first')
        if states(name).get(repo['id'],{}).get('fingerprint')!=fingerprint(repo):raise ValueError('Refresh this repository after configuration changes before running AI actions')
    import ai_extract
    arguments=[name,*args,'--repository',repo['id']]
    if script=='ai_extract.py':result=ai_extract.analysis_cli(arguments)
    else:
        task=ACTION_TASKS.get(script)
        if not task:raise ValueError('Unknown action')
        result=ai_extract.task_cli(task,arguments,emit=False)
    return json.dumps(result,ensure_ascii=False)

def mutate_tests(name,rid,callback):
    with locked(name):
        repo=selected_repository(name,rid)
        if not repo:raise ValueError('Configure a project first')
        state=states(name).get(repo['id'],{})
        if state.get('fingerprint') and state['fingerprint']!=fingerprint(repo):raise ValueError('Refresh this repository after configuration changes before editing test rules')
        raw=raw_bundle(repository_folder(name,repo,states(name)))
        if not (raw.get("dev") or raw.get("main")):raise ValueError("Refresh this repository first")
        result=callback(raw,repo)
        _publish(name,repo['id'],raw,{},collection=False)
        return result

def record_test(name,rid,route,file,line,quote):
    def update(raw,repo):
        method,_,path=route.partition(' ');m=raw.get('dev') or raw.get('main')
        hits=[r for r in m['backend_routes'] if r['method']==method.upper() and r['path']==path.strip()]
        if len(hits)!=1:raise ValueError('Choose a unique request in this repository')
        source_file=file[len(repo['id'])+1:] if file.startswith(repo['id']+'/') else file
        result=subprocess.run(['git','-C',repo['path'],'show',m['commit']+':'+source_file],capture_output=True,text=True,check=True)
        if line<1 or not __import__('mapcore').quote_near(result.stdout.splitlines(),line,quote):raise ValueError('Test evidence does not match this repository snapshot')
        value=raw.get('tests') or {};entry={'route':__import__('ai_extract').handler(hits[0]),'file':source_file,'line':line,'quote':quote}
        if entry not in value.setdefault('records',[]):value['records'].append(entry)
        raw['tests']=value
        return 'Saved verified test evidence for '+repo['id']
    return mutate_tests(name,rid,update)

def file_structure(name, repository, branch, commit, file):
    return selected_structure(name,repository,branch,commit,only_file=file)


def _directory_cache(name, repo, repository, branch, commit, directory, page):
    import analysis_run
    import structure_index
    from importlib import metadata
    # Recompute the effective exclusion policy from names only. At the same Git
    # commit the set of denied blob aliases is determined by these exact paths.
    paths = subprocess.check_output(['git','-C',repo['path'],'ls-tree','-rz','--name-only','--full-tree',commit],
                                    env={**os.environ,'GIT_NO_LAZY_FETCH':'1'})
    denied = hashlib.sha256()
    for path in paths.split(b'\0'):
        if path and analysis_run._secret(os.fsdecode(path)):
            denied.update(path + b'\0')
    versions = []
    for package in ('tree-sitter','tree-sitter-go','tree-sitter-javascript','tree-sitter-typescript'):
        try:versions.append(metadata.version(package))
        except metadata.PackageNotFoundError:versions.append(None)
    limits = [structure_index.MAX_DIRECTORY_FILES, structure_index.MAX_DIRECTORY_BYTES, structure_index.MAX_FILE_BYTES,
              structure_index.MAX_FILES, structure_index.MAX_BYTES, structure_index.MAX_DECLARATIONS, structure_index.MAX_IMPORTS]
    identity = [structure_index.VERSION, limits, sys.version, versions, fingerprint(repo), repository,
                os.path.realpath(repo['path']), branch, commit, directory, denied.hexdigest()]
    folder_key = hashlib.sha256(json.dumps(identity).encode()).hexdigest()
    # Consecutive pages occupy distinct slots; the full key still validates every hit.
    slot = (int(folder_key[:2],16) + page - 1) % 16
    return home(name)/'.directory-cache'/f'{slot:02d}.json', f'{folder_key}:{page}'


def _directory_progress(cache_path, key, current):
    prefix = key.split(':', 1)[0]
    first_slot = int(prefix[:2],16)
    total = current['pagination']['total_pages']
    pages = {}
    for slot in range(min(total,16)):
        path = cache_path.with_name(f'{(first_slot + slot) % 16:02d}.json')
        try:
            with path.open() as stream:
                # Atomic writes put the key first. Ignore unrelated cached sources
                # without loading their results; keep the same descriptor for both reads.
                if stream.readline(8) != '{\n' or not stream.readline(128).startswith(f' "key": "{prefix}:'):
                    continue
                stream.seek(0)
                entry = json.load(stream)
        except (ValueError,OSError):
            continue
        stored = entry.get('result') if isinstance(entry,dict) else None
        if not isinstance(stored,dict) or stored.get('commit') != current['commit'] or stored.get('directory') != current['directory']:
            continue
        pagination = stored.get('pagination') or {}
        page = pagination.get('page')
        if (type(page) is not int or not 1 <= page <= total or (page-1)%16 != slot
                or entry.get('key') != f'{prefix}:{page}' or pagination.get('total_pages') != total):
            continue
        selected = pagination.get('selected_files')
        indexed = (stored.get('coverage') or {}).get('indexed_files')
        if stored.get('status')=='indexed' and type(indexed) is int and type(selected) is int and 0 <= indexed <= selected:
            pages[page] = (selected,indexed)
    selected = sum(s for s,_ in pages.values())
    indexed = sum(n for _,n in pages.values())
    return {'pages':sorted(pages),'total_pages':total,'selected_files':selected,'indexed_files':indexed,
            'unparsed_files':selected-indexed,'first_missing_page':next((n for n in range(1,total+1) if n not in pages),None)}


def selected_structure(name, repository, branch, commit, **scope):
    import ai_extract
    import structure_index
    repo, raw, _, head = ai_extract.context(name,repository,branch)
    snapshot=raw[branch]
    inventory_pin=(snapshot.get('inventory') or {}).get('commit')
    saved_pin=inventory_pin or (snapshot.get('structure_index') or {}).get('commit')
    if commit != head or saved_pin != commit:
        raise ValueError('Code changed; refresh the map before opening this file')
    cache_path = None
    result = None
    if 'directory' in scope:
        page = scope.get('page',1)
        cache_path, key = _directory_cache(name,repo,repository,branch,commit,scope['directory'],page)
        try:
            cached = read(cache_path)
        except (ValueError, OSError):
            cached = None
        if isinstance(cached,dict) and cached.get('key') == key:
            candidate = cached.get('result')
            if (isinstance(candidate,dict) and candidate.get('commit') == commit
                    and candidate.get('directory') == scope['directory'] and candidate.get('status') == 'indexed'):
                result = candidate
    loaded = result is not None
    if not loaded:
        result=structure_index.build(repo['path'],commit,**scope)
    # A branch can move while a directory's sources are being parsed.
    current_head=ai_extract.git(repo['path'],'rev-parse','--verify',repo['refs'][branch]+'^{commit}').strip()
    if current_head != commit:
        raise ValueError('Code changed; refresh the map before opening this file')
    if cache_path and not loaded and result['status']=='indexed' and not result['coverage'].get('unavailable_languages'):
        entry = {'key':key,'result':result}
        if len(json.dumps(entry,ensure_ascii=False,indent=1).encode()) <= 1024 * 1024:
            try:atomic(cache_path,entry)
            except OSError:pass  # Caching is optional when the local data folder is read-only.
    if cache_path:
        result = {**result,'cache_progress':_directory_progress(cache_path,key,result)}
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command',choices=['read','configuration','configure','refresh','action','github-accounts','github-account','github-logins','file-structure','directory-structure']);parser.add_argument('project',nargs='?',default='')
    parser.add_argument('--repository',default='');parser.add_argument('args',nargs='*')
    args,remaining=parser.parse_known_args()
    if not args.project and args.command!='github-logins':parser.error('the following arguments are required: project')
    if remaining and args.command!='action':parser.error('unrecognized arguments: '+' '.join(remaining))
    if args.command=='action':args.args.extend(remaining)
    if args.command=='read':print(json.dumps(read_bundle(args.project,args.repository),ensure_ascii=False))
    elif args.command=='configuration':
        # Only the saved connection settings, so the repository editor can open when the map itself cannot be read.
        conf=config(args.project)
        if conf is None:raise ValueError('Unknown project')
        print(json.dumps(conf,ensure_ascii=False))
    elif args.command in ('file-structure','directory-structure'):
        directory = args.command == 'directory-structure'
        if len(args.args) not in ((4,5) if directory else (4,)):
            raise ValueError('Expected repository, branch, commit, path and optional directory page')
        scope = {'directory' if directory else 'only_file':args.args[3]}
        if len(args.args)==5:scope['page']=int(args.args[4])
        print(json.dumps(selected_structure(args.project,*args.args[:3],**scope),ensure_ascii=False))
    elif args.command=='configure':print(json.dumps(configure(args.project,json.loads(args.args[0]) if args.args else json.load(sys.stdin)),ensure_ascii=False))
    elif args.command=='refresh':print(refresh_project(args.project,args.repository))
    elif args.command=='github-logins':
        import connections
        print(json.dumps(connections.accounts()))
    elif args.command=='github-accounts':print(json.dumps(github_accounts(args.project,args.repository)))
    elif args.command=='github-account':print(set_github_account(args.project,args.repository,args.args[0]))
    else:
        if not args.args:raise ValueError('Choose an action')
        script=args.args[0]
        if script not in (*ACTION_TASKS,'ai_extract.py'):raise ValueError('Unknown action')
        print(action(args.project,args.repository,script,args.args[1:]))
if __name__=='__main__':
    try:main()
    except Exception as error:print(str(error),file=sys.stderr);sys.exit(1)

"""Source rows, briefing groups and detail calls of an analysis run. Moved verbatim from analysis_run.py.

Names that tests patch on analysis_run (MAX_PROMPT_BYTES, DETAIL_BYTES, MAX_STEPS_CALLS, USE_FILE_BYTES)
are read as analysis_run.<name> at call time, so a value set there still reaches this code."""
import json

import ai_extract
import analysis_run
import briefing
import source_signals
from analysis_run import InvalidClaim, RunError, _ask, _encoded, _pinned_index, _regular_files, _signals, _strict_result, export_source

DETAIL_BYTES = 96 * 1024       # source and evidence text of one detail call
ROUTE_BYTES = 16 * 1024        # source of one route in a steps call
MAX_STEPS_CALLS = 3
CALLER_LINES = 12             # lines on each side of a screen call site in a steps call
USE_LINES = 8                 # lines on each side of a place in the screen's files that uses that call site's function
USE_FILE_BYTES = ROUTE_BYTES  # a use file this small is sent whole, once per call; a route's sources plus MAX_USES such files (64 KB) fit DETAIL_BYTES
USE_FILE_RULE = (f' A use file of at most {USE_FILE_BYTES} bytes is supplied whole, once per call, listing the routes it serves; '
                 'a larger one only lines around each use.')
MAX_JOB_FILES = 8
MAX_BRIEFING_CALLS = 4
BRIEF_BODY_CHARS = 3000        # of each PR or issue body; a quote from the kept prefix is still a quote of the full text
BRIEF_STRUCTURE_CHARS = 8000
REF_RULE=(' Source rows are [ref, line, text]. Cite a line only as {"ref": n} with a supplied ref; never write file, line or quote yourself. '
          'Only the supplied lines were read; record what they do not establish in unknown. Do not request further reads.')
LEFT_OUT={'ko':'최근 PR {sent}건을 설명했다. 더 오래된 PR {left}건은 빠졌다.',
          'en':'The explanation covers {sent} recent PRs. It leaves out {left} older PRs.'}
NOT_READ={'ko':'한 번에 읽을 수 있는 양을 넘어서 이 코드를 읽지 못했다.',
          'en':"This code was too large to read in one pass."}
NOT_ANSWERED={'ko':'AI가 이 코드의 동작 과정을 답하지 않았다.',
              'en':'The AI did not explain what this code does step by step.'}

def _size(value):return len(json.dumps(value,ensure_ascii=False,separators=(',',':')).encode())

def _row_cost(r):return _size([0,r['line'],r['text'].strip()[:200]])+8

def _around(signals,file,limit):
    """Line spans of one file: its signal windows up to limit lines, else its first limit lines."""
    out=[];left=limit
    for a,b in (signals.get(file) or {}).get('windows') or [[1,limit]]:
        if left<=0:break
        b=min(b,a+left-1);out.append((a,b));left-=b-a+1
    return out

def _spans(lines,signals,file,limit,budget):
    """The whole file when its rows fit budget, else its signal windows (_around)."""
    if sum(map(_row_cost,lines.get(file,[])))<=budget:return [(1,10**9)]
    return _around(signals,file,limit)

def _rows(lines,picks,budget,refs):
    """Numbered [ref, line, text] rows of the picked spans of exported files, at most budget bytes; refs gains {ref: pinned line}."""
    out=[];size=0
    for file,spans in picks:
        rows=[]
        for row in lines.get(file,[]):
            text=row['text'].strip()[:200]
            if len(text)<6 or not any(a<=row['line']<=b for a,b in spans):continue
            n=_row_cost(row)
            if size+n>budget:break
            ref=len(refs)+1;refs[ref]={'file':file,'line':row['line'],'quote':text};rows.append([ref,row['line'],text]);size+=n
        if rows:out.append({'file':file,'lines':rows})
    return out

def _cited(value,refs,top=True):
    """The reply with every {ref: n} replaced by the pinned line it names. A quote the model wrote itself is refused."""
    if isinstance(value,list):return [_cited(v,refs,False) for v in value]
    if not isinstance(value,dict):return value
    if top and 'needs' in value:raise InvalidClaim('Further reads are not offered')
    if 'quote' in value:raise InvalidClaim('Cite source lines by their ref only')
    out={k:_cited(v,refs,False) for k,v in value.items() if k!='ref'}
    if 'ref' in value:
        if type(value['ref'])!=int or value['ref'] not in refs:raise InvalidClaim('A reply cited a ref that was not supplied')
        out.update(refs[value['ref']])
    return out

def _ref_schema(schema):
    """The task schema with each evidence object ({file, line, quote}) written as {ref}."""
    if isinstance(schema,list):return [_ref_schema(v) for v in schema]
    if not isinstance(schema,dict):return schema
    if 'quote' in schema:schema={'ref':1,**{k:v for k,v in schema.items() if k not in ('file','line','quote')}}
    return {k:_ref_schema(v) for k,v in schema.items()}

def _briefing_groups(ctx):
    """The PR groups of a briefing (one call each, newest first, at most MAX_BRIEFING_CALLS), the PRs left out, each PR's sources and the shared sources."""
    def text(sid):
        source=ctx['sources'][sid];limit=BRIEF_STRUCTURE_CHARS if source['kind']=='structure' else BRIEF_BODY_CHARS if sid.endswith(':body') else None
        return {'id':sid,'text':source['text'][:limit],**({'truncated':True} if limit and len(source['text'])>limit else {})}
    linked={}
    for pr in ctx['input']['prs']:
        linked[pr['id']]=[pr['title_source'],pr['body_source']]+[s for i in pr['issues'] for s in
            (pr['repository']+':issue:'+briefing.digest(i.get('url') or i.get('number'))[:16]+k for k in (':title',':body')) if s in ctx['sources']]
    claimed={s for ids in linked.values() for s in ids}
    # An issue no supplied PR links explains none of the changes; it is not sent.
    claimed|={sid for sid,source in ctx['sources'].items() if source.get('kind')=='issue'}
    shared=[text(sid) for sid in ctx['sources'] if sid not in claimed]
    # The newest PRs that fit the fixed number of calls are explained; the older rest is named in unknown.
    # The source list sent with each call (its shared rows and each PR's rows) counts toward the budget too.
    listed={s['id']:s for s in ctx['input']['sources']}
    budget=analysis_run.DETAIL_BYTES-_size(shared)-_size([s for i,s in listed.items() if i not in claimed]);groups=[[]];size=0;left=[]
    for pr in sorted(ctx['input']['prs'],key=lambda pr:pr['merged_at'],reverse=True):
        n=_size([text(s) for s in linked[pr['id']]])+_size(pr)+_size([listed[s] for s in linked[pr['id']] if s in listed])
        if left or groups[-1] and size+n>budget and len(groups)==MAX_BRIEFING_CALLS:left.append(pr['id']);continue
        if groups[-1] and size+n>budget:groups.append([]);size=0
        groups[-1].append(pr);size+=n
    return groups,left,linked,claimed,shared,text

def _detail(value,task,request,call,validate):
    """steps, jobs or briefing: locally chosen bounded input, a fixed number of calls (each retried once), local checks,
    then the saved shape the MCP path saves (ai_extract.task_record, briefing.record)."""
    lang=value['lang']
    def answer(packet,check):
        prompt=_encoded(packet)
        if len(prompt.encode())>analysis_run.MAX_PROMPT_BYTES:raise RunError('source_too_large','A detail input could not fit one call')
        why=[];got=_ask(call,prompt,check,why)
        if got is None:raise RunError('invalid_result','No valid answer after one retry: '+why[0][:240]+'; saved results were retained')
        return got
    if task['task']=='briefing':
        ctx=briefing.context(value['project'],task['repository'],value['branch'])
        if ctx['hash']!=request['record_arguments']['input_hash']:raise RunError('pins_changed','Briefing evidence changed; start again')
        groups,left,linked,claimed,shared,text=_briefing_groups(ctx)
        cards=[];unknown=[LEFT_OUT[lang].format(left=len(left),sent=len(ctx['input']['prs'])-len(left))] if left else []
        for i,group in enumerate(groups):
            ids={s for pr in group for s in linked[pr['id']]};part={'input':{**ctx['input'],'prs':group},'sources':ctx['sources']}
            part['input']['sources']=[s for s in ctx['input']['sources'] if s['id'] in ids or s['id'] not in claimed]
            packet={'prompt':request['prompt']+(' This call covers only the PRs in input.prs; cover each of them.' if len(groups)>1 else '')
                    +' A source with truncated:true holds only its first part; quote only supplied text.',
                    'schema':request['schema'],'input':part['input'],'sources':shared+[text(s) for s in dict.fromkeys(s for pr in group for s in linked[pr['id']])]}
            def check(got,part=part):
                validate(got);briefing.normalize(got,part);return got
            got=answer(packet,check)
            for card in got['cards']:cards.append({**card,'id':(f'p{i+1}-'+card['id'])[:48] if len(groups)>1 else card['id']})
            unknown+=[u for u in got.get('unknown',[]) if u not in unknown]
        return {'cards':cards,'unknown':unknown,**({'left_out':left} if left else {})}
    conf,bundle,_,head=ai_extract.context(value['project'],task['repository'],value['branch'])
    repo=conf['path'];raw=bundle[value['branch']];commit=request['commit']
    if head!=commit:raise RunError('pins_changed','Code changed; start again')
    signals=_signals(repo,commit);index=_pinned_index(repo,raw,commit);refs={}
    declared={(item['file'],d['name']):d['line'] for item in index['files'] for d in item['declarations']}
    schema=_ref_schema(request['schema'])
    if task['task']=='steps':
        keys=list(request['input']['routes']);by_key={ai_extract.handler(r):r for r in raw['backend_routes']}
        imports={}
        for edge in index['imports']:imports.setdefault(edge['file'],[]).append(edge['target'])
        picks={}
        for key in keys:
            route={**request['input']['routes'][key],**by_key.get(key,{})}
            start=declared.get((route['file'],route['function']),route.get('line') or 1)
            spans=[(max(1,start-2),start+120),(max(1,(route.get('line') or 1)-5),(route.get('line') or 1)+5)]
            # The screen code that sends the request: lines around each call site, after the route's own lines.
            screen={}
            for c in route.get('callers',[]):
                if c['file']!=route['file']:screen.setdefault(c['file'],[]).append((max(1,c['line']-CALLER_LINES),c['line']+CALLER_LINES))
            for u in route.get('uses',[]):screen.setdefault(u['file'],[]).append((max(1,u['line']-USE_LINES),u['line']+USE_LINES))
            picks[key]=[(route['file'],spans),*screen.items(),*((f,60) for f in dict.fromkeys([*(route.get('services') or []),*imports.get(route['file'],[])]) if f!=route['file'])]
        lines={f['file']:f['lines'] for f in export_source(repo,commit,selected={commit:{f for p in picks.values() for f,_ in p}})[0]['files']}
        # A use file of at most USE_FILE_BYTES goes whole, once per call (what fires the request is often elsewhere in it); a larger one its windows.
        whole={key:[f for f in dict.fromkeys(u['file'] for u in request['input']['routes'][key].get('uses',[]))
                    if sum(map(_row_cost,lines.get(f,[])))<=analysis_run.USE_FILE_BYTES] for key in keys}
        files={f:_rows(lines,[(f,[(1,10**9)])],analysis_run.USE_FILE_BYTES,refs) for f in dict.fromkeys(f for w in whole.values() for f in w)}
        # A small service or imported file goes whole; a large one only its signal windows.
        picks={key:[(f,n) if isinstance(n,list) else (f,_spans(lines,signals,f,n,ROUTE_BYTES//4)) for f,n in p if f not in whole[key]] for key,p in picks.items()}
        sources={key:_rows(lines,picks[key],ROUTE_BYTES,refs) for key in keys}
        calls=[[]];size=0;held=set()
        for key in keys:
            extra=[f for f in whole[key] if f not in held];n=_size(sources[key])+_size([files[f] for f in extra])
            if calls[-1] and size+n>analysis_run.DETAIL_BYTES:
                if len(calls)==analysis_run.MAX_STEPS_CALLS:break
                calls.append([]);size=0;held=set();n=_size(sources[key])+_size([files[f] for f in whole[key]])
            calls[-1].append(key);size+=n;held|=set(whole[key])
        result={'routes':{},'unknown':[]}
        for group in calls:
            part={**request,'input':{'routes':{k:request['input']['routes'][k] for k in group}}}
            shared=dict.fromkeys(f for k in group for f in whole[k])
            packet={'prompt':request['prompt']+USE_FILE_RULE+REF_RULE,'schema':schema,'input':part['input'],
                    'sources':[{'route':k,**s} for k in group for s in sources[k]]+[{'routes':[k for k in group if f in whole[k]],**s} for f in shared for s in files[f]]}
            def check(got,part=part):
                got=_cited(got,refs);validate(got);_strict_result('steps',got,repo,commit,part,raw);return got
            got=answer(packet,check)
            result['routes'].update(got.get('routes',{}))
            result['unknown']+=[u for u in got.get('unknown',[]) if u not in result['unknown']]
        sent={k for g in calls for k in g}
        for key in keys:
            if key not in result['routes']:result['routes'][key]={'steps':[],'unknown':(NOT_ANSWERED if key in sent else NOT_READ)[lang]}
        return result
    code=request['input']['node']['code']
    def within(f):return any(c in ('','.') or f==c.rstrip('/') or f.startswith(c.rstrip('/')+'/') for c in code)
    files=sorted(f for f in _regular_files(repo,commit) if within(f))
    def rank(f):
        classes=(signals.get(f) or {}).get('classes',{})
        return (-classes.get('program',0),-sum(classes.values()),source_signals.kind(f) in ('doc','support'),f)
    chosen=sorted(files,key=rank)[:MAX_JOB_FILES]
    lines={f['file']:f['lines'] for f in export_source(repo,commit,selected={commit:set(chosen)})[0]['files']}
    sources=[s for f in chosen for s in _rows(lines,[(f,_spans(lines,signals,f,160,analysis_run.DETAIL_BYTES//MAX_JOB_FILES))],analysis_run.DETAIL_BYTES//MAX_JOB_FILES,refs)]
    routes=[{'key':ai_extract.handler(r),**{k:r.get(k) for k in ('method','path','file')}} for r in request['input']['routes']][:200]
    packet={'prompt':request['prompt']+REF_RULE,'schema':{**schema,'unknown':[ai_extract.UNKNOWN_SCHEMA]},
            'input':{'node':{k:request['input']['node'].get(k) for k in ('id','name','kind','what','code')},'routes':routes},'sources':sources}
    def check(got):
        got=_cited(got,refs);validate(got);return got
    result=answer(packet,check)
    result['unknown']=result.get('unknown') if isinstance(result.get('unknown'),list) else []
    if len(sources)<len(files):
        note={'ko':f'프로그램 파일 {len(files)}개 중 {len(sources)}개만 읽었다.','en':f'{len(sources)} of {len(files)} files read.'}[lang]
        result['unknown'].append({'text':note,'needs':'read'})
    return result

def _save(task,request,result):
    args={**request['record_arguments'],'result_json':result,'provider':'claude-cli'}
    if task['task']=='briefing': return briefing.record(**args)
    return ai_extract.task_record(**args)

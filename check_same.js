// 화면(ui/index.html)과 mapcore.py 가 같은 지도에서 같은 답을 내는지 맞춰 본다. 규칙이 두 곳에 있어서 갈라지면 여기서 걸린다.
// 사용: node check_same.js <프로젝트> [브랜치=dev]  (WHERE_WERE_WE_ROOT 가 있으면 그 폴더, 파이썬은 PYTHON 이 있으면 그것)
// 두 쪽 모두 project.py read 가 앱에 주는 것과 같은 묶음(read_bundle)을 읽는다.
const fs = require('fs'), { execFileSync } = require('child_process');
const [project, branch = 'dev'] = process.argv.slice(2);
const html = fs.readFileSync(__dirname + '/ui/index.html', 'utf8');
const start = html.indexOf('<script>') + 8, js = html.slice(start, html.indexOf('</script>', start));
// The page's start-up code touches the DOM; these stand-ins accept it without a browser.
const on = { addEventListener() {}, removeEventListener() {} };
const el = () => ({ ...on, innerHTML: '', textContent: '', style: {}, dataset: {}, classList: { add() {}, remove() {}, toggle() {}, contains() { return false; } }, querySelector() { return null; }, querySelectorAll() { return []; }, setAttribute() {}, appendChild() {} });
const els = {}; global.document = { ...on, hidden: true, documentElement: el(), body: el(), getElementById: (id) => els[id] ??= el(), querySelector() { return null; }, querySelectorAll() { return []; }, createElement: el };
global.window = { ...on, __TAURI__: { core: { invoke: async () => [] }, event: { listen: async () => () => {} } } }; global.navigator = {};
global.localStorage = { getItem() { return null; }, setItem() {}, removeItem() {} }; global.matchMedia = () => ({ matches: false, ...on });
const python = process.env.PYTHON || (fs.existsSync(__dirname + '/.venv/bin/python') ? __dirname + '/.venv/bin/python' : 'python3');
const { bundle, py } = JSON.parse(execFileSync(python, ['-B', '-c', `
import json, sys; sys.path.insert(0, ${JSON.stringify(__dirname)}); import mapcore, project
bundle = project.read_bundle(${JSON.stringify(project)}, branch=${JSON.stringify(branch)}, briefings=False)
m = mapcore.Map(${JSON.stringify(project)}, ${JSON.stringify(branch)}, bundle=bundle)
print(json.dumps({"bundle": bundle, "py": {"req": {x["path"]: sorted(r["key"] + "=" + r["name"] for r in m.requests(x["path"])) for x, _ in m.visible()},
                  "flow": sorted(e["from"] + ">" + e["to"] for e in m.edges() if not e["menu"]), "label": {x["path"]: m.label(x["path"]) for x, _ in m.visible()}}}, ensure_ascii=False))`], { maxBuffer: 1 << 28 }).toString());
if (!bundle[branch]) { console.log('no ' + branch + ' map in ' + project); process.exit(2); }
eval(js + `
S.projectInfo = bundle.project; S.maps = { dev: bundle.dev, main: bundle.main }; S.branchDetails = bundle.branch_details; S.branch = branch; S.repository = '';
for (const key of ['groups', 'flows', 'system', 'jobs']) S[key] = bundle[key];
const m = M(); let bad = 0; const say = (w) => { if (++bad <= 10) console.log('다름:', w); };
const jsReq = {}; for (const s of visibleScreens(m)) jsReq[s.path] = requests(m, s.path).map(r => r.key + '=' + reqLabel(r)).sort();
for (const p of new Set([...Object.keys(jsReq), ...Object.keys(py.req)])) if (JSON.stringify(jsReq[p] || null) !== JSON.stringify(py.req[p] || null)) say('요청 ' + p + ' 화면 ' + (jsReq[p] || []).length + ' / mapcore ' + (py.req[p] || []).length);
const jsFlow = edges(m).filter(e => !e.common).map(e => e.from + '>' + e.to).sort(); if (JSON.stringify(jsFlow) !== JSON.stringify(py.flow)) say('흐름 길 화면 ' + jsFlow.length + ' / mapcore ' + py.flow.length);
for (const s of visibleScreens(m)) if (label(m, s.path) !== py.label[s.path]) say('이름 ' + s.path + ': ' + label(m, s.path) + ' / ' + py.label[s.path]);
console.log(bad ? bad + '곳 다름' : 'same: 화면 ' + Object.keys(jsReq).length + ', 요청 ' + Object.values(jsReq).flat().length + ', 흐름 길 ' + jsFlow.length);
process.exitCode = bad ? 1 : 0;
`);

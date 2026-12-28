# where-were-we

[English](README.md) · [한국어](README.ko.md)

Explore your codebase with visual architecture maps, change tracking, and impact analysis. Available as a local desktop app and MCP server for AI agents.

Connect several repositories to one project to explore their screens, server requests, programs and shared data. Your AI agent can read the same map and highlight what you are discussing in the app.

![Explore Lumen Studio from architecture to render cancellation and shared data](docs/images/en/demo.gif)

Screenshots show the real app with fictional **Lumen Studio** data.

## Install

Requires an Apple Silicon Mac and macOS 11 or later.

```sh
brew install --cask ganggangstone/tap/where-were-we
gh auth login
```

[Homebrew](https://brew.sh/) installs the required Git and GitHub CLI. You can also download the app from [Releases](https://github.com/ganggangstone/where-were-we/releases/latest); ZIP installations need Git and GitHub CLI installed separately.

The app does not have Apple Developer ID signing or notarization. If macOS blocks its first launch, follow Apple's [instructions for opening an app from an unidentified developer](https://support.apple.com/guide/mac-help/open-a-mac-app-from-an-unknown-developer-mh40616/mac).

## Get started

1. Open the app. The **Getting started** guide opens on a new install (reopen it from **Menu → Getting started**).
2. **Ask your AI to connect:** copy the one request into the coding AI chat you build the service with (Claude Code, Codex or another MCP-compatible agent). That single request covers the connection, the service's repositories, the first map and the first AI analysis. Your AI asks before it changes its connection settings, and asks you once to confirm the code to save, the first collection and the first analysis. The analysis runs with your AI's own model, so its pricing and usage limits apply; you can decline it and keep the map. You do not copy a second request.
3. In **Connected repositories**, check each repository's location and whether its map is ready. Use **Edit connected repositories** to fix a saved project; use **Connect manually** only to enter a project yourself (**＋** in the toolbar for a further project).
4. **First analysis** is the last step. It is finished only when every repository has a saved AI analysis in the app's language for its current version; a basic map alone is not. When your AI is done, return to the app: it reads the saved results by itself (or click **Check results**) and **View the analysis** opens the analyzed structure. If only part was saved, the step says so and **Ask your AI to finish the analysis** continues it. If your AI needs a new session for its tools, it stops and tells you; what it already saved is kept.
5. A GitHub connection collects its first map when connected. For a local folder, click **Refresh**. Open **Structure** or **What it does** to see the results. Before any analysis, the map shows the connected repositories or top-level folders and the source-backed server routes, commands or modules it can verify at the collected commit. Other projects can still be browsed by tracked folder and file. Click **Analyze** when you want names, groups and the service structure.

A project can connect several repositories. **All repositories** in the selector shows every connected repository on one map; choosing one repository shows only its screens while its configured server links stay. If repositories call each other's servers, choose each one's **Servers this repository uses** in **Add or edit repositories** (or click **Set server connections**). This only links them on the map; matching addresses alone do not link different repositories, and when the app shows candidates you can confirm them with **Link on map**.

GitHub connections follow the remote default branch. Local folders use committed code. Choose other branches or tags under **Branch shown on the map** in **Add or edit repositories** when needed. The two **Map branch** buttons below the toolbar are labelled with the actual branch or tag names. They compare code, not deployment state.

In **Menu → Settings**, select when the change comparison should start. Settings apply to all services; **Save and refresh** applies them right away. With **Since the last refresh**, the next refresh compares changes since this refresh; **Since the selected time** stays fixed until you change it. **Refresh when opening a service** also runs when you switch to another service.

The app starts in Korean. Choose **English** in the **Menu** to save your language preference.

## Use your AI agent

### Analyze from the app

**Analyze** is the one action that maps a repository with AI. Its button states the number of AI calls before you start (**Analyze · N calls**). The local map is calculated first and shown right away; then the AI names the units, groups the screens and draws the service structure from a summary of that map, not from source files. Each answer is saved as it arrives, and pressing **Analyze** again redoes only the parts that are missing or whose code changed. Languages without a built-in reader get one extra call for reading rules.

Explanations of single units are made only when you ask: **AI explanation** on an opened card, **Explain this action step by step** for a screen's requests, **Analyze this program’s jobs** for a program and **Explain changes** in **Changes**. Each states its calls and cites the code lines it used.

**Automatic analysis (beta)** uses the signed-in Claude Code subscription and requires a supported Claude Code CLI. Your Claude usage limits and organization policy apply. Opening the panel and refreshing the map make no AI calls. To use another agent, open **Ask in your AI chat** in the same panel and copy the request.

### Send a request to an MCP agent

Click **Menu → Connect your AI** and copy the instructions into Claude Code, Codex or another MCP-compatible agent. It sets up the connection and adds usage rules to its global instructions, asking before it changes anything.

With the app open, try: **“Show me the upload retry feature in where-were-we.”** Your agent can find and highlight it, and read what you select in the app. Ask it to consult the map before planning or editing to find affected areas and overlapping work.

For a closer look, open **Analyze → Ask in your AI chat**. One request covers the detailed map, architecture and program jobs, screen groups, action steps, and change explanations. Current saved results are reused.

1. Copy the request.
2. Paste it into your coding AI chat and let it analyze the code and save its results.
3. Return to the app when your AI is done: it reads the saved results by itself (**Check results** reads them on demand). After browsing elsewhere, **Analyze** reopens the same request.

Reading saved results preserves **Changes** and its comparison baseline. Your connected AI runs the analysis and its pricing and usage limits apply; ordinary refresh does not run AI analysis. The first analysis keeps what the basic collection already found instead of having your AI write it again, and the app labels those parts as basic collection. For an ordinary partial change, the next request lists only the changed files and the saved items that cite them; your AI answers those, and the rest of the saved analysis stays as it was. If the AI cannot classify a changed file, nothing is saved and the next request reviews the whole code again without rewriting what is saved. A commit with identical files needs no new analysis.

If tools are missing after an update, open **Connection diagnostics**, copy the repair request to your AI, and click **Check the connection** after it reconnects. You may need a new agent session.

## Explore the map

The three toolbar views are **Structure · What it does · Changes**. **What it does** contains **Features · Screen map · Connections & data**. Search works in every view and finds screens, endpoints, programs, data, features, and PR or issue numbers linked to screens.

### Changes

See changed screens and server requests and merged PRs, and read each change as a card with a title and one line about the problem it solved. Choose **Explain changes** to have the app or your AI chat write the cards. These actions keep your comparison baseline unchanged.

![Changes: fictional Lumen Studio](docs/images/en/changes.png)

### Structure

After **Analyze**, each repository is a lane of the programs it holds, with external services in a last lane. A line between programs is drawn only where import or request lines in the code show it, and each line lists that code. Before analysis, the view shows the repositories or top-level folders and their server routes.

![Structure: fictional Lumen Studio](docs/images/en/overview.png)

An AI proposal saved by your agent never replaces the written structure. Choose **AI proposal** to view it separately.

### Screen map and ongoing work

In **What it does → Screen map**, see requests, tests, differences between the analyzed and compared versions, overlapping PRs, branches without PRs, local work folders, and linked issues.

![Screen map and ongoing work: fictional Lumen Studio](docs/images/en/screen-map.png)

### Follow a request

Select a screen and click **Explain this action step by step**. The steps are placed in **Screens · Server · Data · External services** lanes and written from the screen's own code and the server code it reaches, each with the code line it cites. Use **Step through** to follow them one by one. Background work is distinguished from the request itself.

![Follow a request: fictional Lumen Studio](docs/images/en/request-flow.png)

### Shared data impact

Find screens and workers touching the same data.

![Shared data impact: fictional Lumen Studio](docs/images/en/data-impact.png)

### More views

Each item links to a screenshot of the same fictional project.

- **Features:** in **What it does → Features**, group screens by purpose and follow connections across features. Choosing a feature shows its screens, server requests, and linked open work, PRs merged in the last 7 days, branches, work folders, and issues; **Copy feature** copies them for your AI. **Show on the screen map** keeps the whole map and highlights that feature's screens; when you pick a screen, or open a request or data in **Connections & data**, its details show how it relates to the feature, with **‹ Feature overview** and **Clear feature**. Beyond the first eight requests, the rest open from **more**. [Screenshot](docs/images/en/features.png)
- **Connections & data:** in **What it does → Connections & data**, focus on one screen or request and see its callers, data, and external services. [Screenshot](docs/images/en/connections.png)
- **Workers and copied code:** inspect background jobs, directly accessed data, copied files that differ from the source branch, and unverified operational details. [Screenshot](docs/images/en/worker.png)
- **Missing test links:** **Ask your AI to find tests** copies a request for your AI to locate tests and register repeatable patterns or individual verified lines; it may refresh to check them. Missing links do not establish that tests are absent. [Screenshot](docs/images/en/tests.png)
- **Connect your AI:** in **Menu → Connect your AI**, generate MCP registration instructions for the installed runtime. Ask the agent to show proposed configuration edits and request permission. [Screenshot](docs/images/en/agent-setup.png)
- **Version & updates:** in **Menu → Version & updates**, view the installed version, stable releases, and bilingual notes; install Homebrew updates with **Update now**. [Screenshot](docs/images/en/updates.png)
- **Map gaps:** server requests with no mapped screen ([screenshot](docs/images/en/orphan-requests.png)), requests whose destination cannot be resolved ([screenshot](docs/images/en/unresolved-requests.png)), issues with no screen link ([screenshot](docs/images/en/unlinked-issues.png)), and screens and requests removed since the previous map ([screenshot](docs/images/en/removed-items.png)).
- **Search:** find screens, features, programs, data, PRs and issues from any view once a service has a map. [Screenshot](docs/images/en/search.png)

## Connection help

- **Collection failed:** use **Change GitHub account** to select a saved login and retry. Each repository remembers its own account; the previous successful map stays available if a refresh fails.
- **Several repositories use one database:** map their table names under **Add or edit repositories → When repositories share a database**. Equal table names alone do not connect them.
- **A request belongs to another repository:** choose it under **Servers this repository uses** in **Add or edit repositories**.
- **Disconnecting a repository** (**Disconnect this repository**): the downloaded code and saved maps remain on your Mac.

## Updates

Open **Menu → Version & updates** and click **Update now** for Homebrew installations. **View update** in the new-version banner only opens this window. The app closes and reopens after installation; saved maps remain in place. Reconnect your agent's MCP afterward.

To update from a terminal:

```sh
brew update && brew upgrade --cask ganggangstone/tap/where-were-we
```

The app can notify you of new versions. Automatic checks can be turned off in **Menu → Version & updates**. For ZIP installations, download the latest ZIP from [Releases](https://github.com/ganggangstone/where-were-we/releases/latest).

**If an update is interrupted**

The updater attempts to restore the previous app after an installation or startup failure. If recovery is interrupted, open the recovery log:

```sh
open -a TextEdit ~/.where-were-we/.app-update.log
```

It shows the backup location and reinstall command. Restore the backup with Finder or follow that command.


## Your data and analysis coverage

- Maps and downloaded code stay under `~/.where-were-we/`. They describe your project; keep them out of public repositories.
- Collection reads code, Git history and GitHub activity. It fetches updates without switching branches or changing your source files.
- AI analysis provides source code to your connected agent. Its data handling follows the agent/provider settings you choose.
- Automatic extraction supports React Router/axios, FastAPI and SQLAlchemy. Use agent analysis for other languages and frameworks. Check the displayed coverage, unresolved areas and source evidence when interpreting results.
- Branch comparisons describe code, not what is deployed or verified in a running system.

## Contributing and license

Report bugs or suggest improvements in [Issues](https://github.com/ganggangstone/where-were-we/issues). Pull requests are welcome; discuss substantial changes before implementation.

The [license](LICENSE) permits personal use, internal business use, and free redistribution under its conditions. Paid products and external paid services are restricted. This is a custom source-available license; third-party components retain their own licenses.

**v0.13.0 release notes**

<!-- release-notes:start -->
### 한국어

- 상태를 읽는 동안 프로젝트를 붙잡지 않아 화면을 더 빨리 읽고, 다른 작업을 기다리는 시간이 줄었습니다.
- 분석을 돌려도 「지난 새로고침 뒤 바뀐 점」의 기준이 다시 잡히지 않습니다. 마지막으로 직접 새로고침한 때를 기준으로 그대로 둡니다.
- 분석과 새로고침이 겹쳐 분석이 멈추면 코드가 바뀌었다고 적지 않고 실제 이유(새로고침이 프로젝트를 쓰는 중)를 적습니다.
- 전체 분석에서 단위 보드를 만들지 못하면 실행 패널에 그 이유를 한 줄로 적습니다.
- 새로고침 실패 메시지는 주소에 든 로그인 정보와 GitHub 토큰을 가리고, 마지막 몇 줄만 저장하고 보여 줍니다.
- 지난 스냅샷과 결과 없이 실패·취소된 실행 기록을 자동으로 정리합니다. 스냅샷은 최신 3개, 끝난 실행은 최신 50개를 남깁니다.
- MCP가 보여 주는 화면·요청 이름은 앱과 같게, 저장소가 여러 개 보일 때만 저장소 이름을 붙입니다.
- 업데이트한 뒤 첫 새로고침은 모든 저장소를 한 번 다시 읽습니다.
- 서비스를 열거나 새로고침하는 동안 메인 창에 지금 하는 일을 보여 줍니다. 새로고침은 두 번 겹쳐 돌지 않고, 다른 곳에서 도는 새로고침도 알려 줍니다.
- 열기·새로고침·분석·연결·설정·업데이트가 실패하거나 거부되면 화면 위쪽 안내에 이유를 쉬운 말로 적고, 다시 시도할 버튼을 함께 보여 줍니다.
- 분석을 취소하거나 저장하지 않은 입력을 버리기 전에 한 번 더 묻습니다. 빈 저장소 주소는 저장하기 전에 알려 줍니다.
- 기다리는 동안 진행 표시를 보여 주고, 단위 상태는 색만이 아니라 모양과 글로도 구분합니다.
- 한 화면에 주 버튼은 하나만 두고, 상태·필터 표시를 읽기 쉬운 한 가지 칩 모양으로 맞췄습니다.
- 같은 대상은 화면 어디서나 같은 이름으로 부르고, 안내를 쉬운 문장으로 다듬었습니다. 영어 화면에 한국어가 남던 곳도 고쳤습니다. MCP 설명과 결과도 앱 화면과 같은 이름을 씁니다.
- 서버 요청, 분석 항목, 기능 묶음, 저장한 개요를 펼치고 접을 수 있습니다.
- 다른 새로고침 중에 창으로 돌아와도 열어 둔 패널, 선택, 스크롤 위치가 그대로 남습니다.
- 서비스를 열지 못해도 저장해 둔 저장소 설정을 고칠 수 있습니다. 이름이 「-」로 시작하는 서비스도 제대로 읽습니다.
- 앱은 Apple 개발자 서명·공증을 받지 않았습니다. macOS가 첫 실행을 막으면 README의 설치 안내를 참고하세요.

### English

- Status reads no longer hold the project, so screens load faster and other work waits less.
- Running an analysis no longer resets the baseline of "changes since the last refresh". It stays at the last refresh you ran.
- When a refresh overlaps an analysis and the analysis stops, the message names the real reason (a refresh is using the project) instead of saying the code changed.
- When a full analysis cannot build the unit board, the run panel says why in one line.
- Refresh failure messages hide sign-in details in addresses and GitHub tokens, and keep only the last few lines.
- Old snapshots and failed or cancelled run records without results are cleaned up automatically. The 3 newest snapshots and the 50 newest ended runs are kept.
- Screen and request names shown through MCP add the repository name only when several repositories are shown, the same as the app.
- The first refresh after updating reads every repository again once.
- While a service opens or refreshes, the main window shows what it is doing. Refreshes no longer run twice at once, and a refresh running elsewhere is named.
- When opening, refreshing, analysis, connection, settings or updates fail or are refused, a notice at the top explains why in plain words, with a button to try again.
- The app asks before cancelling an analysis or discarding unsaved input, and catches an empty repository address before saving.
- Waiting shows a progress indicator, and unit states are told apart by shape and text, not color alone.
- Each screen has one main button, and status and filter marks share one readable chip style.
- Each thing has one name across the app, notices read as plain sentences, and Korean text no longer appears on the English screens. MCP descriptions and output use the same names as the app.
- Server requests, analysis items, feature groups and saved overviews can be expanded and collapsed.
- Coming back to the window during another refresh keeps open panels, the selection and the scroll position.
- A service that cannot open can still edit its saved repositories, and a service whose name starts with "-" is read correctly.
- The app is not signed with an Apple Developer ID or notarized. If macOS blocks the first launch, see the install section of the README.
<!-- release-notes:end -->

[All releases](https://github.com/ganggangstone/where-were-we/releases) · [Configuration and implementation](docs/MULTI_REPO_SPEC.md)

---
version: alpha
name: Apple-design-analysis
description: A photography-first interface that turns marketing into a museum gallery. Edge-to-edge product tiles alternate light and dark canvases, framed by SF Pro Display headlines with negative letter-spacing and a single Action Blue (#0066cc) interactive color. UI chrome recedes so the product can speak — no decorative gradients, no shadows on chrome, only the one signature drop-shadow under product imagery resting on a surface.

colors:
  primary: "#0066cc"
  primary-focus: "#0071e3"
  primary-on-dark: "#2997ff"
  ink: "#1d1d1f"
  body: "#1d1d1f"
  body-on-dark: "#ffffff"
  body-muted: "#cccccc"
  ink-muted-80: "#333333"
  ink-muted-48: "#7a7a7a"
  divider-soft: "#f0f0f0"
  hairline: "#e0e0e0"
  canvas: "#ffffff"
  canvas-parchment: "#f5f5f7"
  surface-pearl: "#fafafc"
  surface-tile-1: "#272729"
  surface-tile-2: "#2a2a2c"
  surface-tile-3: "#252527"
  surface-black: "#000000"
  surface-chip-translucent: "#d2d2d7"
  on-primary: "#ffffff"
  on-dark: "#ffffff"

typography:
  hero-display:
    fontFamily: "SF Pro Display, system-ui, -apple-system, sans-serif"
    fontSize: 56px
    fontWeight: 600
    lineHeight: 1.07
    letterSpacing: -0.28px
  display-lg:
    fontFamily: "SF Pro Display, system-ui, -apple-system, sans-serif"
    fontSize: 40px
    fontWeight: 600
    lineHeight: 1.1
    letterSpacing: 0
  display-md:
    fontFamily: "SF Pro Text, system-ui, -apple-system, sans-serif"
    fontSize: 34px
    fontWeight: 600
    lineHeight: 1.47
    letterSpacing: -0.374px
  lead:
    fontFamily: "SF Pro Display, system-ui, -apple-system, sans-serif"
    fontSize: 28px
    fontWeight: 400
    lineHeight: 1.14
    letterSpacing: 0.196px
  lead-airy:
    fontFamily: "SF Pro Text, system-ui, -apple-system, sans-serif"
    fontSize: 24px
    fontWeight: 300
    lineHeight: 1.5
    letterSpacing: 0
  tagline:
    fontFamily: "SF Pro Display, system-ui, -apple-system, sans-serif"
    fontSize: 21px
    fontWeight: 600
    lineHeight: 1.19
    letterSpacing: 0.231px
  body-strong:
    fontFamily: "SF Pro Text, system-ui, -apple-system, sans-serif"
    fontSize: 17px
    fontWeight: 600
    lineHeight: 1.24
    letterSpacing: -0.374px
  body:
    fontFamily: "SF Pro Text, system-ui, -apple-system, sans-serif"
    fontSize: 17px
    fontWeight: 400
    lineHeight: 1.47
    letterSpacing: -0.374px
  dense-link:
    fontFamily: "SF Pro Text, system-ui, -apple-system, sans-serif"
    fontSize: 17px
    fontWeight: 400
    lineHeight: 2.41
    letterSpacing: 0
  caption:
    fontFamily: "SF Pro Text, system-ui, -apple-system, sans-serif"
    fontSize: 14px
    fontWeight: 400
    lineHeight: 1.43
    letterSpacing: -0.224px
  caption-strong:
    fontFamily: "SF Pro Text, system-ui, -apple-system, sans-serif"
    fontSize: 14px
    fontWeight: 600
    lineHeight: 1.29
    letterSpacing: -0.224px
  button-large:
    fontFamily: "SF Pro Text, system-ui, -apple-system, sans-serif"
    fontSize: 18px
    fontWeight: 300
    lineHeight: 1.0
    letterSpacing: 0
  button-utility:
    fontFamily: "SF Pro Text, system-ui, -apple-system, sans-serif"
    fontSize: 14px
    fontWeight: 400
    lineHeight: 1.29
    letterSpacing: -0.224px
  fine-print:
    fontFamily: "SF Pro Text, system-ui, -apple-system, sans-serif"
    fontSize: 12px
    fontWeight: 400
    lineHeight: 1.0
    letterSpacing: -0.12px
  micro-legal:
    fontFamily: "SF Pro Text, system-ui, -apple-system, sans-serif"
    fontSize: 10px
    fontWeight: 400
    lineHeight: 1.3
    letterSpacing: -0.08px
  nav-link:
    fontFamily: "SF Pro Text, system-ui, -apple-system, sans-serif"
    fontSize: 12px
    fontWeight: 400
    lineHeight: 1.0
    letterSpacing: -0.12px

rounded:
  none: 0px
  xs: 5px
  sm: 8px
  md: 11px
  lg: 18px
  pill: 9999px
  full: 9999px

spacing:
  xxs: 4px
  xs: 8px
  sm: 12px
  md: 17px
  lg: 24px
  xl: 32px
  xxl: 48px
  section: 80px

components:
  button-primary:
    backgroundColor: "{colors.primary}"
    textColor: "{colors.on-primary}"
    typography: "{typography.body}"
    rounded: "{rounded.pill}"
    padding: 11px 22px
  button-primary-focus:
    backgroundColor: "{colors.primary}"
    textColor: "{colors.on-primary}"
    rounded: "{rounded.pill}"
  button-primary-active:
    backgroundColor: "{colors.primary}"
    textColor: "{colors.on-primary}"
    rounded: "{rounded.pill}"
  button-secondary-pill:
    backgroundColor: "{colors.canvas}"
    textColor: "{colors.primary}"
    typography: "{typography.body}"
    rounded: "{rounded.pill}"
    padding: 11px 22px
  button-dark-utility:
    backgroundColor: "{colors.ink}"
    textColor: "{colors.on-dark}"
    typography: "{typography.button-utility}"
    rounded: "{rounded.sm}"
    padding: 8px 15px
  button-pearl-capsule:
    backgroundColor: "{colors.surface-pearl}"
    textColor: "{colors.ink-muted-80}"
    typography: "{typography.caption}"
    rounded: "{rounded.md}"
    padding: 8px 14px
  button-store-hero:
    backgroundColor: "{colors.primary}"
    textColor: "{colors.on-primary}"
    typography: "{typography.button-large}"
    rounded: "{rounded.pill}"
    padding: 14px 28px
  button-icon-circular:
    backgroundColor: "{colors.surface-chip-translucent}"
    textColor: "{colors.ink}"
    rounded: "{rounded.full}"
    size: 44px
  text-link:
    backgroundColor: transparent
    textColor: "{colors.primary}"
    typography: "{typography.body}"
  text-link-on-dark:
    backgroundColor: transparent
    textColor: "{colors.primary-on-dark}"
    typography: "{typography.body}"
  global-nav:
    backgroundColor: "{colors.surface-black}"
    textColor: "{colors.on-dark}"
    typography: "{typography.nav-link}"
    height: 44px
  sub-nav-frosted:
    backgroundColor: "{colors.canvas-parchment}"
    textColor: "{colors.ink}"
    typography: "{typography.tagline}"
    height: 52px
  product-tile-light:
    backgroundColor: "{colors.canvas}"
    textColor: "{colors.ink}"
    typography: "{typography.display-lg}"
    rounded: "{rounded.none}"
    padding: 80px
  product-tile-parchment:
    backgroundColor: "{colors.canvas-parchment}"
    textColor: "{colors.ink}"
    typography: "{typography.display-lg}"
    rounded: "{rounded.none}"
    padding: 80px
  product-tile-dark:
    backgroundColor: "{colors.surface-tile-1}"
    textColor: "{colors.on-dark}"
    typography: "{typography.display-lg}"
    rounded: "{rounded.none}"
    padding: 80px
  product-tile-dark-2:
    backgroundColor: "{colors.surface-tile-2}"
    textColor: "{colors.on-dark}"
    rounded: "{rounded.none}"
  product-tile-dark-3:
    backgroundColor: "{colors.surface-tile-3}"
    textColor: "{colors.on-dark}"
    rounded: "{rounded.none}"
  store-utility-card:
    backgroundColor: "{colors.canvas}"
    textColor: "{colors.ink}"
    typography: "{typography.body-strong}"
    rounded: "{rounded.lg}"
    padding: 24px
  configurator-option-chip:
    backgroundColor: "{colors.canvas}"
    textColor: "{colors.ink}"
    typography: "{typography.caption}"
    rounded: "{rounded.pill}"
    padding: 12px 16px
  configurator-option-chip-selected:
    backgroundColor: "{colors.canvas}"
    textColor: "{colors.ink}"
    rounded: "{rounded.pill}"
  search-input:
    backgroundColor: "{colors.canvas}"
    textColor: "{colors.ink}"
    typography: "{typography.body}"
    rounded: "{rounded.pill}"
    padding: 12px 20px
    height: 44px
  floating-sticky-bar:
    backgroundColor: "{colors.canvas-parchment}"
    textColor: "{colors.ink}"
    typography: "{typography.body}"
    height: 64px
    padding: 12px 32px
  environment-quote-card:
    backgroundColor: "{colors.surface-tile-1}"
    textColor: "{colors.on-dark}"
    typography: "{typography.display-lg}"
    rounded: "{rounded.none}"
    padding: 80px
  footer:
    backgroundColor: "{colors.canvas-parchment}"
    textColor: "{colors.ink-muted-80}"
    typography: "{typography.fine-print}"
    padding: 64px

# --- 아래 app: 은 where-were-we 가 덧붙인 값이다. 위의 Apple 분석에는 없는, 이 도구에만 필요한 것. ---
app:
  # 상태 신호색. 분석 원문은 강조색을 파랑 하나만 둔다. 이 도구는 검증 상태를 색으로 읽어야 해서 신호색 셋을 더했다.
  # 누를 수 있는 것은 여전히 파랑(colors.primary)만 쓴다. 신호색은 누르는 표시에 쓰지 않는다.
  signal-ok: "#248a3d"
  signal-ok-on-dark: "#30d158"
  signal-warn: "#b25000"
  signal-warn-on-dark: "#ff9f0a"
  signal-ai: "#8944ab"
  signal-ai-on-dark: "#bf5af2"
  # 보조 회색 글자. 원문 ink-muted-48(#7a7a7a)은 흰 바탕에서 4.29:1 이라 읽어야 하는 작은 글자에 모자란다.
  # 이 값은 보조 글자가 놓이는 바탕(흰색·parchment·pearl·컨트롤 회색·옅은 신호색 바탕) 모두에서 4.5:1 이상이다(가장 낮은 곳 4.59:1).
  ink-secondary: "#626262"
  # 어두운 모드에서 원문에 없는 값 (원문 Known Gaps: 어두운 모드 유틸리티 카드는 분석되지 않음)
  hairline-on-dark: "#3a3a3c"
  control-on-dark: "#3a3a3c"
  # 어두운 모드 바탕 단계. 원문 tile-1·2·3 은 서로 1.03–1.04:1 이라 창·내용·카드가 구분되지 않는다.
  # 창 < 내용 < 묶음 < 카드 순으로 밝아진다. 카드와 창 1.30:1, 카드와 내용 1.21:1, 묶음과 내용 1.07:1.
  surface-window-on-dark: "#161617"
  surface-content-on-dark: "#1d1d1f"
  surface-group-on-dark: "#232325"
  surface-card-on-dark: "#2c2c2e"
  # 대화상자 뒤 막. 밝은 모드는 검정 10%, 어두운 모드는 검정 50%(어두운 바탕 위에서 보이게).
  backdrop: "#0000001a"
  backdrop-on-dark: "#00000080"
  # 코드 글자. 원문에 고정폭 글꼴이 없다.
  font-mono: "SF Mono, ui-monospace, Menlo, monospace"
  leading-wrapped: 1.29
  # 선 굵기와 눌림
  hairline-width: 1px
  focus-width: 2px
  tight: 2px
  press-scale: 0.95
  # 화면 뼈대 크기
  inspector-width: 460px
  inspector-share: 50%
  column-width: 216px
  node-width: 184px
  search-width: 240px
  flow-width: 1060px
  dot: 8px
  badge: 20px
  bar: 4px
  bar-min: 40px
  bar-inline: 90px
  lane-indent-1: 12%
  lane-indent-2: 24%
  lane-indent-3: 36%
  tint: 14%
  opacity-dim: 0.3
  opacity-off: 0.35
  opacity-disabled: 0.45
  # 한 줄 조작 요소(버튼·세그먼트·선택·입력)의 공통 높이
  control-height: 28px
  # 기다리는 표시. 회전 로딩은 한 바퀴, 자리표시(스켈레톤)는 옅어졌다 돌아오는 한 번의 시간
  spin-duration: 0.8s
  spin-turn: 360deg
  pulse-duration: 1.2s
---

## Overview

Apple's web presence is a masterclass in **reverent product photography framed by near-invisible UI**. Every page is a stack of edge-to-edge product "tiles" — alternating light and dark canvases, each centered on a hero headline, a one-line tagline, two tiny blue pill CTAs, and an impossibly crisp product render. Nothing competes with the product. Typography is confident but quiet; color is either pure white, an off-white parchment, or a near-black tile; interactive elements are a single, quiet blue.

Density is unusually low even by contemporary SaaS standards. Each tile occupies roughly one viewport, and there is no decorative chrome — no borders, no gradients, no decorative frames, no shadows on headlines. Elevation appears only when a product image rests on a surface (a single soft `rgba(0, 0, 0, 0.22) 3px 5px 30px` drop for visual weight). The result is a catalog that feels more like a museum gallery: the wall disappears and the artifact takes over.

Store and shop surfaces retain the same chassis but switch modes. The product configurator (iPhone 17 Pro, accessories grid) introduces a tight grid of white utility cards at `{rounded.lg}` (18px) radius with a thin border, paired with a persistent thin sub-nav strip. The environment page leans darker and more editorial. Across all five surfaces the typographic system, spacing rhythm, and the single blue accent are consistent — this is one design language expressed at different volumes.

**Key Characteristics:**
- Photography-first presentation; UI recedes so the product can speak.
- Alternating full-bleed tile sections: white/parchment ↔ near-black, with the color change itself acting as the section divider.
- Single blue accent (`{colors.primary}` — #0066cc) carries every interactive element. No second brand color exists.
- Two button grammars: tiny blue pill CTAs (`{rounded.pill}`) and compact utility rects (`{rounded.sm}`).
- SF Pro Display + SF Pro Text — negative letter-spacing at display sizes for the signature "Apple tight" headline feel.
- Whisper-soft elevation used only when a product image needs to breathe — exactly one drop-shadow in the entire system.
- Tight two-row nav: slim `{component.global-nav}` + product-specific `{component.sub-nav-frosted}` with persistent right-aligned primary CTA.
- Section rhythm across multiple pages: light hero → dark product tile → light utility tile → dark tile → parchment footer — a predictable pulse.

## Colors

> **Source pages analyzed:** homepage, environment, store, iPhone 17 Pro buy page, accessories index. The color system is identical across all five surfaces; only the surface-mode mix differs.

### Brand & Accent
- **Action Blue** (`{colors.primary}` — #0066cc): The single brand-level interactive color. All text links, all blue pill CTAs ("Learn more", "Buy"), and the focus ring root. This is Apple's quiet but universal "click me" signal. Press state shifts to a slightly darker variant via the active scale transform rather than a hex change.
- **Focus Blue** (`{colors.primary-focus}` — #0071e3): A marginally brighter sibling of Action Blue, reserved for the keyboard focus ring on buttons (`outline: 2px solid`).
- **Sky Link Blue** (`{colors.primary-on-dark}` — #2997ff): A brighter blue used on dark surfaces for in-copy links and inline callouts, where Action Blue would disappear against the tile background.

### Surface
- **Pure White** (`{colors.canvas}` — #ffffff): The dominant canvas. Content, utility cards, store tiles, configurator grids.
- **Parchment** (`{colors.canvas-parchment}` — #f5f5f7): The signature Apple off-white. Used for alternating light tiles, footer region, and the default page canvas in store utility sections. Just different enough from white to create rhythm.
- **Pearl Button** (`{colors.surface-pearl}` — #fafafc): A near-white used as the fill for secondary "ghost" buttons — lighter than the parchment canvas so the button still reads as a button against `{colors.canvas-parchment}`.
- **Near-Black Tile 1** (`{colors.surface-tile-1}` — #272729): The primary dark-tile surface on the homepage product grid.
- **Near-Black Tile 2** (`{colors.surface-tile-2}` — #2a2a2c): A micro-step lighter — used where a dark tile sits directly above or below Tile 1 to create the faintest separation.
- **Near-Black Tile 3** (`{colors.surface-tile-3}` — #252527): A micro-step darker — used at the bottom of the stack and in embedded video/player frames.
- **Pure Black** (`{colors.surface-black}` — #000000): Reserved for true void — video player backgrounds, edge-to-edge photographic overlays, the global nav bar background.
- **Translucent Chip Gray** (`{colors.surface-chip-translucent}` — #d2d2d7): The base hex of the translucent gray chip used over photography for circular control buttons. In production, applied at ~64% alpha as `rgba(210, 210, 215, 0.64)`.

### Text
- **Near-Black Ink** (`{colors.ink}` — #1d1d1f): The voice of every headline, every body paragraph, and the dark utility button's fill. Chosen instead of pure black to keep the page feeling photographic rather than printed.
- **Body** (`{colors.body}` — #1d1d1f): Same hex as ink — Apple uses one near-black tone for all text on light surfaces.
- **Body On Dark** (`{colors.body-on-dark}` — #ffffff): All text on dark tiles and on the global nav bar.
- **Body Muted** (`{colors.body-muted}` — #cccccc): Secondary copy on dark tiles where pure white would be too loud.
- **Ink Muted 80** (`{colors.ink-muted-80}` — #333333): Body text on the white Pearl Button surface — slightly softer than pure black.
- **Ink Muted 48** (`{colors.ink-muted-48}` — #7a7a7a): Disabled button text and legal fine-print.

### Hairlines & Borders
- **Divider Soft** (`{colors.divider-soft}` — #f0f0f0): The "border" tone on secondary buttons — functions as a ring shadow rather than a hard line. In production, often applied as `rgba(0, 0, 0, 0.04)`.
- **Hairline** (`{colors.hairline}` — #e0e0e0): The 1px hairline border on store utility cards and configurator chips.

### Brand Gradient
**No decorative gradients.** Atmospheric depth on product photography (the iPhone 17 Pro camera plate, the Apple Watch bands, AirPods reflections) is inherent to the imagery, not a CSS gradient overlay. The environment page's hero uses photographic atmosphere (mountain vista at dawn) but no gradient tokens are defined. Apple is the rare luxury-brand site with zero gradient-based design tokens.

## Typography

### Font Family
- **Display**: `SF Pro Display, system-ui, -apple-system, sans-serif` — Apple's proprietary display face, optimized for sizes ≥ 19px. Defines the voice of every headline.
- **Body / UI**: `SF Pro Text, system-ui, -apple-system, sans-serif` — the text-optimized variant used for body copy, captions, buttons, and links below 20px.
- **OpenType features**: `font-variant-numeric: numerator` is enabled on numeric links (pricing tables, spec sheets). Display sizes rely on tight tracking rather than contextual ligatures.

### Hierarchy

| Token | Size | Weight | Line Height | Letter Spacing | Use |
|---|---|---|---|---|---|
| `{typography.hero-display}` | 56px | 600 | 1.07 | -0.28px | Hero headline; the signature "Apple tight" tracking |
| `{typography.display-lg}` | 40px | 600 | 1.10 | 0 | Tile headlines atop every product tile |
| `{typography.display-md}` | 34px | 600 | 1.47 | -0.374px | Section heads (SF Pro Text at display proportions) |
| `{typography.lead}` | 28px | 400 | 1.14 | 0.196px | Product tile subcopy |
| `{typography.lead-airy}` | 24px | 300 | 1.5 | 0 | Environment-page lead paragraphs (the rare weight 300) |
| `{typography.tagline}` | 21px | 600 | 1.19 | 0.231px | Sub-tile tagline; sub-nav category name |
| `{typography.body-strong}` | 17px | 600 | 1.24 | -0.374px | Inline strong emphasis |
| `{typography.body}` | 17px | 400 | 1.47 | -0.374px | Default paragraph |
| `{typography.dense-link}` | 17px | 400 | 2.41 | 0 | Footer / store utility link lists (relaxed leading) |
| `{typography.caption}` | 14px | 400 | 1.43 | -0.224px | Secondary captions, button text |
| `{typography.caption-strong}` | 14px | 600 | 1.29 | -0.224px | Emphasized captions |
| `{typography.button-large}` | 18px | 300 | 1.0 | 0 | Store hero CTAs (the rare weight 300) |
| `{typography.button-utility}` | 14px | 400 | 1.29 | -0.224px | Utility/nav button labels |
| `{typography.fine-print}` | 12px | 400 | 1.0 | -0.12px | Fine-print, footer body |
| `{typography.micro-legal}` | 10px | 400 | 1.3 | -0.08px | Micro legal disclaimers |
| `{typography.nav-link}` | 12px | 400 | 1.0 | -0.12px | Global nav menu items |

### Principles

- **Negative letter-spacing at display sizes.** Every headline at 17px and up carries a slight tracking tighten (`-0.12 → -0.374px`). This produces the iconic "Apple tight" headline cadence. Never used at 12px or below.
- **Body copy at 17px, not 16px.** Apple breaks the SaaS convention and runs paragraph text at 17px. The extra pixel gives the page an unmistakable "reading, not scanning" pace.
- **Weight 300 is real and rare.** Used deliberately on a handful of large-size reads (`{typography.button-large}` at 18px/300 and `{typography.lead-airy}` at 24px/300). It's not an accident — it's a light-atmosphere cue reserved for moments where the content should feel airy.
- **Weight 600, not 700, for headlines.** Apple's headlines sit at weight 600. Weight 700 is used sparingly for `{typography.tagline}` (21px) when a touch more assertion is needed.
- **Line-height is context-specific.** Display sizes use 1.07–1.19 (tight). Body uses 1.47. Utility link stacks in the footer/store use an unusually relaxed 2.41 (`{typography.dense-link}`). The 2.41 is not a bug — it's how the footer's dense link columns breathe.
- **Weight 500 is deliberately absent.** The ladder is 300 / 400 / 600 / 700. Mid-weight readings always use 600.

### Note on Font Substitutes
SF Pro is Apple's proprietary system font. When building off-system:

- Use `system-ui, -apple-system, BlinkMacSystemFont` as the first stack entry — on macOS/iOS/Safari this resolves to the real SF Pro.
- For non-Apple platforms, **Inter** (Google Fonts, variable) is the closest open-source equivalent. Inter at weight 600 with `font-feature-settings: "ss03"` approximates SF Pro's rounded "a" character.
- Nudge `letter-spacing` down by `-0.01em` on display sizes to re-create the Apple tight feel; Inter's default tracking runs slightly wider than SF Pro.
- For body text, tighten line-height by `0.03` (from 1.47 → 1.44) when substituting Inter — Inter's taller x-height needs less leading.

## Layout

### Spacing System
- **Base unit:** 8px. Sub-base values (2, 4, 5, 6, 7) are used for tight typographic adjustments; structural layout snaps to 8/12/16/20/24.
- **Tokens:** `{spacing.xxs}` 4px · `{spacing.xs}` 8px · `{spacing.sm}` 12px · `{spacing.md}` 17px · `{spacing.lg}` 24px · `{spacing.xl}` 32px · `{spacing.xxl}` 48px · `{spacing.section}` 80px.
- **Section vertical padding:** `{spacing.section}` (80px) inside a product tile; tiles stack edge-to-edge with 0 gap (the color change provides the break).
- **Card padding:** `{spacing.lg}` (24px) inside utility grid cards.
- **Button padding:** 8–11px vertical, 15–22px horizontal.
- **Universal rhythm constants:** the 17px body line-height multiplier (~25px line) and 21px tagline size show up on every analyzed page.

### Grid & Container
- **Max content width:** ~980px on text-heavy sections (environment), ~1440px on product grids (store, accessories), full-bleed for product tiles (homepage).
- **Column patterns:** 3 to 5 column utility card grid on store/accessories; 2-column side-by-side tiles on homepage occasional sections; single-column centered stack on product tile heroes.
- **Gutters:** 20–24px between cards in a utility grid.

### Whitespace Philosophy
Apple's whitespace is the product's pedestal. Every tile begins with at least 64px of air above its headline and 48–64px below. Product renders are never crowded; the nearest content to a product image is at least 40px away. The footer is the only area that breaks this — there, Apple goes deliberately dense to make the full information architecture visible at a glance.

## Elevation & Depth

| Level | Treatment | Use |
|---|---|---|
| Flat | No shadow, no border | Full-bleed tiles, global nav, footer, body sections |
| Soft hairline | 1px `rgba(0, 0, 0, 0.08)` border | Utility cards, sub-nav frosted-glass separator |
| Backdrop blur | `backdrop-filter: blur(N)` on Parchment 80% | Sub-nav and the iPhone buy floating sticky bar |
| Product shadow | `rgba(0, 0, 0, 0.22) 3px 5px 30px 0` | Product renders resting on a surface (the only true "shadow" in the system) |

**Shadow philosophy.** Apple uses **exactly one** drop-shadow, and it is applied to photographic product imagery — never to cards, never to buttons, never to text. Elevation in the UI comes from (a) surface-color change (light tile ↔ dark tile) and (b) backdrop-blur on sticky bars. The single shadow is about giving the product weight, not about UI hierarchy.

### Decorative Depth
- **Atmospheric imagery** on the environment page (photographic vista) supplies mood; no CSS gradient involved.
- **Edge-to-edge tile alternation** creates rhythm without borders or shadows — the color change itself is the divider.
- **Backdrop-filter blur** on `{component.sub-nav-frosted}` and `{component.floating-sticky-bar}` creates a "floating over content" effect that's functional, not decorative.

## Shapes

### Border Radius Scale

| Token | Value | Use |
|---|---|---|
| `{rounded.none}` | 0px | Full-bleed product tiles (no corner rounding) |
| `{rounded.xs}` | 5px | Inline links when styled as subtle chips (rare) |
| `{rounded.sm}` | 8px | Dark utility buttons (Sign In, Bag), inline card imagery |
| `{rounded.md}` | 11px | White Pearl Button capsules |
| `{rounded.lg}` | 18px | Store utility cards, accessories grid cards |
| `{rounded.pill}` | 9999px | Primary blue pill CTAs, sub-nav buy button, configurator option chips, search input — the signature Apple pill |
| `{rounded.full}` | 9999px / 50% | Circular control chips floating over photography |

### Photography Geometry
- **Hero imagery**: full-bleed, 21:9 or taller on the homepage; 16:9 on environment and shop pages. Product renders are photographic-realistic, often shot on a tinted surface that becomes the tile background.
- **Product renders**: PNG/WebP with transparency; rest on a surface tile and pick up the system shadow.
- **Accessory grid**: square 1:1 crops at `{rounded.lg}` (18px) radius, light neutral backgrounds, product centered with 20–40px internal padding.
- **No rounded imagery in hero tiles** — images are full-bleed rectangular. Rounding (`{rounded.sm}`, `{rounded.lg}`) appears only on inline card imagery.
- Lazy-loading via responsive `srcset` and `sizes` across all breakpoints; CDN-optimized WebP.

## Components

### Top Navigation

**`global-nav`** — Persistent, ultra-thin black nav bar pinned to the top of every page. Background `{colors.surface-black}`, height 44px, text `{colors.on-dark}` in `{typography.nav-link}` (12px / 400 / -0.12px tracking). Links are quiet, spaced ~20px apart, running edge-to-edge across the top. Right-aligned cluster: Search, Bag icons — always visible. On mobile, collapses to hamburger at ~834px and the Apple logo centers.

**`sub-nav-frosted`** — Surface-specific nav that sticks below the global nav. Background `{colors.canvas-parchment}` at 80% opacity with backdrop-filter blur, creating a frosted-glass effect. Height 52px. Content on left: product category name ("iPhone", "Store", "Accessories") in `{typography.tagline}` (21px / 600). Content right: inline nav links in `{typography.button-utility}` (14px), ending in a persistent `{component.button-primary}` ("Buy") or a utility link.

### Buttons

**`button-primary`** — The signature Apple action. Background `{colors.primary}` (Action Blue #0066cc), text `{colors.on-primary}` in `{typography.body}` (SF Pro Text 17px / 400), rounded `{rounded.pill}` (full pill — capsule-shaped), padding 11px × 22px. The full-pill radius IS the brand action signal.
- Active state: `{component.button-primary-active}` — `transform: scale(0.95)` (the system-wide micro-interaction).
- Focus state: `{component.button-primary-focus}` — 2px solid `{colors.primary-focus}` outline.

**`button-secondary-pill`** — Used as the second CTA when two blue pills appear together ("Learn more" / "Buy"). Background transparent, text `{colors.primary}`, 1px solid `{colors.primary}` border, rounded `{rounded.pill}`, padding 11px × 22px. Reads as a "ghost pill."

**`button-dark-utility`** — Global nav actions (Sign In, Bag, language selector). Background `{colors.ink}` (#1d1d1f), text `{colors.on-dark}` in `{typography.button-utility}` (14px / 400 / -0.224px tracking), rounded `{rounded.sm}` (8px), padding 8px × 15px. Active state shrinks via `transform: scale(0.95)`.

**`button-pearl-capsule`** — Product-card secondary button. Background `{colors.surface-pearl}` (#fafafc), text `{colors.ink-muted-80}` in `{typography.caption}` (14px), 3px solid `{colors.divider-soft}` border (functions as a soft ring rather than a visible line), rounded `{rounded.md}` (11px), padding 8px × 14px.

**`button-store-hero`** — A larger primary CTA used on store hero surfaces. Same Action Blue + Paper White as `{component.button-primary}`, but with `{typography.button-large}` (18px / 300 — note the rare weight 300) and slightly more padding (14px × 28px). Used sparingly on the store landing.

**`button-icon-circular`** — Floats over photography. 44 × 44px, background `{colors.surface-chip-translucent}` at ~64% alpha, icon in `{colors.ink}`, rounded `{rounded.full}`. Used for carousel controls, close buttons, and in-image controls (product image thumbnails on the iPhone buy page).

**`text-link`** — Inline body links in `{colors.primary}` (Action Blue). Underlined or non-underlined per context.

**`text-link-on-dark`** — Inline body links on dark tiles in `{colors.primary-on-dark}` (Sky Link Blue #2997ff) — Action Blue would disappear against `{colors.surface-tile-1}`.

### Cards & Containers

**`product-tile-light`** — Full-bleed light tile. Background `{colors.canvas}` (white), text `{colors.ink}`, rounded `{rounded.none}` (0 — tiles touch edges), vertical padding `{spacing.section}` (80px). Centered stack: product name in `{typography.display-lg}` (40px / 600) → one-line tagline in `{typography.lead}` (28px / 400) → two `{component.button-primary}` CTAs ("Learn more" / "Buy") → product render resting on the surface with the system shadow.

**`product-tile-parchment`** — Same as `{component.product-tile-light}` but on `{colors.canvas-parchment}` (#f5f5f7). Used to break two consecutive white tiles.

**`product-tile-dark`** — Full-bleed dark tile. Background `{colors.surface-tile-1}` (#272729), text `{colors.on-dark}`, rounded `{rounded.none}`, vertical padding `{spacing.section}` (80px). Same content stack as the light tile but with `{component.text-link-on-dark}` for inline copy and `{component.button-primary}` (Action Blue still works on the dark surface). Used on the homepage product grid as the alternating dark band.

**`product-tile-dark-2`** — Variant on `{colors.surface-tile-2}` (#2a2a2c). Used where a dark tile sits directly above or below `{component.product-tile-dark}` to create the faintest separation through micro-step lightness change.

**`product-tile-dark-3`** — Variant on `{colors.surface-tile-3}` (#252527). Used at the bottom of the stack and in embedded video/player frames.

**`store-utility-card`** — Used in store grid and accessories grid. Background `{colors.canvas}` (white), 1px solid `{colors.hairline}` border, rounded `{rounded.lg}` (18px), padding `{spacing.lg}` (24px). Top: product image (1:1 crop with `{rounded.sm}` (8px) inner image radius). Below: product name in `{typography.body-strong}` (17px / 600), price in `{typography.body}` (17px / 400), and a `{component.text-link}` ("Buy" or "Learn more"). No shadow by default; product render itself carries the system product-shadow.

**`configurator-option-chip`** — Pill-shaped tappable cell used in the iPhone 17 Pro buy page. Background `{colors.canvas}`, text `{colors.ink}` in `{typography.caption}`, rounded `{rounded.pill}`, padding 12px × 16px. Contains a small product thumbnail + label + price delta. Arranged in a grid of 4–5 options per row.

**`configurator-option-chip-selected`** — Selected state. Border upgrades to 2px solid `{colors.primary-focus}`. Same shape, same content.

**`environment-quote-card`** — A photographic-canvas hero specific to the environment page. Dark photographic backdrop (mountain vista at dawn) with `{colors.surface-tile-1}` as the fallback color, centered white-text headline in `{typography.display-lg}` (40px), small green "Apple 2030" pictographic logo above the headline, single `{component.button-primary}` below. Padding `{spacing.section}` (80px).

**`floating-sticky-bar`** — Floats at the bottom of the viewport on the iPhone 17 Pro buy page during scroll. Background `{colors.canvas-parchment}` at 80% opacity with `backdrop-filter: blur(N)`, height 64px, padding 12px × 32px. Left: running price total in `{typography.body}`. Right: `{component.button-primary}` ("Add to Bag").

### Inputs & Forms

**`search-input`** — The accessories search input. Background `{colors.canvas}`, text `{colors.ink}` in `{typography.body}` (17px), 1px solid `rgba(0, 0, 0, 0.08)` border, rounded `{rounded.pill}` (full pill — search is also pill-shaped, matching the CTA grammar), padding 12px × 20px, height 44px. Leading icon: search glyph at 14px, muted tint.

Error and validation states were not surfaced in the analyzed pages.

### Footer

**`footer`** — Background `{colors.canvas-parchment}` (#f5f5f7), text `{colors.ink-muted-80}`. Link columns in `{typography.dense-link}` (17px / 400 / 2.41 line-height — the relaxed leading is what makes the dense columns scannable). Column headings in `{typography.caption-strong}` (14px / 600). Legal row at the very bottom in `{typography.fine-print}` (12px / 400) with `{colors.ink-muted-48}` text. Vertical padding 64px.

## Do's and Don'ts

### Do
- Use `{colors.primary}` (Action Blue #0066cc) for every interactive element — links, pill CTAs, focus signals — and nothing else. The single accent is non-negotiable.
- Set headlines in `{typography.hero-display}` or `{typography.display-lg}` with negative letter-spacing (`-0.28 → -0.374px`) to get the signature "Apple tight" cadence.
- Run body copy at `{typography.body}` (17px / 400 / 1.47 / -0.374px) — not 16px. The extra pixel defines the brand's reading pace.
- Alternate `{component.product-tile-light}` (or parchment) and `{component.product-tile-dark}` for full-bleed section rhythm. The color change IS the divider.
- Reserve `{rounded.pill}` for the primary blue CTA and any other element that should read as an "action" (configurator chips, search input, sticky bar CTA).
- Apply the single product-shadow (`rgba(0, 0, 0, 0.22) 3px 5px 30px`) only to product renders resting on a surface — never on cards, buttons, or text.
- Use `transform: scale(0.95)` as the active/press state on every button — it's the system-wide micro-interaction.
- Keep the global nav `{colors.surface-black}` (true black) — it's the only place pure black appears on most pages.

### Don't
- Don't introduce a second accent color; every "click me" signal is `{colors.primary}` (Action Blue).
- Don't add shadows to cards, buttons, or text — shadow is reserved for product imagery.
- Don't use gradients as decorative backgrounds; atmosphere comes from photography.
- Don't set body copy at weight 500 — Apple's ladder is 300 / 400 / 600 / 700, with 500 deliberately absent. Body is always 400; strong inline is 600; display is 600.
- Don't round full-bleed tiles — tiles are rectangular and edge-to-edge; the color change is the divider.
- Don't tighten line-height below 1.47 for body copy — the editorial leading is part of the brand.
- Don't mix radii grammars — use `{rounded.sm}` for compact utility, `{rounded.lg}` for utility cards, `{rounded.pill}` for pills, and nothing in between (except the rare `{rounded.md}` Pearl Button).
- Don't use `{colors.primary-on-dark}` (Sky Link Blue) on light surfaces — it's the dark-tile-only variant. Action Blue is for light surfaces.

## Responsive Behavior

### Breakpoints

| Name | Width | Key Changes |
|---|---|---|
| Small phone | ≤ 419px | Single-column tiles; sub-nav collapses to category name + primary CTA only; hero typography drops to 28px |
| Phone | 420–640px | Single-column stack; product renders scale to 80% of tile width; hero h1 drops to 34px |
| Large phone | 641–735px | Tiles transition to tighter padding (48px vertical vs 80px); fine-print wraps |
| Tablet portrait | 736–833px | Global nav collapses to hamburger; sub-nav hides category chips, keeps primary CTA |
| Tablet landscape | 834–1023px | Global nav returns fully expanded; 3-column utility grids become 2-column |
| Small desktop | 1024–1068px | Product tiles use 2/3 width with margin gutters; hero h1 stays at 40px |
| Desktop | 1069–1440px | Full layout; 4–5 column store grids; 1440px content max |
| Wide desktop | ≥ 1441px | Content locks at 1440px, margins absorb extra width |

The structural breakpoints that matter for agents: 1440px (content lock), 1068px (small-desktop), 833px (tablet landscape switch), 734px (tablet portrait), 640px (phone), 480px (small phone).

### Touch Targets
- Minimum 44 × 44px. `{component.button-primary}` lands at ~44 × 100px (with the full-pill radius making the visible hit area more generous than the label suggests).
- `{component.button-icon-circular}` is exactly 44 × 44px.
- Global nav utility links are smaller (~32 × 80px) — they deliberately sit at a tighter target because they're precision desktop actions, and the mobile hamburger replaces them at ≤ 833px.

### Collapsing Strategy
- **Global nav**: full horizontal link row on desktop → collapses to Apple logo + hamburger + bag icon at 834px and below.
- **Sub-nav**: category name + inline links + primary CTA → category name + primary CTA only at mobile; inline links move into a hamburger tray.
- **Product tiles**: stack from 2-column to 1-column at 834px; vertical padding tightens from 80px → 48px at small-phone.
- **Utility grids** (store, accessories): 5-col → 4-col (1440px) → 3-col (1068px) → 2-col (834px) → 1-col (640px).
- **Hero typography**: `{typography.hero-display}` (56px) → `{typography.display-lg}` (40px) at 1068px → 34px at 640px → 28px at 419px.

### Image Behavior
- All product imagery uses responsive `srcset` with breakpoint-matched crops.
- Hero photography may switch art direction at mobile (e.g., the environment page's vista crops to a taller aspect ratio on mobile, framing the subject differently).
- Product renders maintain their 1:1 or 4:3 aspect ratios across breakpoints; only scale changes.
- Lazy-loading is default; the above-fold hero loads eagerly.

## Iteration Guide

1. Focus on ONE component at a time. Reference its YAML key directly (`{component.product-tile-dark}`, `{component.search-input}`).
2. Variants of an existing component (`-active`, `-focus`, `-2`, `-3`) live as separate entries in `components:`.
3. Use `{token.refs}` everywhere — never inline hex.
4. Never document hover. Default and Active/Pressed states only.
5. Display headlines stay SF Pro Display 600 with negative letter-spacing. Body stays SF Pro Text 400 at 17px. The boundary is unbreakable.
6. The single drop-shadow (`rgba(0, 0, 0, 0.22) 3px 5px 30px`) is reserved for product photography only.
7. When in doubt about emphasis: alternate surface (light → dark tile) before adding chrome.

## Known Gaps

- Form validation and error states were not surfaced on the analyzed pages; only the neutral search input is documented.
- The homepage's embedded video/player frame uses `{colors.surface-black}`; interior player controls are not documented (they're a platform widget, not a web-design token).
- Some component imagery is dynamic (rotating product hero) and its specific copy varies per surface — component specs name the structure, not the rotating content.
- Dark-mode counterparts for store and accessories utility cards were not surfaced on the analyzed pages; the system documented is the daytime/light-dominant variant Apple ships by default.
- Atmospheric photography (environment page mountain vista) is a content asset, not a design token; the documented `{component.environment-quote-card}` describes the structural surface only.
- The exact backdrop-filter blur radius on `{component.sub-nav-frosted}` and `{component.floating-sticky-bar}` is platform-dependent; production CSS uses `saturate(180%) blur(20px)` as a typical baseline but the value isn't formalized as a token.


## where-were-we 적용

이 파일이 where-were-we 의 디자인 정본이다. 값을 바꾸려면 이 파일 맨 위 표(YAML)를 고치고 `python3 ui/build_tokens.py` 를 돌린다.

- 위쪽 `colors` `typography` `rounded` `spacing` 은 getdesign.md 의 Apple 분석(`npx getdesign@latest add apple`, 2026-10-13, MIT)을 그대로 둔 것이다. Apple 이 만든 문서가 아니고 공개 웹사이트를 분석한 것이다.
- `app` 은 이 도구가 덧붙인 값이다. 원문에 없는 것만 넣었다.
- `ui/build_tokens.py` 가 이 표를 `ui/tokens.generated.css` 로 옮긴다. 손으로 고치지 않는다.
- `ui/tokens.css` 는 "이 값을 어디에 쓰는가"만 정한다(창 바탕, 카드, 글자 역할, 신호색). 값을 직접 적지 않는다.
- `ui/app.css` 와 `ui/index.html` 은 `tokens.css` 의 이름만 쓴다.
- `python3 ui/check_tokens.py` 가 값이 다른 곳에 적혀 있지 않은지, 생성 파일이 이 표와 같은지 검사한다.

원문에서 가져와 지키는 것:

- 누를 수 있는 것은 파랑 하나(`colors.primary`). 어두운 바탕에서는 `colors.primary-on-dark`.
- 카드·버튼·글자에 그림자를 쓰지 않는다. 카드는 옅은 선(`colors.hairline`)으로 구분한다.
- 글자 굵기는 400 과 600 만 쓴다. 500 은 쓰지 않는다.
- 모서리는 작은 버튼 `rounded.sm`, 카드 `rounded.lg`, 알약 `rounded.pill`.
- 위쪽 막대는 `colors.surface-black`.
- 버튼을 누르면 0.95 로 줄어든다. 버튼처럼 생긴 카드와 누를 수 있는 칩도 같다.

원문과 다르게 한 것:

- 창이 좁거나 글자 배율이 커져도 지도와 상세 칸은 좌우에 둔다. 상세 칸은 `app.inspector-width`를 선호 폭으로 쓰고 가용 폭의 `app.inspector-share`까지 차지한다. 지도 안의 가로 스크롤은 유지한다.
- 제목은 `--font-title`, 절 제목은 `--font-heading`, 항목 제목은 `--font-secondary`의 600, 본문은 `--font-body`, 보조 설명과 칩은 `--font-secondary`를 쓴다. `--font-micro` 는 읽어야 하는 글자에 쓰지 않는다. 설정·프로젝트·업데이트 창은 같은 대화상자와 입력창 규칙을 쓴다.
- 버튼 기본 테두리와 글꼴은 공통 규칙에서 정하고, 도구막대·주 동작·보조 동작·목록 줄이 이를 구체화한다. 도구막대 테두리는 내부 메뉴에 적용하지 않는다. 접기 제목은 본문용 간격을 기본으로 하되 카드 안에서는 안쪽 여백을 주고, 상태 줄에서는 위 여백을 없앤다. 코드 선택은 ‘지도에 표시할 브랜치’ 옆의 버튼으로 두고 실제 Git 코드 이름을 표시한다. 제목·동작은 같은 행에, 기간·상태·개수는 공통 메타데이터 배치에 둔다. 지도는 선 범례를 직접 보여 준다. 상세와 근거는 한 번에 열고 접기 안에 접기를 넣지 않는다.
- 본문 글자는 17px(`typography.body`)이 아니라 14px(`typography.caption`)다. 원문은 한 화면에 제품 하나를 보여 주는 홍보 페이지이고, 이 도구는 카드 수십 장을 한 화면에 놓는다. 원문도 스토어의 유틸리티 카드에는 14px 을 쓴다.
- 신호색 셋(초록·주황·보라)을 더했다. 이유는 `app` 주석에 있다.
- 어두운 모드의 선과 컨트롤 바탕은 원문에 없어 `app` 에 정했다. 어두운 모드의 창·내용·묶음·카드 바탕도 원문 tile 값이 서로 거의 같아(1.03–1.04:1) `app.surface-*-on-dark` 로 따로 정했다. 대화상자 뒤 막은 `app.backdrop`·`app.backdrop-on-dark` 다.
- 보조 회색 글자(`--color-text-secondary`)는 원문 `ink-muted-48` 대신 `app.ink-secondary` 를 쓴다. 보조 글자가 놓이는 밝은 바탕 모두에서 4.5:1 이상이다. `ink-muted-48` 은 원문대로 꺼진 글자·법적 고지에만 남는다.
- 채운 파란 알약(`button-primary`)은 한 화면(한 창·한 패널)에 하나, 그 화면의 주 동작에만 쓴다. 나머지 내용 영역 단추는 보조(`--color-bg-control` 바탕, 본문 글자색)다. 진한 사각(`button-dark-utility`)은 위쪽 막대와 메뉴에만 쓴다. 주 단추 글자 대비는 밝은·어두운 모드 모두 4.5:1 이상이다. 원문 `Key Characteristics` 의 「Two button grammars」는 원문 분석이라 그대로 두고, 이 도구에서는 이 규칙으로 좁힌다.
- 주 단추 바탕은 두 모드 모두 `colors.primary`(흰 글자 5.57:1)다. `colors.primary-on-dark`(흰 글자 3.02:1)는 어두운 바탕의 글자·링크에만 쓴다. 원문 `product-tile-dark` 도 어두운 바탕에서 `button-primary` 를 그대로 쓴다.
- 한 줄 조작 요소(버튼·세그먼트·선택·입력)는 `app.control-height` 높이를 최소로 맞춘다. 주 단추와 보조 단추는 크기가 아니라 색으로만 구분한다. 글자 단추(`.btn.plain`)는 글 속 링크라 이 높이를 따르지 않는다.
- 그림자는 고른 상태 표시에도 쓰지 않는다. 고른 것은 `--outline-selected` 테두리와 옅은 강조색 바탕으로 보인다(`.card.sel` 과 같은 표시). `ui/check_tokens.py` 가 `box-shadow` 를 실패로 잡는다.
- 공통 부품은 한 번만 만들어 모든 곳에서 쓴다.
  - 실패·안내 상자(`noticeHtml`): 아이콘 + 굵은 첫 구절 + 쉬운 말 한 줄 + (필요한 곳의) 단추. 실패는 옅은 주황 바탕(`--color-warn-tint`), 안내는 묶음 바탕과 옅은 선. 오류 원문은 상자 안 「오류 내용」 펼치기 안에만 둔다. 알려진 원문은 `plainReason` 표 한 곳에서 쉬운 말로 바꾼다. 빨강은 새로 만들지 않는다.
  - 머리글 바로 아래 두 자리: `#status` 는 진행 중 한 줄, `#notices` 는 지워질 때까지 남는 실패·막힘 상자(키마다 하나, 같은 동작이 성공하면 지운다). 패널·창 안에서 누른 동작의 결과는 그 자리에 보인다.
  - 회전 로딩(`.spin`, `.btn[aria-busy="true"]`)과 자리표시(`.skeleton`, `skeletonHtml`). 시간은 `app.spin-duration`·`app.pulse-duration` 이고, 움직임 줄이기 설정에서는 멈춘다.
  - 빈 상태(`emptyStateHtml`): 굵은 한 줄 + 회색 한 줄 + 단추(첫 단추만 주 단추) + (실패면) 「오류 내용」. 서비스가 없을 때, 지도가 없을 때, 서비스 목록·처음 여는 서비스를 읽지 못했을 때 지도 칸에 쓴다.
  - 새로고침을 시작하는 단추(머리글 「↻ 새로고침」과 `data-refresh` 단추)는 모두 같은 바쁨·꺼짐 상태를 쓰고, 새로고침은 한 번에 하나만 돈다.
  - 확인 창(`confirmAction`): 제목 한 줄 + 결과 줄 + 「계속」(주 단추, 처음 초점) · 「버리기/취소」(보조). Esc 와 바깥 누르기는 「계속」이다. 저장하지 않은 입력이 있는 창의 닫기(`guardDialog`·`requestClose`)와 분석 취소에 쓴다.
  - 칸 검증(`.field-error`, `input.invalid`): 저장을 부르기 전에 막을 수 있는 빈 칸은 그 칸 아래 한 줄(주황 글자)과 주황 테두리로 알리고 그 칸에 초점을 둔다. 창 전체의 실패는 창 제목 바로 아래 실패 상자다.
  - 상태는 색만으로 구분하지 않는다. 분석판 단위 상태는 글자가 있는 칩이고 모양도 다르다: 자세한 설명은 채움, 이름·설명은 테두리만, 대기는 점선, 실패는 주황 채움, 진행은 회전 표시. 진행 중에는 파랑(누를 수 있는 것의 색)을 쓰지 않는다.
- 배치 규칙(4단계):
  - 한국어는 낱말 단위로 줄을 바꾼다(`body` 의 `word-break:keep-all`). 띄어쓰기 없는 긴 영문·경로는 `overflow-wrap:anywhere` 가 끊는다.
  - 제목 단계: 상세 칸·창 제목은 `h2`, 지도 칸 안의 구역 제목은 `h3`(`sectionHeading` 기본값), 지도의 묶음 제목(`.col h3`)은 카드 이름보다 한 단계 아래인 `--font-secondary` 600 보조 색이다. 상세 칸 제목은 대상 종류와 상관없이 같은 `h2` 모양이다(고정폭 이름은 부제).
  - 「하는 일」의 하위 보기(`#subview`)는 머리줄이 아니라 지도 칸 맨 위(`#map-area`)의 밝은 선택 묶음(`.seg.light`)이다. 머리줄에는 상위 보기만 둔다.
  - 가장 작은 창(960)에서 지도 오른쪽으로 묶음 열이 넘치면 범례 줄에 「오른쪽에 묶음 N개 더 →」 단추(`#mapMore`)를 둔다. macOS 는 스크롤 막대를 숨기므로 넘친 사실을 글자로 알린다.
  - 카드 안에 같은 모양의 카드를 넣지 않는다. 띠(`.band`)는 제목과 격자만, 분석판 단위 목록은 칸 하나 안의 줄들, 처음 안내 그림 카드는 테두리 없는 묶음 바탕이다. 빈 목록은 테두리 칸 없이 회색 한 줄 「없음」(`groupOrEmpty`)이다.
  - 대화상자 단추 줄은 `dialogActions` 하나로 만든다: 본문 끝, 오른쪽 정렬, 「닫기」(보조) → 주 동작 순. 닫기는 어디서나 보조 단추다.
  - 바쁜 단추(`aria-busy`)는 꺼진 단추와 달리 흐려지지 않고 제 색에 회전 표시를 붙인다. 꺼진 입력은 컨트롤 회색 바탕에 보통 글자, 꺼진 선택지(`.seg.light`)는 채우지 않은 점선 테두리다.
  - 떠 있는 메뉴 판은 그림자 대신 묶음 바탕과 진한 선(`--border-hover`)으로 아래 내용과 구분한다.
  - 켜고 끄는 단추(`aria-pressed`, 파일·폴더 구조와 서버 경로 고르기)의 켠 상태는 `.btn[aria-pressed="true"]` 한 규칙이다: 고른 상태 표시와 같은 `--outline-selected` 테두리와 옅은 강조색(`--color-accent-tint`) 바탕.
  - 설정의 선택 칸은 고른 칸에 `.on`(고른 상태 표시와 같은 테두리·옅은 강조색)을 JS 로 붙인다. 부모 `:has()` 로 읽지 않는다. 시작 시각 칸은 「고른 시각부터」일 때만 보인다.
  - 분석판 줄은 이름표 · 칸 · 「자세히 N」 세 열을 모든 줄이 같이 쓴다(이름표 열은 가장 긴 이름표 폭).
  - 칩은 한 벌(`.chip`)이다: 크기 하나(`--font-secondary`, 알약 모서리), 기본은 컨트롤 회색 바탕에 보조 글자, 톤 `ok`·`warn`·`ai`·`strong`·`relation`, 누를 수 있는 칩은 `.chip.click`(파란 글자, 다른 곳으로 가면 끝에 ›), 베타 표시는 `.chip.beta`(AI 점선 테두리), 코드 이름은 `.chip.mono`. 분석판 거르기 단추도 같은 칩이다. 예전 `.pill`·`.beta`·`.route-chip` 은 없다.
  - 펼치기 제목(`summary`)은 한 모양이다: 본문 색, `--font-secondary` 600, 삼각형.
  - 분석이 도는 동안 분석 패널에는 주 단추가 없다(`analysisPrimary`).
- 처음 안내(`ui/onboarding.js`)는 창 전체를 덮는 대화상자다. 시작 → AI에 연결 맡기기 → 연결한 저장소 → 첫 분석 순서이며, 직접 연결은 보조 방법으로 둔다. 이미 서비스가 있으면 보조 버튼은 새 서비스 양식이 아니라 그 서비스의 연결한 코드 수정을 연다. 왼쪽 단계 목록(`app.column-width`)과 오른쪽 한 단계 카드(`app.inspector-width`, 최대 두 값의 합)로 나누고, 좁으면 단계 목록이 위로 간다. 새 값은 없고 카드·선·버튼 규칙을 그대로 쓴다. 단계마다 문장 하나와 동작 하나만 두고 세부는 접는다.
- 목록 안의 누를 수 있는 줄은 누르는 동안 줄어들지 않고 바탕이 컨트롤 색(`--color-bg-control`)으로 바뀐다. 줄 전체가 줄면 같은 묶음의 옆 줄과 가장자리가 어긋난다.
- 화면 카드의 선택 상태는 전체 테두리로 표시한다. 선택한 화면과 이동으로 연결된 카드는 옅은 강조색 바탕과 방향 라벨로 구분한다. 선택한 화면으로 이동하는 카드에는 `「주문하기」 화면으로 감`, 선택한 화면에서 이동하는 카드에는 `「주문하기」 화면에서 옴`처럼 선택한 화면의 이름을 넣은 라벨을 붙인다. 양방향이면 둘 다 표시한다. 카드 한쪽 가장자리에만 선을 붙여 방향을 나타내지 않는다. 배경색만으로 방향을 구분하지 않아도 읽을 수 있어야 한다.

## 출처와 라이선스

이 파일의 Apple 분석 부분(맨 위 표에서 `app:` 위쪽과 영어 본문)은 [VoltAgent/awesome-design-md](https://github.com/VoltAgent/awesome-design-md)(`npx getdesign@latest add apple`)에서 가져왔다.

```
MIT License

Copyright (c) 2026 VoltAgent

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

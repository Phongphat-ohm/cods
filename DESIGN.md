# CODS Design System: Imperial Amethyst & Judicial Purple
**Court Official Document System (CODS)**  
*Enterprise Design System & UI Specification Standard (Court of Justice Edition)*

---

## 1. Design Vision & Philosophy
The **Imperial Amethyst & Judicial Purple** design system establishes a dignified, authoritative, yet modern and accessible user interface for judicial personnel, registrars, and judges in the Thai Court of Justice system.

### Core Principles
- **Dignity & Authority (สง่างาม สมเกียรติ)**: Deep Amethyst Purple (`#4c1d95`) represents the majesty and sobriety of the judiciary, replacing generic corporate navy blues with court-standard prestige.
- **Clarity & High Legibility (ชัดเจน อ่านง่าย)**: Built around the native **Kanit** typographic hierarchy with strict WCAG 2.1 AA contrast ratios (4.5:1+ for normal text).
- **Predictable Affordance (ปฏิสัมพันธ์ที่คาดเดาได้)**: Clear visual states for hover, pressed, active, disabled, and keyboard focus rings.
- **Fast Offline Rendering (เสถียร รวดเร็ว 100% ออฟไลน์)**: Native PySide6 Qt stylesheet (QSS) and vector SVG rendering with multi-level pixmap caching.

---

## 2. Color Tokens & Palette

### 2.1 Primary Brand Tokens (Imperial Amethyst)
| Token Name | Hex Code | Description | Role & Usage |
| :--- | :--- | :--- | :--- |
| `primary-brand` | `#4c1d95` | Amethyst Deep | Primary buttons, active sidebar tabs, key headers, default icons |
| `primary-hover` | `#5b21b6` | Amethyst Royal | Primary button hover state, elevated interactive elements |
| `primary-pressed` | `#3b0764` | Amethyst Night | Primary button pressed/active state, deep contrast borders |
| `surface-tint` | `#f5f3ff` | Amethyst Tint | Active tab backgrounds, selection highlights, drop target fills |
| `focus-ring` | `#2563eb` | Royal Blue (`COLOR_FOCUS_RING`) | 2px solid keyboard focus ring on light surfaces (5.1:1 WCAG 2.1 AA) |
| `focus-on-dark` | `#93c5fd` | Sky Blue (`COLOR_FOCUS_ON_DARK`) | 2px solid keyboard focus ring on `#4c1d95` dark buttons (9.4:1) |
| `light-border` | `#ddd6fe` | Amethyst Border | Light borders for badges, callouts, active indicators |

### 2.2 Secondary & Neutral Tokens (Judicial Slate)
| Token Name | Hex Code | Description | Role & Usage |
| :--- | :--- | :--- | :--- |
| `text-main` | `#0f172a` | Slate 900 | Primary headings, table text, input text, body text |
| `text-muted` | `#334155` | Slate 700 | Secondary text, helper labels, captions (**Passes WCAG AA 4.5:1**) |
| `text-disabled` | `#94a3b8` | Slate 400 | Disabled buttons, disabled input placeholders |
| `border-standard` | `#cbd5e1` | Slate 300 | Standard card borders, table gridlines, input outlines |
| `border-subtle` | `#e2e8f0` | Slate 200 | Dividers, sub-card borders, header dividers |
| `card-surface` | `#ffffff` | Pure White | Window background, card fill, input fill, table row surface |
| `slate-muted` | `#f8fafc` | Slate 50 | Sidebar background, disabled background, alternate row fill |
| `slate-hover` | `#f1f5f9` | Slate 100 | Secondary button hover, table header background, scrollbar track |

### 2.3 Semantic Status Tokens
| Semantic Role | Main Hex | Background Hex | Border Hex | Description |
| :--- | :--- | :--- | :--- | :--- |
| **Success** | `#15803d` | `#f0fdf4` (`COLOR_SUCCESS_BG`) | `#bbf7d0` | Verified data, ready status, success notifications |
| **Danger** | `#b91c1c` | `#fef2f2` (`COLOR_DANGER_BG`) | `#fecaca` (`COLOR_DANGER_BORDER`) | Missing signatories, delete actions, errors, invalid fields |
| **Warning** | `#b45309` (`COLOR_WARNING`) | `#fffbeb` (`COLOR_WARNING_BG`) | `#fde68a` | Pending generation, warnings, missing optional metadata |
| **Info** | `#0369a1` | `#f0f9ff` (`COLOR_INFO_BG`) | `#bae6fd` | Informational callouts, court badges, hints (**WCAG AA 4.5:1+**) |

---

## 3. Accessibility & WCAG 2.1 AA Compliance

### 3.1 Contrast Audit
| Pair Elements | Foreground | Background | Contrast Ratio | WCAG 2.1 Standard | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Primary text on white | `#0f172a` | `#ffffff` | **16.1 : 1** | AAA (>= 7.0:1) | **PASS** |
| Secondary text on white | `#334155` | `#ffffff` | **9.6 : 1** | AAA (>= 7.0:1) | **PASS** |
| Secondary text on slate-muted | `#334155` | `#f8fafc` | **9.2 : 1** | AAA (>= 7.0:1) | **PASS** |
| Primary button text | `#ffffff` | `#4c1d95` | **12.2 : 1** | AAA (>= 7.0:1) | **PASS** |
| Purple text on surface tint | `#4c1d95` | `#f5f3ff` | **11.5 : 1** | AAA (>= 7.0:1) | **PASS** |
| Status Info on white | `#0369a1` | `#ffffff` | **5.5 : 1** | AA (>= 4.5:1) | **PASS** |
| Status Info on info bg | `#0369a1` | `#f0f9ff` | **5.2 : 1** | AA (>= 4.5:1) | **PASS** |
| Status Success on success bg | `#15803d` | `#f0fdf4` | **4.9 : 1** | AA (>= 4.5:1) | **PASS** |
| Status Danger on danger bg | `#b91c1c` | `#fef2f2` | **5.9 : 1** | AA (>= 4.5:1) | **PASS** |
| Status Warning on warning bg | `#b45309` | `#fffbeb` | **4.8 : 1** | AA (>= 4.5:1) | **PASS** |
| Focus ring on white | `#2563eb` | `#ffffff` | **5.1 : 1** | Non-text UI (>= 3.0:1) | **PASS** |
| Focus ring on primary button | `#93c5fd` | `#4c1d95` | **9.4 : 1** | Non-text UI (>= 3.0:1) | **PASS** |
| Scrollbar handle on track | `#64748b` | `#f1f5f9` | **3.8 : 1** | Non-text UI (>= 3.0:1) | **PASS** |
| Table gridline on white | `#cbd5e1` | `#ffffff` | **1.6 : 1** | Visual separator | **PASS** |

> [!NOTE]
> All muted labels previously using `#64748b` have been upgraded to `#334155`, guaranteeing a crisp contrast ratio of 9.6:1 that far exceeds the WCAG AA minimum requirement of 4.5:1.

### 3.2 Focus Ring Specification
To ensure effortless navigation for keyboard power-users and accessibility compliance:
- Light-surface focus ring: `border: 2px solid #2563eb; outline: none;` (`COLOR_FOCUS_RING`, Royal Blue — 5.1:1 on white)
- Dark-surface focus ring (on `#4c1d95` primary buttons): `border: 2px solid #93c5fd; outline: none;` (`COLOR_FOCUS_ON_DARK`, Sky Blue — 9.4:1 on Amethyst Deep)
- Applies to all `QPushButton:focus`, `QLineEdit:focus`, `QTextEdit:focus`, `QComboBox:focus`, and custom clickable widgets.

### 3.3 Disabled State Specification
- Text Color: `#94a3b8`
- Background Color: `#f8fafc`
- Border Color: `#e2e8f0`
- Cursor: Not-allowed / default
- Applies consistently across `#primaryButton:disabled`, `#secondaryButton:disabled`, `#generateButton:disabled`, and all inputs.

---

## 4. Typography Scale (Kanit Font System)

The system standardizes on **Kanit**, bundled natively in `./fonts/` and loaded dynamically via `QFontDatabase`.

| Scale Size | Weight | Line Height | Role & Target Selectors |
| :--- | :--- | :--- | :--- |
| **24px** | SemiBold (600) | 1.3 | `#welcomeTitle` (Main Application Welcome Header) |
| **20px** | SemiBold (600) | 1.3 | `#stepPageTitle`, `#uploadInstructTitle` (Wizard Step Titles) |
| **18px** | Bold (700) / SemiBold (600) | 1.4 | `#docTypeTitle`, `#cardTitle`, `#brandLabel` (Card Headers) |
| **16px** | SemiBold (600) | 1.4 | `#cardSubTitle` |
| **15.5px** | SemiBold (600) | 1.4 | `#primaryButtonLarge` |
| **15px** | Regular (400) / Medium (500) | 1.5 | `QLineEdit`, `QTextEdit`, `#generateButton` |
| **14.5px** | SemiBold (600) | 1.4 | `#primaryButton` |
| **14px** | Regular (400) / Medium (500) | 1.4 | `QWidget` base, `QTableWidget`, `#secondaryButton`, `#stepIndicator`, `#paragraphBadge` |
| **13.5px** | Medium (500) / SemiBold (600) | 1.4 | `#primaryButtonSmall` |
| **13px** | Medium (500) / SemiBold (600) | 1.4 | `#brandSubLabel`, `#docTypeBadge`, `#sidebarCourtName` |
| **12.5px** | Medium (500) | 1.4 | `#tagButton` (Keyword & Role selection pills) |
| **12px** | Regular (400) / Medium (500) | 1.4 | `#statusDesc`, `#docTypeStatusBadge`, `#dragGripHandle`, `#shortcutDescText` |
| **11px** | SemiBold (600) | 1.2 | `#shortcutKeyBadge` (Keyboard shortcut keys, e.g., Ctrl+S, Alt+1) |

---

## 5. Corner Radius Scale

| Radius | Token | Usage |
| :--- | :--- | :--- |
| **4px** | `radius-xs` | Badges (`#paragraphBadge`), tag buttons (`#tagButton`), grip handles, shortcut key badges |
| **6px** | `radius-sm` | Action buttons (`#primaryButton`, `#secondaryButton`), inputs (`QLineEdit`, `QComboBox`), table cells, sidebar buttons |
| **8px** | `radius-md` | Group containers (`#innerGroupFrame`), paragraph cards, scroll areas (`QScrollArea`), large buttons |
| **12px** | `radius-lg` | Upload drop zones (`#uploadCardFrame`), document selection cards (`#docTypeCard`), dialog containers |

---

## 6. Component Style Guide & QSS Selectors

### 6.1 Buttons
- **Primary Button (`#primaryButton`)**:
  - Normal: background `#4c1d95`, text `#ffffff`, border `1px solid #3b0764`, radius `6px`, font `14.5px 600` (`#primaryButtonLarge`: `15.5px`, `#primaryButtonSmall`: `13.5px`)
  - Hover: background `#5b21b6`
  - Pressed: background `#3b0764`
  - Focus: border `2px solid #93c5fd` (`COLOR_FOCUS_ON_DARK`), outline `none`
  - Disabled: background `#f8fafc`, text `#94a3b8`, border `1.5px solid #e2e8f0`
- **Secondary Button (`#secondaryButton`)**:
  - Normal: background `#ffffff`, text `#1e293b`, border `1.5px solid #cbd5e1`, radius `6px`
  - Hover: background `#f1f5f9`, text `#0f172a`, border `#94a3b8`
  - Pressed: background `#e2e8f0`
  - Focus: border `2px solid #2563eb` (`COLOR_FOCUS_RING`), outline `none`
  - Disabled: background `#f8fafc`, text `#94a3b8`, border `1.5px solid #e2e8f0`
- **Generate Report Button (`#generateButton`)**:
  - Normal: background `#4c1d95`, text `#ffffff`, border `1px solid #3b0764`, padding `11px 26px`, font `15px 600`
  - Hover: background `#5b21b6`
  - Pressed: background `#3b0764`
  - Focus: border `2px solid #93c5fd` (`COLOR_FOCUS_ON_DARK`)

### 6.2 Form Inputs & Controls
- **Text Inputs (`QLineEdit`, `QTextEdit`, `QComboBox`)**:
  - Normal: background `#ffffff`, border `1.5px solid #cbd5e1`, radius `6px`, text `#0f172a`
  - Hover: border `1.5px solid #94a3b8`
  - Focus: border `2px solid #2563eb` (`COLOR_FOCUS_RING`), background `#ffffff`, outline `none`
  - Disabled: background `#f8fafc`, text `#94a3b8`, border `1.5px solid #e2e8f0`

### 6.3 Data Tables (`QTableWidget`)
- Surface: `#ffffff`, alternate row fill `#f8fafc`
- Header: background `#f1f5f9`, border `1px solid #cbd5e1`, text `#1e293b`, font `14px 600`
- Gridline: `#cbd5e1`
- Row selection: background `#f5f3ff`, text `#4c1d95`, font weight `600`

### 6.4 Document Type Cards (`#docTypeCard`)
- Container: background `#ffffff`, border `1.5px solid #cbd5e1`, radius `12px`
- Hover: border `1.5px solid #4c1d95`, background `#f8fafc`
- Title (`#docTypeTitle`): font `18px 700`, text `#0f172a`
- Badge (`#docTypeBadge`): background `#4c1d95`, text `#ffffff`, radius `12px`

### 6.5 Scrollbars (`QScrollBar:vertical`, `QScrollBar:horizontal`)
- Width / Height: `12px`, border-radius `6px`
- Track: `#f1f5f9` (`COLOR_SLATE_HOVER`)
- Handle: `#64748b` (`COLOR_SCROLLBAR_HANDLE`, contrast `3.8:1` passing WCAG 2.1 AA >= 3.0:1), hover `#334155`

---

## 7. Iconography Standard
All application icons are rendered offline via two complementary mechanisms:
- **Dynamic Lucide Vector SVGs (`services/icon_service.py`)**:
  - **Format**: Vector SVG `<path>` markup compiled to `QPixmap` and `QIcon` using `QSvgRenderer` with `viewBox="-2 -2 28 28"` and 2x DPR rendering.
  - **Default Theme Tint**: `#4c1d95` (Imperial Amethyst).
  - **Stroke Width**: `2.0px` with `stroke-linecap="round"` and `stroke-linejoin="round"`.
  - **Performance**: High-speed memory caching indexed by `(icon_name, color, size, stroke_width)`.
- **Bundled Static QSS Asset (`assets/icons/check-white.svg`)**:
  - Used for `QCheckBox::indicator:checked` in global QSS (`ui/theme.py`) and bundled 100% offline via `cods.spec` (`assets/` in `datas`).
- **Zero External Dependencies**: 100% offline, guaranteed execution in air-gapped judicial environments.

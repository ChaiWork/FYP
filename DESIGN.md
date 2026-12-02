# CareBeacon — Design System (`DESIGN.md`)

## Mode & Visual Direction
- **Mode**: **Operate** — CareBeacon is a calm, trustworthy, high-clarity health monitoring workspace for older adults (mobile) and family caregivers (desktop/tablet/mobile web). Familiarity, legibility, and clinical restraint outrank decoration.
- **Aesthetic**: Warm Clinical Daylight — crisp white cards resting on a warm alabaster canvas, anchored by deep maritime navy navigation and restrained semantic risk tokens. Zero neon, zero dark-mode-by-default, zero glassmorphism, zero decorative gradients.

## Color Tokens
| Token | Hex | Usage |
|---|---|---|
| `--bg-canvas` | `#F6F7F4` | Main page / scaffold background |
| `--bg-surface` | `#FFFFFF` | Cards, panels, tables, modals |
| `--bg-subtle` | `#EEF1EC` | Muted containers, table headers, baseline corridor track |
| `--border-default` | `#E2E6DF` | `1px` structural card & divider borders |
| `--brand-navy` | `#10233E` | Caregiver sidebar rail, primary buttons, mobile app bar |
| `--brand-navy-hover` | `#1A355B` | Interactive hover state on primary actions |
| `--text-primary` | `#1A2433` | Headings, metric values, primary labels (WCAG AAA on white) |
| `--text-secondary` | `#526072` | Units, timestamps, helper copy (WCAG AA on white) |
| `--risk-low-ink` | `#1B7A6E` | Low (Fit) icon, text, accent |
| `--risk-low-bg` | `#E8F5F1` | Low (Fit) badge/banner fill |
| `--risk-low-border` | `#99D5C9` | Low (Fit) badge/banner border |
| `--risk-mod-ink` | `#9A4D08` | Moderate (Unfit) icon, text, accent |
| `--risk-mod-bg` | `#FEF3C7` | Moderate (Unfit) badge/banner fill |
| `--risk-mod-border` | `#F59E0B` | Moderate (Unfit) badge/banner border |
| `--risk-high-ink` | `#B91C1C` | High (Emergency) icon, text, accent |
| `--risk-high-bg` | `#FEE2E2` | High (Emergency) badge/banner fill |
| `--risk-high-border` | `#DC2626` | High (Emergency) badge/banner border |

## Typography & Accessibility
- **Font Family**: `'Source Sans 3', system-ui, -apple-system, sans-serif` across web and mobile.
- **Numeric Discipline**: `font-variant-numeric: tabular-nums` on every vital reading, timestamp, delta, and table cell so numbers align vertically without jitter.
- **WCAG 2.1 Level AA**: Minimum `4.5:1` text contrast; risk status is **always** communicated with **icon + text label + color**, never color alone.
- **Touch Targets**: Minimum `48dp` (and `56dp` for primary actions/navigation) on Flutter mobile for older adults.

## Signature Component: `BaselineRangeTrack`
Every metric card and detail view includes a calm horizontal `BaselineRangeTrack` showing:
1. The full metric scale track (`#EEF1EC`).
2. The user's **30-day personal baseline corridor** (`mean ± 1 SD`, `#CBE4DD` or `#D5DCE6`).
3. A vertical tick for the **30-day personal mean**.
4. A high-contrast marker dot for the **latest measurement** colored by its status relative to the baseline/reference range.

## Motion & States
- Transitions: `150ms–200ms ease-out` for state changes only (no gratuitous page-load choreography).
- Loading states: Structural skeleton placeholders matching card geometry (no centered spinners).
- Empty states: Actionable guidance (e.g., how to pair via code or sync Health Connect).

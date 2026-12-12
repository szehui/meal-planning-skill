---
name: meal-planning
description: "Use when the user wants to plan meals for the week. Generates a dinner plan with recipes sourced from the web and a smart consolidated grocery list grouped by store section. Trigger on: meal plan, weekly dinners, what should I cook, grocery list for the week, plan meals."
version: 1.3.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [meal-planning, recipes, grocery-list, cooking, food, productivity]
    related_skills: [web-research]
---

# Meal Planning

Generate a weekly dinner plan with recipes sourced from the web and a smart consolidated grocery list.

## When to Use

- User says "meal plan", "plan dinners", "what should I cook this week", "grocery list for the week"
- User provides dietary prefs, exclusions, cuisine preferences, cooking time limits, or serving sizes
- User wants a grocery list derived from planned meals

**Don't use for:** restaurant recommendations, nutrition tracking, single-recipe lookups (just search directly).

## Input Parameters

Collect these from the user (ask only what's missing — infer sensible defaults). **Stored standing preferences live in the data directory (see [Data Directory](#data-directory--portability)) — load `preferences.md` first; it is AUTHORITATIVE and overrides this skill's defaults, not merely a source of defaults.** A per-request instruction overrides a stored preference.

| Parameter | Default | Example |
|---|---|---|
| Location | Richmond, VA | Zip code or city |
| Number of days | 7 | 5 |
| Meals per day | dinner only | — |
| Dietary restrictions | none | vegetarian, gluten-free, nut-free |
| Ingredient exclusions | none | no mushrooms, no fish |
| Cuisine preferences | any | Italian, Asian, Mexican |
| Max cooking time | none | 30 minutes |
| Serving size | 2 adults | 4 (2 adults + 2 kids) |
| Vegetarian preference | mostly (≤1 meat recipe per set) | mostly / strict / no |
| Minimum servings | 4 | 6 |
| Quick-prep night (at least one recipe) | yes, ≤20 min prep | yes / no |
| Holds well after cooking (staggered dining) | yes | yes / no |

## Data Directory & Portability

Persistent state lives **outside** the skill, in a data directory. Default:
`~/personal-wiki/projects/recipe-planner/` — override with the `RECIPE_PLANNER_ROOT`
environment variable (read by `scripts/update_history.py`).

> **`preferences.md` is the authority, not this skill.** The Friday cron (job `6510da0ff52b`)
> loads that file directly and its prompt defers to it. Editing SKILL.md alone will NOT change
> cron behavior — a preference change must land in `preferences.md`. Authority order:
> `preferences.md` → the session instruction → this skill → the cron prompt.
>
> **Two-clone hazard:** `~/personal-wiki` and `~/wiki` are separate clones of the *same* repo
> (`szehui/personal-wiki.git`). The cron reads `~/personal-wiki/...`. An edit made only in
> `~/wiki/...` is invisible to the cron and silently does nothing. Edit `~/personal-wiki` first,
> then sync the other clone.

| File | Purpose |
|---|---|
| `preferences.md` | Standing dietary prefs, portion/sodium/weather rules. Load first. |
| `cooked-history.json` | Source of truth: accepted recipes, ratings, repeat-avoidance. |
| `cooked-history.md` | Human-readable weekly log. |
| `rejected-recipes.md` | Permanent excludes (hard-skipped forever). |
| `pantry-inventory.md` | What's actually on hand (subtracted from the grocery list). |

On first use, seed these from the repo's `examples/` directory or let
`scripts/update_history.py` create the history files. The skill ships with no user data.
`scripts/meal_weather.py` defaults to Glen Allen / Richmond, VA coordinates — pass
`--place "City, ST"` (or `--lat`/`--lon`) for another location.

## Pipeline

### Phase 0: Fetch the Weather (if weather-aware plan requested)

Fetch the 7-day forecast for the location (default Richmond, VA) via Open-Meteo. Quickest path: run `scripts/meal_weather.py --days 7` (bundled, stdlib-only) — it fetches AND classifies each day, printing a date → class → meal-bias table (add `--json` for machine-readable output). Alternatively use the `local-weather` skill or `~/.hermes/scripts/fetch_weather.py` for raw data and classify against `references/weather-rules.md` yourself. After editing the classifier, re-run `scripts/test_meal_weather.py`. If data is unavailable, proceed with a standard plan and say so.

### Phase 1: Build the Meal Plan

1. **Construct search queries** combining cuisine prefs + dietary restrictions + weather cue (from `references/weather-rules.md`) + "dinner recipe". Make 2–3 queries for variety.
2. **Search in parallel** using `web_search`. Target 2–3 recipes per day needed.
3. **Extract recipes** using `web_extract`. High-authority sources now extract cleanly: NYT Cooking, Serious Eats, Bon Appétit, America's Test Kitchen, plus WordPress food blogs (The Woks of Life, Cookie and Kate, Minimalist Baker, Smitten Kitchen). All carry JSON-LD recipe schema. Capture nutrition facts where available (calories, sodium per serving).
4. **Select recipes** — one per day, maximizing variety (no duplicate cuisines on consecutive days, vary protein sources). Sze's standing preference is "mostly vegetarian": default the set to vegetarian, and allow at most ONE meat recipe in the whole weekly set. Match each day's weather classification to the meal category where possible.
5. **Validate** each recipe against exclusions, cooking time constraints, minimum servings (≥ 4), and sodium limits. If a recipe violates a constraint, search for a replacement.
6. **Verify nutrition** — for each selected recipe, confirm nutrition facts are present and sodium is within an acceptable tier (see `references/nutrition-sodium-rules.md`): ≤800 mg/serving acceptable; 800–1200 mg acceptable only with low-sodium swaps; >1200 mg reject unless user overrides. Flag recipes missing nutrition data for review.
7. **Scheduling fit** — if a quick-prep / staggered-dining night is flagged (e.g., busy Monday, not everyone eating at once): ensure at least one recipe that week has prep ≤ 20 min AND holds well sitting warm 1–2 hours (soups, stews, braises — not fried/creamy items that break or overcook). Tag it on the plan and slot it on the busy night. Judge by active hands-on prep (chopping, opening cans, mashing), not total time — recipes often publish only total time, and a 25-min-total blended soup is ~5 min of active prep and still clears the bar.

**Recipe selection criteria:**
- Must match ALL dietary restrictions and exclusions
- Must be within cooking time limit (if specified)
- Must meet minimum servings (≥ 4 portions)
- Diet gate: "mostly vegetarian" = the set is vegetarian except for at most one meat recipe
- Prefer recipes that publish nutrition facts (calories, sodium per serving)
- Match the day's weather classification where possible (see `references/weather-rules.md`)
- **Quick-prep nights: at least one recipe with prep ≤ 20 min that holds well after cooking**
- Prefer recipes with overlapping ingredients (reduces grocery list)
- Vary cooking methods (bake, stir-fry, slow cook, one-pot, grill)
- No repeat recipes within the plan

### Phase 2: Generate the Grocery List

1. **Extract ingredients** from each selected recipe. Parse quantities and units.
2. **Consolidate** — merge identical/similar ingredients across recipes (see `references/ingredient-consolidation.md`).
3. **Categorize** by store section (see `references/store-sections.md`).
4. **Subtract pantry staples** — items the user likely already has (see `references/pantry-staples.md` and the data directory's `pantry-inventory.md`). Mark these as "(pantry — check if needed)" rather than omitting entirely.
5. **Scale quantities** based on serving size vs. recipe's default yield.

### Phase 3: Output

Present in this order:

```
## Weekly Meal Plan

**Day 1 (Monday):** [Recipe Name](url)
- Prep: X min | Cook: Y min | Serves: Z (must be ≥ 4)
- Nutrition: ~N calories, ~N mg sodium per serving — acceptable / flagged
- Schedule: [quick-prep ≤20 min / holds well after cooking] — tag when applicable
- Weather: High NN°F, [condition] — [one-line reason it fits]
- Notes: any modifications for dietary prefs

**Day 2 (Tuesday):** [Recipe Name](url)
...

## Grocery List

### Produce
- [quantity] [ingredient] *(for: Recipe A, Recipe B)*
- [quantity] [ingredient] *(for: Recipe C)*

### Meat & Seafood
...

### Dairy & Eggs
...

### Pantry / Dry Goods
- [quantity] [ingredient] *(for: Recipe A)* **(pantry — check if needed)**

### Other
...

### Sources
- [Recipe Name](url)
- [Recipe Name](url)
```

### Phase 4: Post the plan as a proposal, not a commitment

Present the plan + grocery list to the user (Discord home channel). Mark it as a **proposal**. The user replies with which recipes they will actually try during the week — accepted recipes are recorded in `cooked-history.json` with `status: accepted`; unaccepted recipes stay out of history.

### Phase 5: Feedback gate before next run (Friday 10:00 am cron)

Before generating a new weekly plan:

1. Load `cooked-history.json`. Find recipes with `status: accepted` from the previous run that have no `user_rating`.
2. **If any exist, pause.** Ask the user for feedback on those accepted recipes (rating 1–5, notes, whether they'd cook again) **before** suggesting a new set.
3. Only after feedback is recorded (or the user explicitly opts out) proceed with the new proposal.

Feedback captured:
- `user_rating` (1–5), `cooked_again` (yes/no/maybe), `notes` (modifications, sodium after swaps, timing issues)
- `cooked_again: no` → add recipe URL to `rejected-recipes.md` (hard exclude forever)
- `cooked_again: yes` → note as a repeat-safe favorite

## Weekly Cron

**Fridays at 10:00 am ET.** Job generates the coming week's proposal and posts to the delivery channel (e.g. Discord home channel).

- Input: `preferences.md` + `cooked-history.json` + latest weather forecast.
- Output: proposal message + append pending plan to `cooked-history.md`.
- Failure handling: if weather/extraction fails, post what it has + note the gap rather than shipping a bad plan.

**Job wiring (required — without this the Phase 5 gate deadlocks):**
- **Enable the `web` and `terminal` toolsets on the job.** A cron run is a fresh agent session with no chat context; without these it cannot search, extract, or run the scripts.
- **Run `scripts/update_history.py pending` FIRST.** If it prints anything other than `none`, list those recipes, ask for ratings, and **stop** — do not generate a new proposal that run.
- **Make delivery continuable (`attach_to_session: true`).** The gate asks a question and stops; the answer arrives as a normal chat reply. A fire-and-forget cron has no listener for it, so the loop never resumes. Create the job from the target thread with continuation on.
- **The cron prompt must be fully self-contained** — spell out paths, the pending-check-first rule, the exclude-set commands (`update_history.py recent --weeks 4` plus `rejected-recipes.md`), and "record accepted only after the user confirms."
- Acceptance is recorded in chat, not by the cron: the job only proposes; the user's reply is what triggers `update_history.py accept`.

## Recipe Extraction Notes

- **High-authority sources extract cleanly via `web_extract`**: NYT Cooking, Serious Eats, Bon Appétit, America's Test Kitchen. Full ingredient lists, yields, times, and steps come through. Prefer these for quality when a trusted source is wanted.
- **Verify a source on a DETAIL page, not its homepage, before trusting or discarding it.** A homepage returns only nav/marketing blurbs; the recipe-detail URL is what exposes the full ingredient list and steps. Judging a source by its homepage alone can make a working site look empty (or a dead one look fine).
- **WordPress food blogs** (The Woks of Life, Cookie and Kate, Minimalist Baker, Smitten Kitchen): `web_extract` works well. These sites embed JSON-LD recipe schema.
- **If `web_extract` fails or returns only nav/consent boilerplate**: Try the browser tools (`browser_navigate` → `browser_snapshot(full=true)` or the `bladebro`/`donsetch` MCP browser tools) to get rendered content. Bon Appétit in particular serves a large cookie-consent block — the recipe still follows it in the extracted text.
- **`web_extract` truncates long recipe pages (head+tail), and the recipe card / nutrition panel often falls in the omitted middle.** The full clean text is saved to a cache file whose path the tool prints (`.../cache/web/<host>-<hash>.md`); `search_files` that file for `Servings|Sodium|Calories` to recover yield and sodium — Serious Eats shows `Servings Per Recipe N` and `Sodium Xmg`, NYT shows a per-serving "Nutritional Information" panel.
- **Always preserve recipe URLs** in the Sources section.

## Common Pitfalls

1. **Not checking exclusions against full ingredient list** — always scan the complete ingredient list, not just the recipe title. "Coconut chicken curry" contains coconut even if the user only said "no fish".
2. **Forgetting to scale quantities** — if a recipe serves 4 and you need 6, scale all ingredients by 1.5x.
3. **Over-consolidating ingredients** — "red onion" and "onion" should be consolidated, but "fresh basil" and "dried basil" should not.
4. **Missing hidden ingredients** — recipes often call for oil, salt, pepper, garlic in the instructions but not the ingredient list. Add these manually.
5. **Too many search queries** — 3–5 well-crafted queries beat 15 overlapping ones. Use parallel `web_search` calls.
6. **Not preserving source URLs** — every recipe in the plan must have a traceable URL in the Sources section.
7. **Ignoring the weather** — if a weather-aware plan was requested, don't pick a heavy stew for an 85°F day or a cold salad for a 40°F day. Rain/snow overrides temperature. Respect user exclusions over weather cues.
8. **Weather data unavailable** — proceed with a standard plan and note it; don't fabricate a forecast.
9. **Assuming sodium is acceptable without checking** — always pull nutrition facts and verify per-serving sodium against the tier before finalizing.
10. **Recommending recipes under 4 servings** — filter out recipes that don't meet the minimum portion count unless the user explicitly allows it.
11. **Missing the quick-prep night** — if a busy night is flagged, don't ship a plan without at least one ≤20-min-prep, holds-well recipe tagged for it.

## Verification Checklist

- [ ] Every recipe matches all dietary restrictions and exclusions
- [ ] Every recipe meets minimum servings (≥ 4 portions)
- [ ] Diet gate respected (mostly vegetarian = ≤1 meat recipe in the set)
- [ ] Nutrition facts present and sodium verified as acceptable for every recipe
- [ ] If weather-aware was requested: forecast classifies each day and meals match (cold→warm food, hot→light food, rain→comfort)
- [ ] Quick-prep night covered: at least one recipe with prep ≤20 min that holds well after cooking
- [ ] No consecutive days have the same cuisine type
- [ ] Grocery list is consolidated (no duplicate ingredients)
- [ ] Grocery list is categorized by store section
- [ ] Pantry staples are marked, not silently dropped
- [ ] Quantities are scaled to serving size
- [ ] Every recipe has a source URL
- [ ] Output fits in a single Discord message (or split into 2 if needed — meal plan first, grocery list second)

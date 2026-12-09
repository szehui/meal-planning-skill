# Meal Planning Skill

A [Hermes Agent](https://hermes-agent.nousresearch.com/docs) skill that plans a week of
dinners and produces a consolidated grocery list — with weather-aware recipe selection,
nutrition/sodium verification, and a feedback-driven repeat-avoidance loop.

It is a **prompt/procedure skill** (`SKILL.md`) plus a few small **stdlib-only Python
scripts** (weather classification + history management). There are no third-party
packages and no API keys.

> **Design stance:** the weekly plan is a *proposal*, not a commitment. The user replies
> with which recipes they'll actually cook; only those are recorded, and the next run
> asks for feedback on them before suggesting a new set.

---

## What it does

- **Weather-aware** — classifies each day of the 7-day forecast (cold / cool / mild /
  warm / hot / rainy / snowy) and biases meal types to match. Rain/snow overrides
  temperature.
- **Diet-aware** — honours vegetarian preference, exclusions, and cooking-time limits.
- **Portion-aware** — filters to recipes that make ≥ 4 servings.
- **Nutrition/sodium-verified** — reads published nutrition facts and applies tiers
  (≤800 mg/serving acceptable; 800–1200 mg only with low-sodium swaps; >1200 mg reject).
- **Busy-night aware** — guarantees at least one ≤20-min-prep recipe that holds warm for
  1–2 h, slotted on the busy night (e.g. Monday, staggered dinner times).
- **Smart grocery list** — consolidates duplicate ingredients across recipes, groups by
  store section, subtracts pantry staples (marks them "check pantry"), and scales to
  your serving count.
- **Remembers** — tracks accepted recipes, ratings, and permanent rejects so it stops
  repeating the same meals and never re-suggests a dud.

---

## Repository layout

```
SKILL.md                     # the Hermes skill (procedure/prompt)
references/
  weather-rules.md           # forecast → meal-class mapping + thresholds
  nutrition-sodium-rules.md  # sodium tiers + standard low-sodium swaps
  ingredient-consolidation.md# dedupe + quantity math across recipes
  store-sections.md          # grocery-list section order + edge cases
  pantry-staples.md          # what to assume is on hand
scripts/
  meal_weather.py            # fetch + classify Open-Meteo forecast (no API key)
  update_history.py          # accept / rate / reject / pending / recent
  test_meal_weather.py       # 12 classification tests
  test_update_history.py     # 4 history-flow tests
examples/                    # TEMPLATES — copy into your data dir, then edit
  preferences.example.md
  cooked-history.example.json
  rejected-recipes.example.md
  pantry-inventory.example.md
  sample-week-plan.md        # a full worked example output
```

The skill reads/writes **state outside its own directory** in a *data directory*
(default `~/personal-wiki/projects/recipe-planner/`, override with `RECIPE_PLANNER_ROOT`).
That keeps `SKILL.md` + scripts shareable while your history stays private.

---

## Install

1. Put this directory where Hermes discovers skills, e.g.:

   ```
   ~/.hermes/skills/productivity/meal-planning/
   ```

   (Copy at least `SKILL.md`, `references/`, and `scripts/`. `examples/` and `README.md`
   are harmless to include but not required at runtime.)

2. Create your data directory and seed it from the templates:

   ```
   export RECIPE_PLANNER_ROOT="$HOME/personal-wiki/projects/recipe-planner"
   mkdir -p "$RECIPE_PLANNER_ROOT"
   cp examples/preferences.example.md "$RECIPE_PLANNER_ROOT/preferences.md"
   cp examples/cooked-history.example.json "$RECIPE_PLANNER_ROOT/cooked-history.json"
   cp examples/rejected-recipes.example.md "$RECIPE_PLANNER_ROOT/rejected-recipes.md"
   cp examples/pantry-inventory.example.md "$RECIPE_PLANNER_ROOT/pantry-inventory.md"
   ```

   (If you leave `RECIPE_PLANNER_ROOT` unset, the scripts default to that same path.)

3. Edit `preferences.md` — set your location, diet, exclusions, and busy night.

4. In Hermes, trigger it: *"plan meals for the week"*.

You can also run the scripts standalone:

```
python3 scripts/meal_weather.py --place "Denver, CO"          # 7-day classified forecast
python3 scripts/meal_weather.py --json                        # machine-readable
RECIPE_PLANNER_ROOT=~/recipes python3 scripts/update_history.py pending
```

---

## Toolset dependencies

This is a Hermes Agent skill; the following are what it assumes at runtime. If you port
it elsewhere, reproduce these capabilities.

| Dependency | Why it's needed | Notes |
|---|---|---|
| **`web` toolset** (`web_search`, `web_extract`) | Recipe discovery + full-page extraction (ingredients, yield, times, nutrition). | Required. If `web_extract` is unavailable or returns boilerplate, a JS-rendering **browser** tool is the fallback (Hermes `bladebro`/`donsetch` MCP or `browser_navigate`/`browser_snapshot`). |
| **`terminal` toolset** | Runs `meal_weather.py` and `update_history.py`. | Required for weather + history. Could be replaced by equivalent HTTP calls / file edits. |
| **Python 3.8+** | The two scripts. | **Standard library only** (`urllib`, `json`, `argparse`, `datetime`). No `pip install`. |
| **Network egress** to `api.open-meteo.com` and `geocoding-api.open-meteo.com` | Weather forecast + geocoding. | No API key. If blocked, pass `--lat`/`--lon` and classify from a cached forecast, or skip weather. |
| **File write** to the data directory | Persist history / rejects / pantry. | `update_history.py` creates the directory and files on demand. |
| **Cron scheduler** (Hermes `cronjob_manage`) — *optional* | The weekly Friday job. | Only if you want it automated. See below. |
| **A delivery channel** (Discord/Telegram/etc.) — *optional* | Where the cron posts the proposal. | The skill itself is channel-agnostic. |

### If you automate it with cron

The bundled weekly job runs **Fridays 10:00 am** and has two non-obvious requirements:

1. **Enable the `web` + `terminal` toolsets on the job** — a cron run is a fresh agent
   session with no chat context; without those toolsets it can't search, extract, or run
   the scripts.
2. **Make delivery continuable (`attach_to_session: true`).** The feedback gate works by
   *asking a question and stopping* — the answer arrives as a normal chat reply. A
   fire-and-forget cron has no listener for that reply, so the gate deadlocks. Creating
   the job from the target thread with continuation on is what makes the reply land in
   the job's context.

In Hermes you can re-create it roughly like:

```
schedule: 0 10 * * 5   (timezone: America/New_York)
skills:   ["meal-planning"]
toolsets: ["web", "terminal"]
deliver:  <your thread>   ; attach_to_session: true
```

---

## How the pipeline works

| Phase | Action |
|---|---|
| **0 · Weather** | `meal_weather.py --days 7` → per-day class + meal bias. |
| **1 · Plan** | Search → extract → select one recipe/day honoring diet, weather, ≥4 servings, sodium tiers, and the quick-prep rule; verify nutrition; vet sodium. |
| **2 · Grocery list** | Extract ingredients → consolidate → group by store section → subtract pantry → scale. |
| **3 · Output** | Plan → grocery list → sources, in that order. |
| **4 · Propose** | Post as a **PROPOSAL**; ask which recipes the user will actually try. |
| **5 · Feedback gate** | Next run: if accepted recipes have no rating, **ask for them first** (and stop) before planning. Ratings feed repeat-avoidance + permanent rejects. |

See `examples/sample-week-plan.md` for a full worked output.

---

## Implementation pitfalls

Hard-won gotchas — read these before you trust a run.

**Extraction**
1. **`web_extract` truncates long pages head+tail, and the recipe card / nutrition panel
   often lands in the omitted middle.** The full clean text is cached to a file the tool
   prints; `search_files` it for `Servings|Sodium|Calories` to recover yield and sodium.
   Serious Eats shows `Servings Per Recipe N` / `Sodium Xmg`; NYT has a per-serving
   "Nutritional Information" panel.
2. **Judge a source on a recipe *detail* page, not its homepage.** A homepage is nav +
   marketing; it can make a working site look empty (or a dead one look fine).
3. **Bon Appétit prepends a large cookie-consent block** — the recipe still follows it in
   the extracted text; don't treat the consent text as "no recipe."
4. **Preserve every source URL** in the plan — no untraceable recipes.

**Weather**
5. **A high precipitation probability alone must NOT mean "rainy."** Require a *wet-sky
   weather code* (overcast / drizzle / rain / showers / storm). A clear sky with high
   precip is contradictory data → defer to temperature. (This was a real operator-
   precedence bug — the classifier originally let `precip_prob` override the sky code.)
6. **Rain/snow override temperature.** A rainy 60°F day still leans comfort food, not
   light grilled fare.
7. **Don't fabricate a forecast** — if the API fails, fall back to a standard plan and say
   so.

**Nutrition / sodium**
8. **Most soups and chilis publish 800–1200 mg/serving** — prefer *low-sodium swaps*
   (low-sodium broth, rinsed beans, low-sodium soy, halve added salt) over outright
   rejection. Reject only >1200 mg.
9. **Check the full ingredient list, not the title** — "coconut curry" contains coconut
   even if the user only said "no fish."
10. **Hidden ingredients** — oil, salt, pepper, garlic often appear in the *steps*, not the
    ingredient list. Add them to the grocery list manually.

**Scheduling**
11. **Judge the quick-prep recipe by ACTIVE prep, not total time.** A 25-min-total blended
    soup is ~5 min of hands-on work and still clears the ≤20-min bar; a "15-minute" dish
    that needs constant stirring may not. And it must *hold warm 1–2 h* — soups, stews,
    braises; not fried dishes or cream sauces that break, not noodles that go soggy.

**Feedback loop / cron**
12. **A cron run cannot block on a user reply.** The gate *asks and stops*; the user
    answers in chat. The job must be created with `attach_to_session: true` (continuable)
    or the question has no listener and the loop stalls.
13. **Cron prompts must be fully self-contained** — fresh session, no chat context. Spell
    out paths, the `pending`-check-first instruction, the exclude-set commands, and the
    "record accepted only after the user confirms" rule in the prompt itself.
14. **If the user never answers the feedback request, the gate keeps asking and never
    plans.** That's intentional (ask-before-suggest), but call it out so it isn't
    mistaken for a stuck job.

**Data**
15. **The data dir must be writable.** Default is a personal-wiki path — set
    `RECIPE_PLANNER_ROOT` or ensure it exists. `update_history.py` creates files on demand.
16. **`meal_weather.py` defaults to Glen Allen / Richmond, VA.** Pass `--place`/`--lat`/
    `--lon` for anywhere else.
17. **Don't silently drop pantry items** — mark "pantry — check if needed" so the user
    can decide.

---

## Tests

```
cd scripts
python3 test_meal_weather.py      # 12 weather-classification cases
python3 test_update_history.py    # 4 history-flow cases (runs against temp dirs)
```

Both suites are self-contained (`__main__` runner, no pytest needed) and exit non-zero on
failure.

---

## License

MIT — see `LICENSE`.

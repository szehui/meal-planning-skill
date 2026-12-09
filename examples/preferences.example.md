# Recipe Planner — Stored Preferences (TEMPLATE)

Standing defaults the skill loads at the start of every run. Copy this file into your
data directory (default `~/personal-wiki/projects/recipe-planner/preferences.md`) and
edit it. A per-request instruction always overrides these.

## Diet
- **Vegetarian preferred** (eggs and dairy are fine unless a run says otherwise).
- Keep it plant-forward: legumes, mushrooms, whole grains, vegetables. Avoid faux-meat reliance.
- Allergies / hard exclusions: _add yours (e.g. peanuts, shellfish, mushrooms)_.

## Portions
- **Minimum 4 servings per recipe.** Big-batch cooking; leftovers are welcome.

## Nutrition & sodium
- **Prefer recipes that publish nutrition facts** (calories + sodium per serving).
  If a great recipe has no nutrition panel, flag it rather than silently accepting it.
- **Sodium tiers (per serving):**
  - Acceptable: ≤ 800 mg — use freely.
  - Moderate: 800–1200 mg — acceptable *only* with low-sodium swaps
    (low-sodium broth, low-sodium soy sauce, rinsed canned beans, less added salt).
  - Reject: > 1200 mg — skip unless the user explicitly overrides.

## Weather
- Weather-aware planning **on by default**. Location: _your city / zip_.

## Scheduling
- Busy / staggered-eating nights: _e.g. Monday_. Every weekly plan must include at least
  one recipe with **prep ≤ 20 min** that **holds well warm for 1–2 hours** (soups, stews,
  braises — not fried dishes or cream sauces that break, not noodles that go soggy).
  Slot it on the busy night.

## History & feedback loop
- Proposals are **proposals, not commitments**. The user replies with which recipes they'll
  actually try; only those are recorded as `accepted` in `cooked-history.json`.
- The weekly run checks for accepted recipes with no rating and, if any exist, **asks for
  feedback before suggesting a new set** (it stops instead of planning that run).
- Ratings drive repeat-avoidance: 4-week lookback hard-exclude, permanent rejects when
  "cook again = no" (appended to `rejected-recipes.md`).

## Variety
- No repeat cuisine on consecutive days.
- No repeat recipe within the same week.

## Source preference
- High-authority first: NYT Cooking, Serious Eats, America's Test Kitchen, Bon Appétit
  (all verified extractable via `web_extract`). WordPress food blogs as fallback.

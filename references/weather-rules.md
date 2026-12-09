# Weather-to-Meal Mapping Rules

Purpose: bias the weekly dinner plan toward meals that match the week's weather so the user isn't cooking a heavy pot roast on an 85°F evening or a cold salad on a 35°F night.

## Data Source

Open-Meteo 7-day forecast for Richmond, VA (lat 37.5407, lon -77.4360), timezone America/New_York.

- Script: `~/.hermes/scripts/fetch_weather.py` (writes `~/.hermes/weather/forecast.md`)
- Or fetch directly via the Open-Meteo API endpoint documented in the `local-weather` skill.
- No API key needed.

## Day Classification (per planned dinner day)

| Condition | Threshold | Meal Bias | Example Dish Types |
|-----------|-----------|-----------|-------------------|
| Cold | High < 50°F | Soups, stews, roasts, braises, baked pasta | Red lentil soup, beef stew, chicken pot pie, lasagna |
| Cool | High 50–65°F | Casseroles, sheet-pan, one-pot, warm bowls | Chicken and rice bake, chili, roasted veg + sausage |
| Mild | High 65–80°F | Stir-fry, tacos, pasta, grain bowls | Beef stir-fry, shrimp tacos, pesto pasta |
| Warm | High 80–85°F | Grilled, light, quick-cook | Grilled fish, chicken salad, veggie wraps |
| Hot | High > 85°F | No-cook, cold, minimal heat | Gazpacho, caprese sandwich, cold noodles, salads |
| Rainy | Precip ≥ 40% **and** wet sky code (overcast/drizzle/rain/showers/storm) | Comfort food, baked, slow-cook | Mac and cheese, chicken pot pie, baked ziti |
| Snow/Icy | Weathercode ≥ 71 | Heavy comfort, long-cook stews | Beef bourguignon, split pea soup, pot roast |

Rain/snow overrides temperature: on a rainy 60°F day, still bias toward comfort food rather than light grilled fare.

## Search Query Adjustment

Append a weather cue to each day's recipe search query so results match:

- Cold: `soup OR stew OR roast OR comfort food dinner`
- Hot: `salad OR grilled OR no-cook OR light dinner`
- Rainy: `comfort food dinner OR baked casserole OR slow cooker`
- Mild/default: `easy weeknight dinner`

Do NOT add weather terms when the user has explicitly excluded a category (e.g., user said "no soup" → don't add soup even on cold days).

## Output Annotation

For each planned meal, add a one-line weather rationale:

- **Day 3 (Thursday):** [Recipe Name](url) — High 42°F, clear. Chosen because cold weather suits a soup.

If weather data is unavailable, proceed with normal recipe selection and note `(weather data unavailable — standard plan)` rather than failing.

## Edge Cases

- **Multi-day cold snap:** cluster soup/stew recipes on consecutive cold days but don't repeat the same recipe.
- **Weekend vs weekday:** weekends can handle longer cook times (roasts, braises) even in mild weather; weekdays should respect the max cooking time constraint.
- **No forecast for the full 7 days:** plan what days are covered, fall back to unconstrained selection for the rest.

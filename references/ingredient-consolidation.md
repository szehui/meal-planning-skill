# Ingredient Consolidation Rules

## Consolidation Logic

When merging ingredients across multiple recipes:

### Step 1: Normalize
- Convert to lowercase
- Strip preparation notes: "diced onion" → "onion", "minced garlic" → "garlic"
- Standardize units: "1 tablespoon" = "1 tbsp" = "1 Tbsp", "1 teaspoon" = "1 tsp"
- Convert to common unit where possible: "16 oz" → "1 lb", "4 cups" → "1 quart"

### Step 2: Match
**Consolidate (same line item):**
- "onion" + "onion" → combine quantities
- "olive oil" + "extra virgin olive oil" → "olive oil"
- "bell pepper" + "red bell pepper" → keep the more specific one if quantities differ significantly
- "garlic" + "garlic cloves" → "garlic cloves"
- "soy sauce" + "low-sodium soy sauce" → "soy sauce" (note: low-sodium in parens)

**Do NOT consolidate:**
- "fresh basil" vs "dried basil" (different ingredients)
- "red onion" vs "yellow onion" (different ingredients)
- "butter" vs "olive oil" (different ingredients)
- "chicken breast" vs "chicken thighs" (different cuts)
- "white rice" vs "brown rice" vs "jasmine rice" (different types)
- "all-purpose flour" vs "bread flour" vs "cake flour"

### Step 3: Sum Quantities
- Same unit: add directly (2 tbsp + 1 tbsp = 3 tbsp)
- Different units: convert to smallest unit, add, then convert back for readability
  - 1 cup + 8 tbsp → 1 cup + 0.5 cup → 1.5 cups
  - 1 lb + 8 oz → 1 lb + 0.5 lb → 1.5 lb
- Count-based: "3 cloves" + "2 cloves" = "5 cloves"
- "To taste" / "as needed" items: list once as "to taste"

### Step 4: Annotate
For each consolidated item, note which recipes use it:
- "3 tbsp olive oil *(for: Stir Fry, Pasta, Salad Dressing)*"

## Edge Cases

- **"1 bunch"** — keep as "bunch" unless you can convert (1 bunch cilantro ≈ 1 cup chopped)
- **"1 can"** — note the can size: "1 can (14 oz) diced tomatoes"
- **"1 package"** — note the package size: "1 package (14 oz) firm tofu"
- **"divided"** — "2 tbsp olive oil, divided" means used in multiple steps of the same recipe. Still counts as 2 tbsp total for that recipe.
- **Garnish items** — "garnish: cilantro" still goes on the grocery list
- **Optional ingredients** — include them, mark with "(optional)"

## Scaling

If recipe serves 4 but you need 6 servings:
- Multiply all quantities by 1.5
- Round to practical amounts: 1.5 tsp → 1½ tsp, 2.5 cups → 2½ cups
- Don't scale: salt, pepper, spices (note: "adjust to taste")

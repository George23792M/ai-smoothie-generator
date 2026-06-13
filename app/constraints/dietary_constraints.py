# Using Tuple for immutability and faster lookups
FORBIDDEN_NUTS = {
    "almond",
    "almonds",
    "peanut",
    "peanuts",
    "cashew",
    "cashews",
    "walnut",
    "walnuts",
    "pecan",
    "pecans",
    "pistachio",
    "hazelnut",
    "hazelnuts",
}

FORBIDDEN_NUT_PHRASES = {"nut butter", "almond milk", "peanut butter"}

# =====================================================================
# 2. GLUTEN CONSTRAINTS
# =====================================================================
FORBIDDEN_GLUTEN = {
    "wheat", "oat", "oats", "barley", "rye", "malt", "spelt", "kamut", "triticale"
}

FORBIDDEN_GLUTEN_PHRASES = {
    "wheat flour", "rolled oats", "steel cut oats", "granola", "malt extract"
}

# =====================================================================
# 3. DAIRY CONSTRAINTS
# =====================================================================
FORBIDDEN_DAIRY = {
    "milk", "yogurt", "whey", "butter", "cream", "cheese", "kefir", "casein"
}

FORBIDDEN_DAIRY_PHRASES = {
    "greek yogurt", "whey protein", "heavy cream", "whole milk", "skim milk", "milk powder"
}

# =====================================================================
# 4. SOY CONSTRAINTS
# =====================================================================
FORBIDDEN_SOY = {
    "soy", "edamame", "tofu", "tempeh", "miso", "shoyu", "tamari"
}

FORBIDDEN_SOY_PHRASES = {
    "soy milk", "soy protein", "soy lecithin", "soy protein isolate"
}
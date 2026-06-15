from dataclasses import dataclass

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


@dataclass(frozen=True)
class DietaryRestrictionProfile:
    label: str
    forbidden_items: tuple[str, ...]
    safe_examples: tuple[str, ...]


COMMON_SAFE_EXAMPLES: tuple[str, ...] = (
    "water",
    "coconut water",
    "pea protein",
    "hemp protein",
    "rice milk",
)


PROFILE_SAFE_EXAMPLES: dict[str, tuple[str, ...]] = {
    "gluten_free": ("chia seeds", "flax seeds"),
    "nut_free": ("pumpkin seed protein", "chia seeds", "flax seeds"),
    "soy_free": ("pumpkin seed protein", "sunflower seed butter"),
    "dairy_free": ("pumpkin seed protein",),
}


def build_safe_examples(profile_key: str) -> tuple[str, ...]:
    """Combine the shared safe examples with profile-specific additions."""

    return COMMON_SAFE_EXAMPLES + PROFILE_SAFE_EXAMPLES.get(profile_key, ())


DIETARY_RESTRICTION_PROFILES: dict[str, DietaryRestrictionProfile] = {
    "nut_free": DietaryRestrictionProfile(
        label="Nut-Free",
        forbidden_items=tuple(sorted(FORBIDDEN_NUTS | FORBIDDEN_NUT_PHRASES)),
        safe_examples=build_safe_examples("nut_free"),
    ),
    "gluten_free": DietaryRestrictionProfile(
        label="Gluten-Free",
        forbidden_items=tuple(sorted(FORBIDDEN_GLUTEN | FORBIDDEN_GLUTEN_PHRASES)),
        safe_examples=build_safe_examples("gluten_free"),
    ),
    "dairy_free": DietaryRestrictionProfile(
        label="Dairy-Free",
        forbidden_items=tuple(sorted(FORBIDDEN_DAIRY | FORBIDDEN_DAIRY_PHRASES)),
        safe_examples=build_safe_examples("dairy_free"),
    ),
    "soy_free": DietaryRestrictionProfile(
        label="Soy-Free",
        forbidden_items=tuple(sorted(FORBIDDEN_SOY | FORBIDDEN_SOY_PHRASES)),
        safe_examples=build_safe_examples("soy_free"),
    ),
}

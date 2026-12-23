FAMILIES = {
    "goalkeeper": ("Goalkeeper",),
    "centre_back": ("Center Back", "Right Center Back", "Left Center Back"),
    "full_back": ("Right Back", "Left Back", "Right Wing Back", "Left Wing Back"),
    # The defensive label follows the formation, not the role, so both kinds stay together.
    "central_midfielder": (
        "Center Defensive Midfield",
        "Right Defensive Midfield",
        "Left Defensive Midfield",
        "Center Midfield",
        "Right Center Midfield",
        "Left Center Midfield",
    ),
    "attacking_midfielder": (
        "Center Attacking Midfield",
        "Right Attacking Midfield",
        "Left Attacking Midfield",
    ),
    "winger": ("Right Wing", "Left Wing", "Right Midfield", "Left Midfield"),
    "striker": (
        "Center Forward",
        "Right Center Forward",
        "Left Center Forward",
        "Striker",
        "Secondary Striker",
    ),
}

FAMILY_OF = {position: family for family, names in FAMILIES.items() for position in names}

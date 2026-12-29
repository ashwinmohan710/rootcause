"""The Tennessee Eastman plant: its sensors, its equipment and its published faults.

Sensor and fault definitions follow Downs and Vogel (1993). The "check" notes are my own
starting points for someone looking into each disturbance, not plant procedures.
"""

EQUIPMENT = {
    "feed_a": "A feed",
    "feed_d": "D feed",
    "feed_e": "E feed",
    "feed_c": "A and C feed",
    "reactor": "Reactor",
    "condenser": "Condenser",
    "separator": "Separator",
    "compressor": "Recycle compressor",
    "purge": "Purge",
    "stripper": "Stripper",
    "product": "Product",
}

# In the data's column order: xmeas 1 to 41, then xmv 1 to 11.
_SENSORS = """
feed_a|A feed flow|kscmh
feed_d|D feed flow|kg/h
feed_e|E feed flow|kg/h
feed_c|A and C feed flow|kscmh
compressor|Recycle flow|kscmh
reactor|Reactor feed rate|kscmh
reactor|Reactor pressure|kPa
reactor|Reactor level|%
reactor|Reactor temperature|C
purge|Purge rate|kscmh
separator|Separator temperature|C
separator|Separator level|%
separator|Separator pressure|kPa
separator|Separator underflow|m3/h
stripper|Stripper level|%
stripper|Stripper pressure|kPa
stripper|Stripper underflow|m3/h
stripper|Stripper temperature|C
stripper|Stripper steam flow|kg/h
compressor|Compressor work|kW
reactor|Reactor cooling water outlet temperature|C
condenser|Condenser cooling water outlet temperature|C
reactor|A in reactor feed|mol%
reactor|B in reactor feed|mol%
reactor|C in reactor feed|mol%
reactor|D in reactor feed|mol%
reactor|E in reactor feed|mol%
reactor|F in reactor feed|mol%
purge|A in purge gas|mol%
purge|B in purge gas|mol%
purge|C in purge gas|mol%
purge|D in purge gas|mol%
purge|E in purge gas|mol%
purge|F in purge gas|mol%
purge|G in purge gas|mol%
purge|H in purge gas|mol%
product|D in product|mol%
product|E in product|mol%
product|F in product|mol%
product|G in product|mol%
product|H in product|mol%
feed_d|D feed valve|%
feed_e|E feed valve|%
feed_a|A feed valve|%
feed_c|A and C feed valve|%
compressor|Compressor recycle valve|%
purge|Purge valve|%
separator|Separator liquid valve|%
stripper|Stripper product valve|%
stripper|Stripper steam valve|%
reactor|Reactor cooling water valve|%
condenser|Condenser cooling water valve|%
"""
SENSORS = [
    dict(zip(("equipment", "name", "unit"), line.split("|"), strict=True))
    for line in _SENSORS.split("\n")
    if line
]

UNKNOWN = "The dataset does not say what this disturbance is. Compare it with the trends below."

# Which recorded disturbance sits behind each shift number. The app only reveals it when asked.
SHIFTS = [4, 6, 14, 0, 1, 11, 9, 8, 2, 13, 7, 12]

# number: (name, what to check next)
FAULTS = {
    0: ("Normal operation", "Nothing to chase. Keep watching."),
    1: (
        "A to C ratio stepped in feed 4",
        "Check the composition of the A and C supply and the ratio control on feed 4.",
    ),
    2: ("B level stepped in feed 4", "Sample feed 4 for inert B and watch the purge composition."),
    3: ("D feed temperature stepped", "Check the D feed supply temperature."),
    4: ("Reactor cooling water inlet temperature stepped", "Check the cooling water supply to the reactor."),
    5: (
        "Condenser cooling water inlet temperature stepped",
        "Check the cooling water supply to the condenser.",
    ),
    6: ("A feed lost", "Check the A feed supply, its valve and the line upstream."),
    7: ("C header lost pressure", "Check header pressure on the A and C supply."),
    8: ("Feed 4 composition varying", "Sample feed 4 over time. Look upstream for blending problems."),
    9: ("D feed temperature varying", "Check temperature control on the D supply."),
    10: ("C feed temperature varying", "Check temperature control on the C supply."),
    11: (
        "Reactor cooling water temperature varying",
        "Check the cooling tower and water supply to the reactor.",
    ),
    12: ("Condenser cooling water temperature varying", "Check the cooling water supply to the condenser."),
    13: (
        "Reaction kinetics drifting",
        "Look at catalyst health and reactor conversion over the last shifts.",
    ),
    14: ("Reactor cooling water valve sticking", "Stroke test the reactor cooling water valve."),
    15: ("Condenser cooling water valve sticking", "Stroke test the condenser cooling water valve."),
    **{number: (f"Unpublished disturbance {number}", UNKNOWN) for number in range(16, 21)},
}

"""Plastic Board Got Fingered original skaters, Tool Shed Bar quips, and brief WinCurl 3 cameos."""

SHARED_UNIVERSE_CHAPTERS = [
    (
        "ACT I: THE LIVING-ROOM OTTOMAN",
        "After spotting a 24-pack cardboard tray, spare plastic hangers, and a twin-prop toy plane,\n"
        "Griptape Gord turned the living room into Level 1 (Snaking Hangers) — sparking an obsession\n"
        "with two-finger urethane flips over popsicle ramps and half-eaten party platters.",
        (255, 206, 92),
    ),
    (
        "ACT II: EVEN LEFTIERS SHED BAR & ESCALATOR",
        "Lefty Vic opened the secret Shed Bar (Level 2) stocked with Red & Green IPAs, bubbly,\n"
        "and overhead string bikinis before Roxanne Velvet dragged everyone into a midnight race\n"
        "down the corporate mall's gleaming twin escalators (Glass Shaft, Level 3).",
        (255, 92, 188),
    ),
    (
        "ACT III: SANDY FINGERS COVE (LEVEL 4)",
        "Out on the 1987 retro boardwalk, Sunny Slick & The Tool Shed Guy host 3-Heat Bikini & Oil-Slick\n"
        "Comps across golden sand dunes. Even Poly Mer from neighboring WinCurl 3 stopped by\n"
        "for a quick cameo sun-tan — though she refuses to wax anything except curling granite.",
        (78, 232, 255),
    ),
    (
        "ACT IV: CLUB VELVET WOOD & IRC UNDERGROUND",
        "DJ Vinyl Tap wired dual maple halfpipes directly into Club Velvet's disco subwoofers.\n"
        "Word spread across #pbgf_ IRC channels — even WinCurl's Ashburn made a brief cameo\n"
        "asking why his best curling stones now sprout four rainbow urethane wheels!",
        (228, 128, 255),
    ),
]

CHEEKY_ANNOUNCEMENTS = [
    "The Tool Shed Guy says: No shirt, no shoes, 1.5x Southpaw!",
    "Lefty Vic pours Red & Green IPAs chilled to subzero hog-line temps!",
    "Griptape Gord demands clean landings on the 24-pack ottoman tray!",
    "Roxanne Velvet bombed the down escalator in platforms without a blemish!",
    "Sunny Slick warns: Risser's Beach Bikini surf oil doubles speed in Sandy Cove!",
    "DJ Vinyl Tap cranked Club Velvet's disco chiptune bassline to 126 BPM!",
    "Careful on the suntan oil — nobody likes a dry landing!",
    "WinCurl 3 Cameo: Ashburn spotted near the shed muttering about melted hog lines!",
    "The Tool Shed Guy bolted titanium trucks to an ottoman tray and called it hardware!",
    "WinCurl 3 Cameo: Poly Mer's beach selfie got crashed by a stray kickflip!",
    "Lefty Vic says: Two fingers on the grip, zero third-party lawsuits!",
    "Open Late 2027 — Build a 7x9 Custom Shed Park and trade it live on #pbgf_ IRC!",
]

# Original PBGF Fingerboarding Cast (+1 rare WinCurl 3 cameo guest) for Battle, B.O.A.R.D. & Heats
RIVAL_ROSTER = [
    {
        "name": "Griptape Gord",
        "deck_idx": 0,
        "ply_idx": 2,
        "grip_style": "CLASSIC",
        "grip_idx": 0,
        "graphic": "CLASSIC DECK",
        "truck_idx": 0,
        "wheel_idx": 0,
        "tune_idx": 0,
        "skill": 0.90,
        "taunts": [
            "Real plastic boards stick their flips on dining-room cardboard!",
            "You clipped my best white hanger!",
            "Wait till my dad sees your scuffs on that ottoman!",
        ],
    },
    {
        "name": "Lefty Vic",
        "deck_idx": 4,
        "ply_idx": 0,
        "grip_style": "RACING STRIPE",
        "grip_idx": 3,
        "graphic": "VELVET KISS",
        "truck_idx": 2,
        "wheel_idx": 1,
        "tune_idx": 1,
        "skill": 0.98,
        "taunts": [
            "Southpaw 1.5x multiplier says you owe me an IPA!",
            "Watch the loose string bikini on the shed rafters!",
            "My switch heel flips clear a full 24-pack!",
        ],
    },
    {
        "name": "Roxanne Velvet",
        "deck_idx": 1,
        "ply_idx": 4,
        "grip_style": "LIPS & KISS",
        "grip_idx": 6,
        "graphic": "VELVET POLE",
        "truck_idx": 1,
        "wheel_idx": 3,
        "tune_idx": 3,
        "skill": 1.04,
        "taunts": [
            "Mind the WET FLOOR cone while I snake your escalator rail!",
            "Lip Axle Stall in mirrored glass — zero hesitation!",
            "That bail cost you VIP booth privileges tonight!",
        ],
    },
    {
        "name": "Sunny Slick",
        "deck_idx": 2,
        "ply_idx": 1,
        "grip_style": "LIPS & KISS",
        "grip_idx": 2,
        "graphic": "RISSER'S BIKINI",
        "truck_idx": 4,
        "wheel_idx": 2,
        "tune_idx": 2,
        "skill": 1.08,
        "taunts": [
            "Rub more coconut wax on that maple — too dry!",
            "Cleared the pink flamingo without spilling a drop!",
            "Careful off the dive board, hotshot!",
        ],
    },
    {
        "name": "DJ Vinyl Tap",
        "deck_idx": 6,
        "ply_idx": 2,
        "grip_style": "DISCO CHECK",
        "grip_idx": 5,
        "graphic": "VELVET POLE",
        "truck_idx": 1,
        "wheel_idx": 6,
        "tune_idx": 1,
        "skill": 1.12,
        "taunts": [
            "126 BPM stereo synth just shook your curling stones loose!",
            "Hold the House Ring if you can handle the strobes!",
            "Check the mirror ball — you're dancing on my halfpipe!",
        ],
    },
    {
        "name": "The Tool Shed Guy",
        "deck_idx": 1,
        "ply_idx": 1,
        "grip_style": "LIPS & KISS",
        "grip_idx": 6,
        "graphic": "VELVET KISS",
        "truck_idx": 1,
        "wheel_idx": 1,
        "tune_idx": 1,
        "skill": 1.02,
        "taunts": [
            "Brought a cordless drill and zero chill to this heat!",
            "That Revert 180 looked slicker than cedar stain!",
            "Straight out of Tool Shed #87 — best in the cove!",
        ],
    },
    {
        "name": "Ashburn (WinCurl Cameo)",
        "deck_idx": 5,
        "ply_idx": 3,
        "grip_style": "NEON EDGE",
        "grip_idx": 4,
        "graphic": "CLASSIC DECK",
        "truck_idx": 3,
        "wheel_idx": 4,
        "tune_idx": 0,
        "skill": 0.96,
        "taunts": [
            "Cameo drop-in! Why do these curling stones roll on wheels?!",
            "I only stopped by after melting the WinCurl ice sheet!",
            "Sweeping an escalator still feels illegal, tbh!",
        ],
    },
]

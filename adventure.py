#!/usr/bin/env python3
"""
Puerto Maravilla — A Caribbean Text Adventure
Your captain has been arrested by the corrupt governor on false piracy charges.
Free him before he hangs at dawn.
"""

import contextlib
import io
import os
import re
import sys
import textwrap

WIDTH = 72
DEADLINE = 50  # actions until dawn
WARN_AT = (20, 10, 5)

# ---------------------------------------------------------------------------
# Colours (ANSI codes). Off when output is not a terminal or NO_COLOR is set.
# Type "color off" in the game to turn them off.
# ---------------------------------------------------------------------------
RESET = "\033[0m"
STYLES = {
    "title": "1;38;5;33",  # headers: bold blue (256-colour 33)
    "item": "36",     # CAPITALISED hints: cyan
    "good": "1;32",   # pickups and the win: bold green
    "bad": "1;31",    # game over: bold red
    "warn": "1;38;5;33",   # dawn warnings: same blue
}
HINT = re.compile(r"\b[A-Z][A-Z']+(?: [A-Z][A-Z']+)*\b")


def _colour_default():
    if os.environ.get("NO_COLOR"):
        return False
    if os.environ.get("FORCE_COLOR"):
        return True
    return sys.stdout.isatty()


COLOR = _colour_default()


def set_color(on):
    global COLOR
    COLOR = on
    if on and os.name == "nt":
        os.system("")  # lets older Windows consoles read colour codes


set_color(COLOR)


def paint(text, style):
    if not COLOR:
        return text
    return f"\033[{STYLES[style]}m{text}{RESET}"


def decorate(text):
    """Colour text that is already wrapped, so line breaks stay correct."""
    if not COLOR:
        return text
    out = []
    for line in text.split("\n"):
        if "YOU WIN" in line:
            out.append(paint(line, "good"))
        elif "GAME OVER" in line:
            out.append(paint(line, "bad"))
        elif line.startswith("** "):
            out.append(paint(line, "warn" if "Dawn" in line else "good"))
        else:
            out.append(HINT.sub(lambda m: paint(m.group(0), "item"), line))
    return "\n".join(out)


def wrap(text):
    lines = text.strip().split("\n")
    result = []
    for line in lines:
        if line.strip() == "":
            result.append("")
        else:
            result.extend(textwrap.wrap(line.strip(), WIDTH))
    return decorate("\n".join(result))


# ---------------------------------------------------------------------------
# Game state
# ---------------------------------------------------------------------------
class State:
    def __init__(self):
        self.location = "harbor"
        self.inventory = ["two silver coins"]
        self.flags = set()
        self.visited = set()
        self.turns = 0
        self.time_used = 0


# ---------------------------------------------------------------------------
# Room definitions
# ---------------------------------------------------------------------------
ROOMS = {
    "harbor": {
        "name": "The Harbor",
        "exits": {"n": "tavern", "e": "market"},
        "description": (
            "Salt air and the creak of rigging surround you. Your merchant "
            "brigantine, the Santa Clara, is moored at the stone quay. "
            "Crates of sugar and tobacco line the dock. A crumpled note is "
            "pinned to the mast.\n\n"
            "The TAVERN lies to the north. The MARKET SQUARE is to the east."
        ),
        "description_short": (
            "The harbor. Your ship rocks gently at the quay.\n\n"
            "Exits: north to the Tavern, east to the Market."
        ),
    },
    "market": {
        "name": "Market Square",
        "exits": {"w": "harbor", "n": "plaza", "e": "cathedral"},
        "description": (
            "A bustling open-air market fills the square with color and noise. "
            "Vendors hawk mangoes, salted fish, and bolts of bright cloth. "
            "A heavyset RUM MERCHANT eyes you from behind a barrel.\n\n"
            "The HARBOR is to the west. The TOWN PLAZA is north. "
            "The CATHEDRAL rises to the east."
        ),
        "description_short": (
            "The busy market square. A rum merchant stands behind his barrel.\n\n"
            "Exits: west to the Harbor, north to the Plaza, east to the Cathedral."
        ),
    },
    "cathedral": {
        "name": "The Cathedral",
        "exits": {"w": "market", "n": "mansion"},
        "description": (
            "Cool shadows fill the old stone cathedral. Candles flicker along "
            "the nave. FATHER IGNACIO kneels in prayer near the altar. "
            "He is known as a man of principle who opposes the governor's "
            "corruption.\n\n"
            "The MARKET is to the west. The GOVERNOR'S MANSION looms to the north."
        ),
        "description_short": (
            "The cathedral. Father Ignacio prays near the altar.\n\n"
            "Exits: west to the Market, north to the Governor's Mansion."
        ),
    },
    "tavern": {
        "name": "The Rusty Anchor Tavern",
        "exits": {"s": "harbor", "e": "plaza", "n": "alley"},
        "description": (
            "The tavern is dim and smells of stale beer and pipe smoke. "
            "A one-eyed SAILOR named Bones sits slumped in the corner, "
            "muttering about the governor. He looks desperately thirsty.\n\n"
            "The HARBOR is to the south. The TOWN PLAZA is east. "
            "A dark ALLEY leads north."
        ),
        "description_short": (
            "The Rusty Anchor tavern. Bones nurses his empty cup.\n\n"
            "Exits: south to the Harbor, east to the Plaza, north to the Alley."
        ),
    },
    "plaza": {
        "name": "Town Plaza",
        "exits": {"w": "tavern", "s": "market", "e": "mansion", "n": "jail"},
        "description": (
            "A stone fountain splashes in the center of a sun-drenched plaza. "
            "A NOTICE has been nailed to the fountain post. Soldiers patrol "
            "in pairs. The governor's flag snaps in the trade wind above "
            "the buildings to the east.\n\n"
            "Exits lead to the TAVERN (west), MARKET (south), "
            "GOVERNOR'S MANSION (east), and the JAIL (north)."
        ),
        "description_short": (
            "The town plaza. Soldiers patrol past the fountain.\n\n"
            "Exits: west, south, east, north."
        ),
    },
    "mansion": {
        "name": "Governor's Mansion — Front Gate",
        "exits": {"w": "plaza", "s": "cathedral", "n": "garden"},
        "description": (
            "Wrought-iron gates bar the entrance to a grand white mansion. "
            "Two GUARDS stand at attention. Through the bars you can see "
            "a columned veranda and, beyond it, the governor's study window.\n\n"
            "The PLAZA is to the west. The CATHEDRAL is south. "
            "A path along the wall leads north toward the GARDEN."
        ),
        "description_short": (
            "The mansion gate. Guards block the entrance.\n\n"
            "Exits: west to the Plaza, south to the Cathedral, north to the Garden."
        ),
    },
    "garden": {
        "name": "The Mansion Garden",
        "exits": {"s": "mansion"},
        "description": (
            "A lush tropical garden behind the mansion. Bougainvillea climbs "
            "the high stone wall. You notice a WINDOW on the second floor "
            "that has been left ajar, and a sturdy mango TREE grows right "
            "beside it.\n\n"
            "The only exit leads south back to the MANSION GATE."
        ),
        "description_short": (
            "The mansion garden. A tree grows near an open window.\n\n"
            "Exit: south to the Mansion Gate."
        ),
    },
    "study": {
        "name": "The Governor's Study",
        "exits": {},
        "description": (
            "You've climbed through the window into a lavish study. "
            "Mahogany shelves line the walls. On the desk sits a leather-bound "
            "LEDGER and a half-finished glass of port. You can hear the "
            "governor's voice downstairs — you don't have much time.\n\n"
            "The WINDOW you came through leads back to the garden."
        ),
        "description_short": (
            "The governor's study. A ledger sits on the desk.\n\n"
            "Exit: the window (type 'window' to leave)."
        ),
    },
    "alley": {
        "name": "The Alley",
        "exits": {"s": "tavern"},
        "description": (
            "A narrow alley reeking of rotting fruit. A skinny BOY of about "
            "twelve leans against the wall, flipping a coin. He watches you "
            "with sharp, intelligent eyes.\n\n"
            "The TAVERN is to the south."
        ),
        "description_short": (
            "The alley. The boy watches you.\n\n"
            "Exit: south to the Tavern."
        ),
    },
    "jail": {
        "name": "The Colonial Jail",
        "exits": {"s": "plaza"},
        "description": (
            "A squat stone building with barred windows. A bored JAILER sits "
            "on a stool by the iron door, picking his teeth with a knife. "
            "Through the bars you can hear Captain Reyes calling your name.\n\n"
            "The PLAZA is to the south."
        ),
        "description_short": (
            "The jail. The jailer blocks the door.\n\n"
            "Exit: south to the Plaza."
        ),
    },
}


# ---------------------------------------------------------------------------
# Action handlers
# ---------------------------------------------------------------------------
def do_look(state):
    room = ROOMS[state.location]
    print(wrap(room["description"]))


def do_read(state, what):
    if state.location == "harbor" and what in ("note", "mast", "letter"):
        print(wrap(
            '\nYou unfold the crumpled note. It reads:\n\n'
            '"They have taken me to the jail on false charges. The governor '
            'wants our cargo. His own LEDGER in his study will prove he '
            'has been seizing ships illegally. Find the evidence. '
            'You are my only hope. — Captain Reyes"\n'
        ))
        state.flags.add("read_note")
    elif state.location == "plaza" and what in ("notice", "post", "sign"):
        print(wrap(
            '\nThe notice reads:\n\n'
            '"By order of Governor Salazar, the pirate captain Miguel Reyes '
            'shall be HANGED at dawn for crimes against the Crown. '
            'God save the King."\n'
        ))
        state.flags.add("read_notice")
    elif state.location == "study" and what in ("ledger", "book", "desk"):
        print(wrap(
            "\nYou flip through the ledger. Page after page documents ships "
            "seized by the governor under invented charges — their cargo sold "
            "and the profits pocketed. Captain Reyes and the Santa Clara are "
            "listed on the most recent page. This is the proof you need."
        ))
        if "ledger" not in state.inventory:
            state.inventory.append("ledger")
            state.flags.add("has_ledger")
            print("\n" + wrap("** You take the LEDGER. **"))
    else:
        print("\nThere's nothing particular to read here by that name.")


def do_talk(state, who):
    who = who.lower()

    if state.location == "market" and who in ("merchant", "rum merchant", "vendor"):
        if "rum" in state.inventory:
            print(wrap("\n\"You already bought my best bottle. Enjoy it!\""))
        else:
            print(wrap(
                "\nThe rum merchant grins. \"Finest aged rum in all the "
                "Caribbean, friend. One bottle for two silver coins. "
                "Type 'buy rum' if you're interested.\""
            ))

    elif state.location == "tavern" and who in ("bones", "sailor", "man"):
        if "gave_rum" in state.flags:
            print(wrap(
                "\nBones burps contentedly. \"I already told you what I know. "
                "Go get that ledger, friend.\""
            ))
        elif "rum" in state.inventory:
            print(wrap(
                "\nBones eyes the bottle in your hand. \"Is that… aged rum? "
                "I'll tell you everything I know if you GIVE me that bottle.\""
            ))
        else:
            print(wrap(
                "\nBones squints at you with his one good eye. \"I know things "
                "about the governor… things that could save your captain. "
                "But my throat is too dry to talk. Bring me some RUM from the "
                "market and maybe I'll remember.\""
            ))

    elif state.location == "cathedral" and who in ("father", "ignacio", "priest", "father ignacio"):
        if "has_testimony" in state.flags:
            print(wrap(
                "\n\"Go with God, my child. Show the testimony to the jailer.\""
            ))
        elif "has_ledger" in state.flags:
            print(wrap(
                "\nFather Ignacio examines the ledger with widening eyes.\n\n"
                "\"This is damning evidence. The governor has been robbing "
                "honest merchants for years. I will write an official church "
                "TESTIMONY and seal it. The jailer is a God-fearing man — "
                "he will not ignore a sealed letter from the Church.\"\n\n"
                "He writes rapidly, stamps the letter with his ring, and "
                "hands it to you."
            ))
            state.inventory.append("testimony")
            state.flags.add("has_testimony")
            print("\n" + wrap("** You received the sealed TESTIMONY. **"))
        else:
            print(wrap(
                "\nFather Ignacio looks up wearily. \"I have heard about your "
                "captain. The governor is a corrupt man, but I cannot act "
                "without proof. Bring me EVIDENCE of his crimes and I will "
                "use the authority of the Church to help you.\""
            ))

    elif state.location == "alley" and who in ("boy", "kid", "child"):
        if "has_key" in state.flags:
            print(wrap("\nThe boy grins. \"Good luck, mister.\""))
        elif "gave_coin" in state.flags:
            print(wrap(
                "\nThe boy already gave you the key."
            ))
        elif "coin" in state.inventory:
            print(wrap(
                "\nThe boy eyes your silver coin. \"You want something, "
                "mister? Type 'give coin' and maybe I help you.\""
            ))
        else:
            print(wrap(
                "\nThe boy smirks. \"I know every corner of this city, mister. "
                "Every locked door, every secret passage. But information "
                "costs money. Bring me a silver COIN and I'll help you out.\""
            ))

    elif state.location == "jail" and who in ("jailer", "guard", "captain", "reyes"):
        if who in ("captain", "reyes"):
            if "freed_captain" in state.flags:
                print(wrap(
                    "\nCaptain Reyes clasps your shoulder. \"Let's get to the "
                    "ship before they change their minds!\""
                ))
            else:
                print(wrap(
                    "\nThrough the bars, Captain Reyes whispers urgently: "
                    "\"Find the evidence! The governor's ledger is in his study. "
                    "Hurry — I can hear them building the gallows.\""
                ))
        else:
            if "has_testimony" in state.flags and "has_ledger" in state.flags:
                print(wrap(
                    "\nYou present the sealed testimony from Father Ignacio "
                    "and the governor's own ledger to the jailer. His face "
                    "goes pale as he reads.\n\n"
                    "\"Mother of God… the governor has been lying to us all. "
                    "I won't be party to hanging an innocent man.\"\n\n"
                    "He unlocks the cell. Captain Reyes stumbles out, blinking "
                    "in the light."
                ))
                state.flags.add("freed_captain")
                print()
                do_victory(state)
            elif "has_testimony" in state.flags:
                print(wrap(
                    "\nThe jailer reads the testimony but hesitates. \"Father "
                    "Ignacio's word carries weight, but I need hard proof. "
                    "Do you have any documents?\""
                ))
            elif "has_ledger" in state.flags:
                print(wrap(
                    "\nThe jailer glances at the ledger. \"This looks bad for "
                    "the governor, but how do I know you didn't forge it? "
                    "I need someone of authority to vouch for this.\""
                ))
            else:
                print(wrap(
                    "\nThe jailer spits on the ground. \"No visitors. Governor's "
                    "orders. Unless you have OFFICIAL business, get lost.\""
                ))

    elif state.location == "mansion" and who in ("guard", "guards", "soldier"):
        print(wrap(
            "\n\"No one enters without the governor's invitation. Move along.\""
        ))

    else:
        print("\nThere's no one by that name to talk to here.")


def do_buy(state, what):
    if state.location == "market" and what == "rum":
        if "rum" in state.inventory:
            print("\nYou already have a bottle of rum.")
        elif "two silver coins" not in state.inventory:
            print("\nYou don't have two silver coins for another bottle.")
        else:
            state.inventory.remove("two silver coins")
            state.inventory.append("rum")
            state.flags.add("bought_rum")
            print(wrap(
                "\nYou hand over two coins and receive a fine bottle of "
                "aged Caribbean rum. The merchant winks."
            ))
            print("\n" + wrap("** You got a bottle of RUM. **"))
    else:
        print("\nYou can't buy that here.")


def do_give(state, what):
    have = state.inventory
    if state.location == "market" and what in ("coin", "two coin", "two silver coin",
                                               "silver coin", "money"):
        if "two silver coins" in have:
            do_buy(state, "rum")
            return
    if state.location == "cathedral" and what == "ledger" and "ledger" in have:
        do_talk(state, "father")
        return
    if state.location == "jail" and what in ("ledger", "testimony", "letter") and (
            "ledger" in have or "testimony" in have):
        do_talk(state, "jailer")
        return
    if (state.location == "alley" and what == "coin" and "coin" not in state.inventory
            and "two silver coins" in state.inventory):
        print(wrap("\nYou'd better save those two coins. You have shopping to do."))
        return
    if state.location == "tavern" and what == "rum" and "rum" in state.inventory:
        state.inventory.remove("rum")
        state.flags.add("gave_rum")
        print(wrap(
            "\nBones snatches the bottle, uncorks it, and takes a long swig. "
            "He sighs with pleasure.\n\n"
            "\"Right then. The governor keeps a LEDGER in his study — second "
            "floor of the mansion. It's got records of every ship he's stolen. "
            "But the front gate is guarded. Try the GARDEN behind the mansion. "
            "There's a tree by an open window.\"\n\n"
            "He also slips you a silver coin under the table.\n"
            "\"Take this. You might need it.\""
        ))
        if "coin" not in state.inventory:
            state.inventory.append("coin")
            print(wrap("** You got a silver COIN. **"))
    elif (state.location == "alley" and what == "coin" and "coin" in state.inventory
          and "has_key" not in state.flags):
        state.inventory.remove("coin")
        state.flags.add("gave_coin")
        state.flags.add("has_key")
        state.inventory.append("key")
        print(wrap(
            "\nThe boy bites the coin, nods, and pulls a rusty iron key from "
            "his pocket.\n\n"
            "\"This opens the back gate to the mansion garden. Nicked it off "
            "a sleeping guard last week. Don't tell anyone where you got it.\""
        ))
        print("\n" + wrap("** You got a GARDEN KEY. **"))
    else:
        if what in state.inventory:
            print("\nNobody here wants that.")
        elif what:
            print("\nYou don't have that.")
        else:
            print("\nGive what? Try 'give rum'.")


def do_climb(state):
    if state.location == "garden":
        if "has_key" not in state.flags:
            print(wrap(
                "\nYou approach the tree, but the garden gate was locked. "
                "You need a way in first. (The alley boy might help.)"
            ))
        else:
            state.location = "study"
            state.flags.add("entered_study")
            print(wrap(
                "\nYou scale the mango tree, grab the windowsill, and haul "
                "yourself through the open window into the governor's study."
            ))
            do_look(state)
    else:
        print("\nThere's nothing useful to climb here.")


def do_window(state):
    if state.location == "study":
        state.location = "garden"
        print(wrap(
            "\nYou slip back out the window, climb down the tree, and drop "
            "into the garden."
        ))
        do_look(state)
    else:
        print("\nThere's no window to use here.")


def do_inventory(state):
    if state.inventory:
        print("\nYou are carrying:")
        for item in state.inventory:
            print(f"  - {item}")
    else:
        print("\nYou aren't carrying anything.")


def do_victory(state):
    print("=" * WIDTH)
    print(wrap(
        "\n*** YOU WIN! ***\n\n"
        "You and Captain Reyes hurry through the dark streets to the harbor. "
        "As the first light of dawn paints the sky pink and gold, the Santa "
        "Clara slips her moorings and catches the trade wind.\n\n"
        "Behind you, the church bells ring out. Father Ignacio's testimony "
        "will soon reach the Viceroy, and Governor Salazar's days of tyranny "
        "are numbered.\n\n"
        "Captain Reyes claps you on the back. \"I owe you my life, friend. "
        "Now — set a course for open water.\"\n\n"
        f"Completed in {state.turns} turns.\n"
        "Thank you for playing Puerto Maravilla!"
    ))
    print("=" * WIDTH)
    sys.exit(0)


def do_help():
    print(wrap(
        "\nCOMMANDS:\n"
        "  n / s / e / w  — Move north, south, east, or west\n"
        "  look           — Look around the current room\n"
        "  read <thing>   — Read something (note, notice, ledger)\n"
        "  talk <person>  — Talk to someone\n"
        "  buy <item>     — Buy something\n"
        "  give <item>    — Give or show an item to someone present\n"
        "  climb          — Climb something\n"
        "  window         — Go through a window\n"
        "  inventory / i  — Check your inventory\n"
        "  color on/off   — Turn text colours on or off\n"
        "  help           — Show this help\n"
        "  quit           — Quit the game\n"
    ))


# ---------------------------------------------------------------------------
# Movement
# ---------------------------------------------------------------------------
def do_move(state, direction):
    room = ROOMS[state.location]
    if direction in room["exits"]:
        dest = room["exits"][direction]

        # Garden gate lock check
        if dest == "garden" and "has_key" not in state.flags:
            print(wrap(
                "\nThe path leads to a locked iron gate. You'd need a KEY "
                "to get through."
            ))
            return

        state.location = dest
        new_room = ROOMS[state.location]
        if state.location in state.visited:
            print(wrap(new_room["description_short"]))
        else:
            print(wrap(new_room["description"]))
            state.visited.add(state.location)
    else:
        print("\nYou can't go that way.")


# ---------------------------------------------------------------------------
# Input cleanup and deadline
# ---------------------------------------------------------------------------
RECIPIENTS = {
    "tavern": ("bones", "sailor", "man"),
    "alley": ("boy", "kid", "child"),
    "market": ("merchant", "rum merchant", "vendor"),
    "cathedral": ("father", "ignacio", "father ignacio", "priest"),
    "jail": ("jailer", "guard"),
}


def normalize(raw):
    words = [w for w in raw.split() if w not in ("the", "a", "an")]
    if words[:1] == ["go"]:
        words = words[1:]
    if words[:2] == ["look", "at"]:
        words = ["read"] + words[2:]
    if words[:1] in (["talk"], ["speak"]) and words[1:2] in (["to"], ["with"]):
        del words[1]
    return words


# Jokes. Keys are what the player types (without "the", "a", "an").
# They cost no time and never change the game.
EASTER_EGGS = {
    "lay easter egg": "You squat with great dignity and strain. Nothing. You are a sailor, not a hen.",
    "celebrate easter": "You hide eggs around the harbor. A seagull finds every one before you turn around.",
    "xyzzy": "A hollow voice says: 'Wrong game, sailor.'",
    "dance": "You dance a hornpipe. A passing goat is not impressed.",
    "sing": "You sing a sea shanty. Somewhere, a dog files a complaint.",
    "swim": "You consider the harbor water. Something in it considers you back.",
    "sleep": "A fine idea. Captain Reyes, who hangs at dawn, disagrees.",
    "wait": "You wait. The governor gets richer.",
    "jump": "You jump. History is not changed.",
    "cry": "A single manly tear. Very moving. Still not evidence.",
    "pray": "You pray for a walkthrough. None is sent.",
    "fly": "You flap your arms with great confidence. Nothing else happens.",
    "kill jailer": "You are a merchant sailor, not a pirate. That is rather the whole point.",
    "kill governor": "Tempting. But paperwork will hurt him more.",
    "north pole": "Wrong ocean. Wrong climate. Wrong trousers.",
    "look banana": "It is yellow. It is curved. It is not part of the plot.",
    "climb mountain": "There is no mountain. You climb it anyway, in your heart.",
    "window shopping": "You admire the windows. You buy none of them.",
}


def rum_joke(state):
    if "rum" in state.inventory:
        return "You eye the bottle. No. Someone thirstier needs it."
    return "You have no rum. This is the true tragedy."


# ---------------------------------------------------------------------------
# Header above each response: a short sentence about what just happened
# ---------------------------------------------------------------------------
PLACE = {
    "harbor": "the harbor", "market": "the market square",
    "cathedral": "the cathedral", "tavern": "the Rusty Anchor tavern",
    "plaza": "the town plaza", "mansion": "the mansion gate",
    "garden": "the mansion garden", "study": "the governor's study",
    "alley": "the alley", "jail": "the jail",
}
PERSON = {
    "tavern": "Bones", "alley": "the boy", "market": "the rum merchant",
    "cathedral": "Father Ignacio", "jail": "the jailer", "mansion": "the guards",
}
DIRS = {"n": "north", "s": "south", "e": "east", "w": "west"}
READ_NAMES = {"mast": "note", "letter": "note", "post": "notice",
              "sign": "notice", "book": "ledger", "desk": "ledger"}
GIVE_FAILS = ("Nobody here", "You don't have", "Give what",
              "no one by that name", "You'd better save")


def describe(state, before, out):
    """Say what the last command did, in a few words."""
    cmd, arg = state.last_cmd, state.last_arg
    loc0, inv0 = before
    loc1 = state.location
    gained = [i for i in state.inventory if i not in inv0]
    lost = [i for i in inv0 if i not in state.inventory]
    got = f", got the {gained[0]}" if gained else ""

    if "freed_captain" in state.flags:
        return "Freed Captain Reyes"
    if cmd in DIRS or cmd in ("north", "south", "east", "west"):
        if loc1 != loc0:
            return f"Moved to {PLACE[loc1]}"
        if "locked" in out:
            return "The way is locked"
        return f"Could not go {DIRS[cmd[0]]}"
    if cmd == "look":
        return f"Looking at {PLACE[loc1]}"
    if cmd == "read":
        if out.lstrip().startswith("There's nothing"):
            return "Nothing to read here"
        if "ledger" in gained:
            return "Took the ledger"
        return f"Reading the {READ_NAMES.get(arg, arg) or 'text'}"
    if cmd in ("talk", "speak"):
        if "no one by that name" in out:
            return "Nobody to talk to"
        who = "Captain Reyes" if loc1 == "jail" and arg in ("captain", "reyes") \
            else PERSON.get(loc1, "someone")
        return f"Talking to {who}{got}"
    if cmd == "buy":
        return "Bought the rum" if "rum" in gained else "Nothing bought"
    if cmd == "give":
        if "rum" in gained:
            return "Bought the rum"
        if any(f in out for f in GIVE_FAILS):
            return "Nothing given"
        who = PERSON.get(loc0, "someone")
        if lost:
            item = "coin" if "coin" in lost[0] else lost[0]
            return f"Gave the {item} to {who}{got}"
        return f"Showed the {arg or 'item'} to {who}{got}"
    if cmd in ("climb", "climb tree"):
        if loc1 != loc0:
            return f"Climbed into {PLACE[loc1]}"
        return "The way is locked" if "locked" in out else "Nothing to climb"
    if cmd == "window":
        return f"Went back out to {PLACE[loc1]}" if loc1 != loc0 else "No window here"
    if cmd in ("inventory", "i", "inv"):
        return "Checking your inventory"
    if cmd == "help":
        return "Reading the help"
    if cmd in ("quit", "exit", "q"):
        return "Leaving the game"
    if cmd == "egg":
        return "Trying something silly"
    if cmd == "rum":
        return "Eyeing the rum"
    if cmd == "color":
        return "Colours on" if COLOR else "Colours off"
    return "Did not understand that"


def show_header(text):
    bar = "=" * 30
    print(paint(bar, "title"))
    print(paint(text, "title"))
    print(paint(bar, "title"))


def check_deadline(state):
    left = DEADLINE - state.time_used
    if left <= 0:
        print("=" * WIDTH)
        print(wrap(
            "\nThe sky turns pale over the harbor. A drum rolls in the plaza. "
            "Dawn has come, and you are too late to save Captain Reyes.\n\n"
            "*** GAME OVER ***"
        ))
        print("=" * WIDTH)
        sys.exit(0)
    if left in WARN_AT:
        print("\n" + wrap(f"** Dawn is coming: {left} actions left. **"))


# ---------------------------------------------------------------------------
# Main loop
# ---------------------------------------------------------------------------
def main():
    print("=" * WIDTH)
    print(paint("          P U E R T O   M A R A V I L L A", "title"))
    print("          A Caribbean Text Adventure")
    print("=" * WIDTH)
    print(wrap(
        "\nThe year is 1721. You are a merchant sailor who has just arrived "
        "in the port of Puerto Maravilla. But something is wrong — your "
        "captain, Miguel Reyes, has been dragged off to jail by the "
        "governor's soldiers on trumped-up piracy charges.\n\n"
        "The real reason? Governor Salazar wants to seize your ship and its "
        "valuable cargo. Captain Reyes will hang at dawn unless you can find "
        "proof of the governor's corruption and set him free.\n\n"
        "Type 'help' for a list of commands.\n"
    ))

    state = State()
    state.visited.add("harbor")
    do_look(state)

    while True:
        print()
        try:
            raw = input("> ").strip().lower()
        except (EOFError, KeyboardInterrupt):
            print("\nFarewell, sailor.")
            break

        words = normalize(raw)
        if not words:
            continue

        # Run the command with its output held back, so a header that says
        # what happened can be printed first.
        before = (state.location, list(state.inventory))
        buf = io.StringIO()
        ended = False
        keep_going = True
        try:
            with contextlib.redirect_stdout(buf):
                keep_going = process(state, words)
        except SystemExit:
            ended = True
        out = buf.getvalue()
        show_header(describe(state, before, out))
        print(out, end="")
        if ended:
            sys.exit(0)
        if not keep_going:
            break


def process(state, words):
    """Run one typed command. Returns False when the player quits."""
    state.last_cmd, state.last_arg = words[0], " ".join(words[1:])
    phrase = " ".join(words)
    if phrase == "drink rum":
        state.last_cmd = "rum"
        print("\n" + wrap(rum_joke(state)))
        return True
    if phrase in ("color on", "colour on", "color off", "colour off"):
        state.last_cmd = "color"
        set_color(phrase.endswith("on"))
        print("\n" + wrap("Colours are on." if COLOR else "Colours are off."))
        return True
    if phrase in EASTER_EGGS:
        state.last_cmd = "egg"
        print("\n" + wrap(EASTER_EGGS[phrase]))
        return True

    state.turns += 1
    words = ["coin" if w == "coins" else w for w in words]
    cmd = words[0]
    arg = " ".join(words[1:])

    # "give rum to bones", "give bones rum", "show ledger to father"
    if cmd in ("give", "show", "pay"):
        if cmd == "pay" and arg in RECIPIENTS["market"]:
            arg = "coin to " + arg
        cmd = "give"
        here = RECIPIENTS.get(state.location, ())
        if " to " in arg:
            arg, who = arg.split(" to ", 1)
            if who not in here:
                state.last_cmd, state.last_arg = cmd, arg
                print("\nThere's no one by that name here to give it to.")
                return True
        else:
            for name in sorted(here, key=len, reverse=True):
                if arg.startswith(name + " "):
                    arg = arg[len(name) + 1:]
                    break

    if cmd == "take":
        cmd = "read"
    state.last_cmd, state.last_arg = cmd, arg

    # Looking, inventory, help and typos cost no time
    if cmd in ("n", "s", "e", "w", "north", "south", "east", "west",
               "read", "talk", "speak", "buy", "give", "climb", "window"):
        state.time_used += 1

    if cmd in ("n", "north"):
        do_move(state, "n")
    elif cmd in ("s", "south"):
        do_move(state, "s")
    elif cmd in ("e", "east"):
        do_move(state, "e")
    elif cmd in ("w", "west"):
        do_move(state, "w")
    elif cmd == "look":
        do_look(state)
    elif cmd == "read":
        do_read(state, arg)
    elif cmd in ("talk", "speak"):
        do_talk(state, arg)
    elif cmd == "buy":
        do_buy(state, arg)
    elif cmd == "give":
        do_give(state, arg)
    elif cmd in ("climb", "climb tree"):
        do_climb(state)
    elif cmd == "window":
        do_window(state)
    elif cmd in ("inventory", "i", "inv"):
        do_inventory(state)
    elif cmd == "help":
        do_help()
    elif cmd in ("quit", "exit", "q"):
        print("Farewell, sailor.")
        return False
    else:
        print("I don't understand that. Type 'help' for commands.")

    check_deadline(state)
    return True


if __name__ == "__main__":
    main()

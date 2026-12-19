# Puerto Maravilla — A Caribbean Text Adventure

A classic text adventure set in a fictional Caribbean port city in 1721.

## Story

You are a merchant sailor who arrives in Puerto Maravilla to find that your captain, Miguel Reyes, has been arrested by the corrupt Governor Salazar on false piracy charges. The real motive: the governor wants to seize your ship and its cargo. Captain Reyes is to hang at dawn. Gather evidence of the governor's corruption and free your captain before time runs out: you have 50 actions until dawn. Looking around, checking your inventory and asking for help are free.

## Starting the game

You only need Python 3. No other dependencies. Open a terminal in the game folder, then run the command for your system.

| System | Open a terminal | Run |
|---|---|---|
| Windows | Open the game folder in File Explorer, type `cmd` in the address bar and press Enter | `py adventure.py` (or `python adventure.py`) |
| macOS | Open Terminal, type `cd ` (with a space), drag the game folder into the window and press Enter | `python3 adventure.py` |
| Linux | Open a terminal in the game folder | `python3 adventure.py` |

**If Python is missing:**

- **Windows:** install it from [python.org](https://www.python.org/downloads/). If the installer offers "Add Python to PATH", tick it.
- **macOS:** if asked to install the command line developer tools, accept and run the command again. You can also install from python.org.
- **Linux:** install `python3` with your package manager, for example `sudo apt install python3` on Ubuntu or Debian.

## Commands

| Command | Description |
|---|---|
| `n` / `s` / `e` / `w` | Move (`north`, `south`, `east`, `west` also work) |
| `look` | Look around the current room |
| `read <thing>` | Read something, e.g. `read note` |
| `talk <person>` | Talk to someone, e.g. `talk bones` (`speak` also works) |
| `buy <item>` | Buy an item from a merchant |
| `give <item>` | Give or show an item to someone in the room (`show` also works) |
| `climb` | Climb something |
| `window` | Go back out through a window |
| `inventory` / `i` / `inv` | Check what you are carrying |
| `color on` / `color off` | Turn text colours on or off (free, costs no time) |
| `help` | Show the command list |
| `quit` / `exit` / `q` | Quit the game |

Every response starts with a short heading that says what just happened, such as `Moved to the market square`, `Gave the rum to Bones, got the coin` or `Could not go west`. The heading costs no time.

Colours are used when the game runs in a terminal: headings in blue, CAPITALISED hint words in cyan, pickups in green. Set `NO_COLOR=1` or type `color off` for plain text.

Natural phrasing such as `talk to bones`, `give rum to bones`, `go south` and `look at note` works too.

## Tips

- Read everything and talk to everyone. Characters give you the clues you need.
- Words in CAPITALS hint at things you can interact with.
- Items from one place are often needed somewhere else. Think about who needs what.

## Map

```
Alley         Jail         Garden --> [Study]
  |             |             |
Tavern ------ Plaza ------ Mansion Gate
  |             |             |
Harbor ------ Market ----- Cathedral
```

Nine rooms to explore, plus a hidden tenth. Some paths require items to unlock.

The game also hides some easter eggs. Try things a sensible sailor would not.

## Contact

Questions, ideas or bug reports: open an issue at https://github.com/olavlind/puerto-maravilla/issues

## License

MIT. See [LICENSE](LICENSE). Fork it, change the story, make your own adventure.

# Sinew

Script your own Minecraft player in a few lines. Sinew runs inside the real game, on the [Marrow](https://github.com/MarrowMC/marrow) mod loader, and scripts are written in [Blood](https://github.com/anomalyco/blood).

```blood
pub fn script(mut bot: sinew.Bot) needs { sinew.Body } fails { sinew.Stop } {
    bot.collect("oak_log", 16)?
    bot.store("oak_log")?
    bot.say("the logs are in the chest")?
}
```

Press K. The player walks to the trees, cuts sixteen logs, eats when he is hungry and puts the logs into the nearest chest. The route is drawn in the world, and a sign says what he does and why.

Touch a key or the mouse and he is yours again. K goes on. Shift and K ends it.

![The route is a blue line in the world, and the sign in the corner says what he does and why](docs/pictures/route.jpg)

## Two things to know

A script is called from its first line in every tick. Steps that are done answer from memory, so it reads like a script that waits. That has two sides.

**What stands between two steps runs again in every tick.** The first line below writes "home" twenty times a second, the second one writes it once. For something of your own that should happen once there are `bot.ask` and `bot.step`.

```blood
marrow.Core.log(.Info, "home")
bot.log("home")?
```

**A finished `bot.part` does not run again.** The first line below loses its sum in the next tick, because it changes a variable outside. The second one takes the answer of the part and keeps it.

```blood
let _ = bot.part("sticks", { bot => total += bot.count("stick")?; true })?
total += bot.part("sticks", { bot => bot.count("stick")? })?
```

## While it runs

The sign in the corner names the step and the reason. Its colour, which the route in the world shares, says how it is going:

| Colour | |
|---|---|
| Blue | he walks |
| Green | he digs, eats or works in a chest |
| Grey | he waits, and the sign says for what |
| Yellow | you have control, or he asks something |
| Red | he gave up, and the sign says why |

![Five signs, one in each colour](docs/pictures/signs.jpg)

Any key of the game, the mouse and its wheel give you control. In front of an open chest a click, a move of the mouse and every key do. He lets go of all keys, and only K gives the body back to him.

On your own machine K starts a script at once. On somebody else's server the first press only asks, because many servers forbid scripts that play for you. A second press says that you are allowed to, and he does not ask again for that server until you close the game.

You can change the script while it runs. `tools/dev wood_run --game-dir <folder of the game>` loads it into the game each time you save it. He goes on from the first line that is different, also in the middle of a walk, a dig or in front of an open chest.

## Start

You need Linux or macOS, Python 3, Clang 16 or newer, Java 25, Blood and Marrow. [`pins.env`](pins.env) names the versions that fit. Sinew uses calls of Marrow that are newer than its release 0.3.6, so build Marrow from the commit in that file, as its readme says.

```sh
tools/sdk                 # fetches the pinned Marrow and installs its SDK into sdk/
tools/check               # checks the code and runs all tests
tools/new wood_run        # makes your own script, you only edit wood_run/lib.blood
tools/pack wood_run       # writes one file for the game and prints where it is
marrow install --prism <instance> --mc 26.4.1 --pack <file>
tools/dev wood_run --game-dir <folder of the game>   # loads each change while you play
```

A Marrow you built yourself also wants to know its parts: `--agent-jar`, `--bridge-jar` and `--dll`.

If a program is not on your `PATH`, copy `local.env.example` to `local.env` and write its place there.

[`cookbook/scripts.blood`](cookbook/scripts.blood) has more scripts to copy: answer in chat, come when called, dig a room, cut wood all day.

## What works

| | |
|---|---|
| Find | `find`, `find_all`, `block`, `nearest`, `find_entities`, `player`, `here`, `health`, `food` |
| Walk | `goto` a place, a block, an animal or a goal, `follow` |
| Work | `dig`, `collect`, `pick_up`, `eat`, `equip`, `use_on` a door, a lever or a bed |
| Build | `place`, and `clean_up` takes back everything he placed |
| Chests | `store`, `take`, `open`, `close_screen`, `count`, `bag`, also with barrels and double chests |
| Chat | `say`, `listen`, `log` |
| Order | `part`, `forever`, `whenever`, `until`, `wait`, `ask`, `act`, `step` |

He walks, sprints, jumps on long straights, climbs one block and drops up to three. He swims through lakes with a level view and comes up for air. When only leaves are in his way he cuts through them. He looks ahead before each step and does not walk off a cliff. The view turns the way a head does: it speeds up, slows down, and stays where it is for a step to the side. He only digs what grew or lay there by nature, and logs in a house stay where they are. A tree he started is finished, so hardly anything hangs in the air. For a tall one he goes up on his own blocks and takes them back. When something cannot be done he says why, for example that the bag is full or that the server puts the block back. A script goes on after a hot reload, also when you changed it.

## What does not work yet

- He climbs no ladders and vines, opens no doors on his way and does not jump over gaps. When only that leads to a place he says that there is no way.
- Crafting and fighting are not built.
- The tall jungle trees and the giant spruces were never tried in the real game. Oak, birch, spruce, dark oak and jungle bushes were.
- A branch over water or a pit can stay in the air, because there is no place to cut it from. The log says so.
- Where the shore is more than one block high he swims along it until he finds a way out, and that can take a while.
- After a death he stops.
- Digging stops while the game window is in the background. That is how the game works.

## Try it in the real game without a person

```sh
tools/live --list         # what can be played
tools/live forest roam    # plays these and writes one table
tools/live long-job       # lets the woodcutter work for fifteen minutes and lists every pause
tools/live film           # makes one film with sixty pictures a second, this needs ffmpeg
```

It starts a real server and real games without a window, waits until the chunks are loaded, sends key and mouse events through the handlers of the game and compares the result with the server and the saved world. The table also goes into `results.md` in the folder of the runs, next to the logs and pictures of each run.

A new case is a script in any file of [`live/`](live) or the cookbook and a function in any file of [`live/cases/`](live/cases). What `g` can do is in [`live/rig.py`](live/rig.py).

```python
@case("live.roam", places=((300, 300), (-1500, 1200)))
def roam(g):
    """Seventy blocks through the wild and back home."""
    g.stand()
    g.play()
    said = g.finish(150)
    g.check("the script says it is done", said == "Roam: done", said)
```

`tools/live` needs more places than the other tools. All of them go into `local.env` or into the environment.

| Name | What |
|---|---|
| `SINEW_BLOOD_HOME` | Folder of the Blood toolchain, when the `blood` on your `PATH` is another version |
| `SINEW_BLOOD`, `SINEW_MARROW` | How to start the two programs, when they are not on your `PATH` |
| `SINEW_MARROW_SOURCE` | A checkout of Marrow at the pinned commit. Without it `tools/sdk` fetches one |
| `SINEW_MARROW_LIB`, `SINEW_MARROW_HOST` | The native library you built, and the folder with the two jars |
| `SINEW_MINECRAFT` | Folder with `assets/` and `versions/26.4.1/`. Next to the version file it needs a `classpath.txt` with all libraries and the game |
| `SINEW_SERVER` | `server.jar` of Minecraft 26.4.1 |
| `SINEW_JAVA` | Java 25 |
| `SINEW_WORK` | Where builds, worlds and results go. Without it that is `.work` |
| `SINEW_ROOM` | A program that is started as `program <gigabytes> <command>` and waits until the machine has room. You do not need one |

## Licence

MIT, see [LICENSE](LICENSE).

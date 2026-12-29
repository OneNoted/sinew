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

![The lumberjack at twice the speed: he walks to the trees, cuts the logs and puts them into the chest](https://raw.githubusercontent.com/OneNoted/sinew/media/lumberjack.webp)

This is the script above, at twice the speed. The blue line in the world is the route.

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

## Your own script

`tools/new wood_run` makes a folder with everything a script needs. The script is `wood_run/lib.blood`. Its test in `wood_run/tests.blood` wants to hear what the script says, so change both together or delete the test.

This lists every verb with its arguments and what it does. The lines with `pub` are for you. The signatures alone are in [`docs/surface.txt`](docs/surface.txt).

```sh
blood map --sig 'sinew.Bot.*' --docs
```

A place is a position, a found block, an animal or a player, or a goal. `Column` is the goal for a place whose height you do not know. This walks thirty blocks to the east and puts a torch on the ground there:

```blood
let home = bot.here()?
bot.goto(sinew.Goal.Column { x: home.x + 30, z: home.z })?
bot.place("torch", bot.here()?.plus(1, 0, 0))?
```

A step that cannot do its work ends the script with a sentence. Catch it when the script should go on:

```blood
bot.collect("oak_log", 16) catch { sinew.Stop.Trouble { why, .. } => bot.say(why)?, _ => ? }
```

The key and the rules are in `wood_run/hooks.blood`. One mod can hold several scripts, each with its own line and its own key. When one starts, the other one ends.

```blood
sinew.play("Wood run", key: 'K') { bot => try script(mut bot) }
sinew.play("Night lamps", key: 'J', rules: sinew.Rules { eat_at: 10, stop_at_health: 8.0 }) { bot => try night_lamps(mut bot) }
```

| Rule | |
|---|---|
| `eat_at` | He eats when the food bar falls to this, or earlier when half of his health is gone. 14, and 0 turns it off |
| `stop_at_health` | He stops and gives you control when health falls to this. 6 |
| `most_fall` | The longest fall he plans. 3 |
| `clutch` | The deepest fall he plans with a water bucket in the bag. He lands in the water and takes it along again. 20, and 0 turns it off |
| `turn` | Most degrees the view turns in a tick. 30 |
| `break_builds` | True lets him dig what somebody built. False |
| `alone` | False. When true he takes control again after five quiet seconds and closes unexpected menus, signs and book editors after a second. At low health he runs, eats and waits up to 30 seconds to heal. After death he tries once to fetch his things in the same dimension and starts the script over |
| `deaths` | In alone mode he gives up after this many deaths in an hour of play. 5 |
| `races` | He keeps his speed from jump to jump and jumps wherever that is faster. Without it he runs and only leaps over gaps, which costs half the time to think. True |
| `defends` | He fights back when a monster comes for him, or runs when that goes badly, and then goes on with the script. True |

[`cookbook/scripts.blood`](cookbook/scripts.blood) has more scripts to copy: answer in chat, come when called, dig a room, light a way, cut wood all day. `tools/pack cookbook.echo` packs one of them as it is.

## From bare hands to diamonds

![He cuts a tree, makes his picks, smelts iron and digs down to the diamonds, with the line he works on lit up beside him](https://raw.githubusercontent.com/OneNoted/sinew/media/diamonds.webp)

```blood
pub fn diamonds(mut bot: sinew.Bot) needs { sinew.Body } fails { sinew.Stop } {
    bot.collect("*_log", 7)?
    bot.craft("wooden_pickaxe")?
    bot.collect("cobblestone", 11, from: "stone")?
    bot.craft("stone_pickaxe")?
    bot.collect("raw_iron", 3, from: "*iron_ore")?
    bot.smelt("iron_ingot", 3)?
    bot.craft("iron_pickaxe")?
    bot.collect("diamond", 3, from: "*diamond_ore")?
}
```

That is all of [`cookbook.diamonds`](cookbook/scripts.blood), and he starts with an empty bag. The [whole clip](https://github.com/OneNoted/sinew/releases/download/v0.0.5/diamonds.mp4) is half a minute long. He cuts whatever trees grow nearby, makes a wooden pick, digs stone for a better pick and a furnace, smelts iron and takes an iron pick down to the diamonds.

`bot.collect("*_log", 7)` counts every kind of log together, including the ones already in the bag. The same patterns work in `count`, `bag`, `pick_up`, `equip`, `store` and `take`. For example, `bot.store("*_log", keep: 2)` leaves two logs in all.

For ore, `collect` looks up to 160 blocks up and down in the loaded chunks. The default reach to the sides is 32 blocks. Change either with `height` and `radius`. When no walk leads to stone or ore, he digs stairs as he does for `mine`. He needs a safe way through natural ground and enough material for his tools.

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

![The route is a blue line in the world, and the sign in the corner says what he does and why](docs/pictures/route.jpg)

Any key of the game, the mouse and its wheel give you control. In front of an open chest a click, a move of the mouse and every key do, and so does a screen that you open, such as the menu or the chat. He lets go of all keys, and only K gives the body back to him. While a screen of yours is open, K belongs to that screen and does nothing else.

On your own machine K starts a script at once. On somebody else's server the first press only asks, because many servers forbid scripts that play for you. A second press says that you are allowed to, and he does not ask again for that server until you close the game.

You can change the script while it runs. `tools/dev wood_run --game-dir <folder of the game>` loads it into the game each time you save it. He goes on from the first line that is different, also in the middle of a walk, a dig or in front of an open chest. Marrow carries about a thousand finished steps over such a change. A longer job ends there and says so. A `bot.part` counts as one step when it is done, and `bot.forever` keeps only the round it is in.

## Start

You need Linux or macOS, Python 3, Clang 16 or newer, Java 25 and Blood. Sinew follows the newest release of Marrow. `tools/sdk` fetches it with everything that belongs to it, and says when it wants another Blood.

```sh
tools/sdk                 # fetches the newest Marrow, run it again whenever you want the next one
tools/check               # checks the code and runs all tests
tools/new wood_run        # makes your own script, you only edit wood_run/lib.blood
tools/pack wood_run       # writes one file for the game and prints where it is
.marrow/bin/marrow install --prism <instance> --mc 26.4.1 --pack <file>
tools/dev wood_run --game-dir <folder of the game>   # loads each change while you play
```

If a program is not on your `PATH`, copy `local.env.example` to `local.env` and write its place there.

## Without a window

Set `SINEW_MINECRAFT` and `SINEW_JAVA` as shown below. The runner packs the mod with `alone` on and presses K once the world is ready. It uses an offline player called Dev, which only gets into worlds and servers that do not check accounts.

```sh
tools/alone lumberjack --server localhost:25565 --name Dev --log work.log
tools/alone cookbook.woodcutter --world "$HOME/.minecraft/saves/Forest" --no-gpu
```

For a server that checks accounts, log in once with [PrismLauncher](https://prismlauncher.org) and add `--account`. The runner then lets PrismLauncher start the game, also without a window. It gets a folder of its own, so you can use yours meanwhile. Only the file with your logins is shared, and Sinew itself never opens it. Give the name of the player when you have several accounts there.

```sh
tools/alone lumberjack --server play.example.org --account
```

When you join the same server with that account yourself, the bot makes room and stops.

The world is played and saved in place. Close it in your other game first. On Linux, `--no-gpu` uses Mesa and needs no display. Only use `--server` where bots are allowed. The command answers the question for that server.

If the game crashes, stops ticking for a minute or loses the connection, the runner starts a fresh game. It waits ten seconds at first and doubles the wait up to five minutes. Ten good minutes reset the wait. It stops when the job ends, the server refuses entry or the owner logs in elsewhere. Ctrl C also stops it.

For a systemd user service, save this as `~/.config/systemd/user/sinew.service`. Change the folders to match yours. Run `systemctl --user enable --now sinew` to start it at login. Read the log with `journalctl --user -u sinew -f`.

```ini
[Unit]
Description=Sinew woodcutter

[Service]
WorkingDirectory=%h/Projects/sinew
Environment=PATH=%h/.blood/bin:/usr/local/bin:/usr/bin
ExecStart=%h/Projects/sinew/tools/alone cookbook.woodcutter --server localhost --name Dev --no-gpu
KillMode=mixed
TimeoutStopSec=15

[Install]
WantedBy=default.target
```

## Without the game

`tools/light` runs a script as one small program. No Minecraft is started, and a player needs about 20 MB.

```sh
tools/light wood_run --server localhost
tools/light cookbook.woodcutter --server play.example.org --account
```

It takes your own scripts as they are. With `--account` PrismLauncher logs in and starts the program in place of the game. A small helper then tells Mojang about the join. The program that plays never gets to see your login. One account is one player at a time.

Before it joins a server on another computer it asks once whether you are allowed to run a bot there. After a kick or a lost connection it comes back with the same waits as `tools/alone` and starts the script over. What the bag already holds still counts, but a script that throws something away does it again. Ctrl C stops it.

It plays in the nether and the end too, signs its chat for the servers that want that, and rows boats. What it cannot do yet: steer a horse, it can only sit on one.

## A whole crew on one order

![A thousand players in hard hats stand on a hill, and seen from above it turns into a deep square pit](https://raw.githubusercontent.com/OneNoted/sinew/media/dig.webp)

That is one order for 1,024 players: 462,392 of 463,552 blocks out of a square of 96 by 96, and nobody died. For the film the trees were felled and the river was dammed first. The [whole film](https://github.com/OneNoted/sinew/releases/download/v0.0.5/dig-1000.mp4) is a good minute long. There is also one of [five hundred in a forest](https://github.com/OneNoted/sinew/releases/download/v0.0.4/crew-500.mp4).

Tell a crew what to do with an area, and it does it:

```sh
tools/swarm fell --area "240 50 240 360 120 360" --store "295 66 305" --store "303 66 305" --bots 20
tools/swarm mine "*diamond_ore" --area "252 -60 252 347 16 347" --store "295 66 305" --bots 40
tools/swarm clear --area "0 40 0 47 90 47" --bots 256
```

The first line clears a forest, the second one takes the diamonds out of the ground, the third one takes everything away, layer by layer from the top. The crew looks through the area, shares out the work and brings everything to the chests. Nobody takes the tree of another one. Miners use the tunnels that others have dug, wait when somebody is in the way and light the way with torches. Put tools and some food into the chests, or give them to the players. Without a pick a crew that has wood makes its own.

For `clear` everybody gets a patch of his own, three by three blocks when there are enough players, and keeps what he digs in his bag. He steps down where it is shallowest, lands in his own water when it is deep and plugs springs. Let the crew `fell` the trees first. It leaves alone what stands over lava, and it takes away what somebody built, so mind the corners.

`fell` and `mine` leave alone what touches something built, and ore beside water or lava. A line every five seconds says how far it is. At the end it names every block that is left and why. Ctrl C ends the work in an orderly way.

The players need no game and no window. All of them share one program and one map of the land. A thousand of them need 450 to 620 MB and less than one processor core. They have to be allowed to join: for now the server must run on this machine with account checks off. They never run ahead of a server that cannot keep up, they work as fast as it does.

| Order | Players | Time | Result |
|---|---:|---:|---|
| A forest of 121 by 121 blocks | 10 | 76 s | 442 logs, all but two trees that touch a house and a chest |
| The same forest | 100 | 36 s | the same 442 logs |
| A forest of 391 by 371 blocks | 500 | under 6 min of game time | 19,447 logs. 3,303 of 3,455 trees, most of the others are fallen trunks or touch a bee nest |
| All diamonds in 96 by 96 blocks from -60 to 16 | 40 | 7 min | 804 of 819 |
| Everything in 96 by 96 blocks down to layer 16 | 1,024 | 17 min, under 5 min of game time | 99.75 % of 463,552 blocks. The server did about five ticks a second on a busy computer |

### A server for a thousand

An untouched Minecraft server carries a thousand players when you tell it these things. On flat ground and a quiet computer it kept its full twenty ticks a second, with hills, caves and other work on the same computer it was five:

| Where | What | Why |
|---|---|---|
| Start of the server | `java -Dio.netty.eventLoopThreads=6 -jar server.jar` | Without it the server starts a network thread for every core. They fall asleep between two packets, and waking them took half of its time. With 100 players digging a tick went from 27 to 5 ms |
| `server.properties` | `network-compression-threshold=-1` | Saves both sides from packing what never leaves the computer |
| `server.properties` | `entity-broadcast-range-percentage=10` | Players hear less of every item far away |
| Commands | `/gamerule locator_bar false` and `/execute as @a run attribute @s waypoint_transmit_range base set 0` | The server compares the place of every player with all others for each step |
| Commands | Tools with `unbreakable={}` | Each bit of wear is told to everybody around |

## Many players, each with his own script

The [swarm](swarm) speaks Minecraft 26.4.1 directly. Without a shared order each player runs a script of his own. All players share one map of the overworld.

Run `tools/facts` once for a game build. It uses the JDK and Minecraft folder from `local.env`, starts a temporary game without a window and saves the registries in `.work/facts.bin`. Give it `--agent path.jar` for each game agent that adds blocks. Repeat after changing the game, its tags or its mods. Give both the tool and the swarm a separate file for each build with `-o file` and `--facts file`.

```sh
tools/facts
blood run swarm.main -- --server localhost:25565 --bots 1 --script fell --area "280 50 280 320 110 320"
blood run swarm.main -- --script mine --item "*diamond_ore" --area "-2 -33 1 2 -31 14" --store "-2 -32 0" --home
blood run swarm.main -- --script collect --item oak_log --count 16 --store "302 65 302"
blood run swarm.main -- --script craft --item crafting_table
blood run swarm.main -- --bots 100 --script spread --to "75 64 0"
```

All coordinates are absolute. The player starts where the server puts him. Both corners belong to an area. For `fell` and `mine`, `--store` gives the chest for when the bag fills and `--home` brings him back. For `collect` he stores the item at the end. `lumber` gathers at least 17 oak logs, crafts a table and stores the logs left over. `goto` walks to `--to`. `spread` gives each player a different column in a ten by ten square starting at the given x and z. A script prints its result and leaves. The [live checks](live/wire.py) use `--wait` to start with a server announcement of `sinew-go` and keep the player online for inspection.

Without a script the players stay until the server closes. This needs no facts file.

```sh
blood run swarm.main -- --server localhost:25565 --bots 100 --name Worker
```

`tools/live swarm` starts its own servers and checks the map and what happens when one player is kicked. On Linux it measures 1, 10 and 100 players standing for a minute each. Memory is the highest resident size sampled once a second. A client tick times one player's actions and socket write. Receiving packets runs between ticks. Traffic counts bytes in both directions after joining. Server tick time averages twelve `tick query` readings.

Run `python3 live/wire.py` with `TMPDIR` set to a working directory to run the five area cases on the wire. Name `lumber`, `table`, `real-forest`, `walk`, `one` or `hundred` for the other checks. See [the wire notes](docs/wire.md) for what the client understands.

## An agent takes over

Put the mod `stand_in` into the game with `tools/pack stand_in`. When you go to lunch, press K. From then on your player does what an agent tells him, and the first key you touch gives him back to you. It works in your own game, also with other mods in it.

Any agent that speaks MCP can use it. For Claude Code:

```sh
claude mcp add sinew -- <folder of Sinew>/tools/agent --game-dir <folder of the game> mcp
```

Then say what you want, such as "fill the chest beside me with 64 oak logs and tell me when it is done". The agent can look at the state of the player, give orders, wait for the answers and call him back. The orders are verbs of this library: walk, follow, collect, dig, place, craft, smelt, trade, enchant, ride, fight and so on. You can give them by hand, too:

```sh
tools/agent --game-dir <folder of the game> do '{"verb": "collect", "item": "oak_log", "count": 16}' '{"verb": "store", "item": "oak_log"}'
tools/agent --game-dir <folder of the game> status
```

The orders go through two folders of the game, `config/stand-in` and `exports/stand-in`. A server cannot write there, so nobody else can give him orders. With `tools/alone stand_in` an agent steers a player without a window. The log names the folder of that game.

## What works

| | |
|---|---|
| Find | `find`, `find_all`, `block`, `nearest`, `find_entities`, `player`, `here`, `health`, `food` |
| Walk | `goto` a place, a block, an animal or a goal, `follow` |
| Work | `dig`, `collect`, `pick_up`, `eat`, `equip`, `use_on` a door, a lever or a bed |
| Make | `craft` and `smelt`, from the recipe book of the player |
| Fight | `fight` somebody, and he defends himself without being told |
| Build | `place`, and `clean_up` takes back everything he placed |
| Trade | `trade` with villagers, both ways, and `enchant` at a table |
| Ride | `ride` a horse, a boat or a minecart, `steer` it, `dismount` |
| Every day | `wear`, `drop`, `sleep`, `fish`, and `interact` with an animal |
| Chests | `store`, `take`, `open`, `close_screen`, `count`, `bag`, also with barrels and double chests |
| Chat | `say`, `listen`, `log` |
| Order | `part`, `forever`, `whenever`, `until`, `wait`, `ask`, `act`, `step` |

He runs and jumps like somebody who does parkour, and mostly takes off again in the tick in which he lands. He climbs one block, drops up to three, and leaps over gaps of three blocks, or of four when he lands lower. He opens doors and fence gates on his way, and climbs ladders and vines. He swims through lakes with a level view and comes up for air. He dives through an opening under water and swims through a flooded tunnel, but only as far as one breath lasts. With a water bucket in the bag he jumps off a cliff, pours the water out just before he lands and takes it along again. When somebody pushes him off a tower he does the same, as long as the bucket is in the hotbar. When only leaves are in his way he cuts through them. He looks ahead before each step and does not walk off a cliff. The view turns the way a head does: it speeds up, slows down, and stays where it is for a step to the side. He only digs what grew or lay there by nature. Logs that touch something built, stand on rock or have rock beside them and no leaves around belong to a house and stay where they are. A tree he started is finished, so hardly anything hangs in the air. For a tall one he goes up on his own blocks and takes them back. He crafts with what the book of the player offers: `bot.craft("wooden_pickaxe")` with nothing but logs in the bag makes planks, sticks and a table first and takes the table back at the end. When something is missing he says what and how many. When a monster comes for him he takes the best weapon, holds a shield up between the hits, steps back from creepers, and then goes on where he was. He leaves endermen and other peaceful ones alone until they hurt him. When something cannot be done he says why, for example that the bag is full or that the server puts the block back. A script goes on after a hot reload, also when you changed it.

## Villagers, tables and boats

`trade` works like `craft`. You say what the bag should hold, and he finds a villager who sells it and does not trade more than he needs. The same verb sells, because a villager gives emeralds for wheat.

```blood
bot.trade("emerald", 8)?
bot.trade("enchanted_book", 1, spell: "mending")?
bot.enchant("diamond_sword", least: 30)?
bot.ride(bot.nearest("oak_boat")?)?
bot.steer(sinew.at(120, 63, -40))?
bot.goto(sinew.at(124, 64, -44))?
```

When it does not work he says what is missing, such as "6 more wheat would buy emerald" or "this needs level 30, I have 27". Whatever sells out sends him to the next villager. `steer` goes in a straight line and stops before a wall, a deep drop or lava. The next step that walks or works gets off by itself.

`interact` uses an item on an animal or a player: `bot.interact(bot.nearest("sheep")?, "shears")`. `sleep` ends when he wakes up, `fish(3)` when three things have bitten.

## A whole forest or vein

Both corners count. `fell` looks for the foot of a tree inside the box. Its branches can reach outside. `mine` takes an ore name or a pattern such as `*diamond_ore`. If no walk leads to it he can cut a tunnel through natural ground. The tunnel can start outside the box.

```blood
let home = bot.here()?
let wood = bot.fell(sinew.area(home.plus(-20, -4, -20), home.plus(20, 6, 20)))?
bot.log("cut ${wood.done} trees, left ${wood.left}")?
let ground = sinew.area(home.down(32), home.plus(24, 0, 24))
let ore = bot.mine("*diamond_ore", ground, store: .Some(home.plus(-2, 0, 0)))?
bot.log("dug ${ore.done} blocks, left ${ore.left}")?
for why in ore.why { bot.log(why)? }
bot.goto(home)?
```

The report counts trees or ore blocks. `unseen` counts parts of chunks he could not read. `why` lists up to twelve reasons with places. Without a chest a full bag ends the job and `stopped` tells where he stood. Both verbs take the same optional `store` address.

## How he finds his way

He moves with the same arithmetic as the game. So he can play a run-up, a leap or a fall through before he does it, about six million game ticks in a second. From where he stands he grows a tree of what could come next and takes the first move of the fastest branch. While he is in the air, the tree grows on from where he will land.

That keeps his speed. He may land on a block much too fast to stand there, because the leap after it is known already. But he only begins a move when the ones behind it end in a place where he can stop, also when he is a little off. Twenty-five leaps in the empty air take him fourteen and a half seconds, and `tools/live parkour` shows it in the real game.

![Twenty-five leaps from block to block, high above a snowy hill](https://raw.githubusercontent.com/OneNoted/sinew/media/parkour.webp)

A ladder, a vine and a way under water are followed place by place. For a fall into the water of his bucket he works out when he hits the ground, turns the view down and pours at the last moment.

![Up a ladder, off a tower with a water bucket, through a hole in a wall under water and up a vine](https://raw.githubusercontent.com/OneNoted/sinew/media/moves.webp)

The way itself comes from a search over what the game has loaded, about a hundred blocks around him. It needs less than half a microsecond for each place it looks at: a way of a hundred blocks over wooded hills takes less than a millisecond, and one through a maze takes two and a half. Both searches share about 0.8 milliseconds of a tick and go on in the next one, so the game does not stutter. In the real game a normal tick of Sinew takes about a tenth of a millisecond.

These are numbers of one desktop computer. `blood bench sinew` measures them on yours.

## What does not work yet

- He climbs no scaffolding and does not press buttons for iron doors. When only that leads to a place he says that there is no way. Doors that he opened stay open.
- He crafts only what the recipe book of the player knows, and no potions, no smithing and no enchanting. He shoots no bow.
- Cherries, mangroves, the tall jungle trees and the giant spruces were never tried in the real game. Oak, birch, spruce, dark oak, pale oak, acacia and jungle bushes were.
- A branch far out over water or a pit can stay in the air, because there is no place to cut it from. The log says so.
- A crew knows only the overworld, joins only servers on this machine and has two orders, `fell` and `mine`. Miners sometimes get stuck in wet sand. The report says where.
- Where the shore is more than one block high he swims along it until he finds a way out, such as a ladder, and that can take a while.
- With the usual rules he stops after a death.
- Two mods with Sinew do not know of each other, so put all your scripts into one. `tools/pack` takes only one mod.
- He does not work while the game window is in the background. The game opens its menu then, which gives you control, or it takes no clicks.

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
| `BLOOD_TOOLCHAIN` | Another version of Blood. Without it the tools ask for the one that your Marrow was made with, because the registry builds mods with that one |
| `SINEW_BLOOD_HOME` | Folder of a Blood toolchain, when you do not use the `blood` on your `PATH` |
| `SINEW_BLOOD` | How to start Blood, when it is not on your `PATH` |
| `SINEW_MARROW`, `SINEW_MARROW_LIB`, `SINEW_MARROW_HOST` | The program, the library and the folder with the two jars, when you want to try a Marrow you built yourself |
| `SINEW_MINECRAFT` | Folder with `assets/` and `versions/26.4.1/`. Next to the version file it needs a `classpath.txt` with all libraries and the game |
| `SINEW_SERVER` | `server.jar` of Minecraft 26.4.1 |
| `SINEW_JAVA` | Java 25 |
| `SINEW_LAUNCHER`, `SINEW_ACCOUNTS` | PrismLauncher and its file with the logins, for `--account`. Without them that is `prismlauncher` and `~/.local/share/PrismLauncher/accounts.json` |
| `SINEW_WORK` | Where builds, worlds and results go. Without it that is `.work` |
| `SINEW_ROOM` | A program that is started as `program <gigabytes> <command>` and waits until the machine has room. You do not need one |

## Licence

MIT, see [LICENSE](LICENSE).

# Changelog

## 0.0.6

- `tools/light` runs any script without the game. With `--account` it plays on servers that check accounts, with 20 MB for a player. It signs its chat, fights back, rows boats and plays in every dimension.
- `trade` buys from villagers and sells to them, also one book with a certain enchantment. `enchant` takes the best offer of a table he can pay.
- `ride`, `steer` and `dismount` for boats and horses. In a minecart he only sits.
- `wear`, `drop`, `sleep`, `fish` and `interact` with an animal.
- An agent can give all of these orders too.
- A script can ask `now.riding` and `now.sleeping`.
- The loading screen on the way to another dimension no longer pauses a script.
- `tools/live --light` plays the live cases without the game, for those that can.
- Tests of your own scripts can have villagers and things to sit on, with `stage.villager` and `stage.vehicle`.
- Built and tried with Marrow 0.3.22.

## 0.0.5

- `clear` takes everything out of a box, layer by layer from the top. `tools/swarm clear` shares a box out among a crew.
- A crew can have 1,024 players now. They need a sixth of the memory, because all of them share one store of the land, and never outrun the server.
- `cookbook.diamonds` goes from bare hands to three diamonds in eight lines. For that `collect` digs through natural ground to stone and ore it cannot walk to.
- Patterns such as `*_log` mean the same everywhere: in the bag, on the ground and in chests.
- `tools/alone --account` plays with your real account on servers that check accounts. PrismLauncher does the login and starts the game, also without a window.
- `tools/alone` no longer hangs when it is told to stop twice in a row.
- When a drop falls below his reach he looks for a lower place to pick it up.
- `smelt` puts everything into the furnace at once and adds wood before the fire goes out.
- He no longer wears out a tool on blocks that his hand breaks just as fast.
- Mods that use `sinew.Body.Live` themselves have to give their tick hook `marrow.Data`.
- Built and tried with Marrow 0.3.22.

## 0.0.4

- `fell` cuts every natural tree in an area, and `mine` takes one kind of ore out of the ground. He digs his own tunnels, lights them, keeps the way back open and stays away from lava, water and everything built.
- `tools/swarm` gives one order to a crew of up to 500 players. They need no game, share out the trees or veins and bring everything to the chests. Five hundred cut 3,303 trees that way without a death.
- `tools/alone` plays a script without a window and without anybody beside it, starts the game again after a crash and goes on after a death.
- The mod `stand_in` with `tools/agent` lets an agent take over your player while you are away, also through MCP. The first key you touch gives him back to you.
- `dig_out` goes straight up on his own blocks when he is shut in.
- He no longer stops at a block because grass stands in front of it, and no longer pushes against a corner beside his feet.
- He sees exactly what covers a block, also when only a corner of another one is in the way.
- The rule `races` turns the jumps on level ground off, which halves the time he needs to think.
- `craft` waits a moment for the next recipe when a busy server opens it late.
- No version of Blood is written down any more. The tools take the one that your Marrow was made with.
- Built and tried with Marrow 0.3.20.

## 0.0.3

- `craft` makes things from the recipe book of the player, with everything that is needed on the way, and `smelt` does the same with a furnace.
- `fight` fights somebody. With the rule `defends`, which is on, he also fights back on his own when a monster comes for him, and then goes on with the script.
- He climbs ladders and vines, up and down, also out of the water.
- With a water bucket he jumps off cliffs up to twenty blocks high, lands in his own water and takes it along again. The rule `clutch` sets how deep. A fall that he did not plan is caught the same way when the bucket is in the hotbar.
- He dives through openings and tunnels under water, breathes before each of them, and does not begin one that is longer than his breath.
- A block far away is no longer called closed off at some heights, where a part of the map was not read yet.
- Built and tried with Marrow 0.3.14.

## 0.0.2

- He keeps his speed from jump to jump. He plans several jumps, runs and falls ahead with the motion of the game, and mostly takes off again in the tick in which he lands. On random courses of single blocks he needs a quarter less time, through wild country a tenth less.
- He jumps wherever that is faster than running, also over hills, steps and trenches.
- When a block ahead of him is gone or somebody pushes him in the middle of a jump, he plans anew in the air.
- He stops at the end of a sheet of ice and does not slide off.
- When he is too hungry to sprint he does not try leaps that need it.
- Built and tried with Marrow 0.3.12. Scripts of your own need Blood 0.0.23 now, as that Marrow does.

## 0.0.1

The first version. It runs in Minecraft 26.4.1 on the newest Marrow.

### Scripts

- A script reads like one that waits, also over many minutes. Finished steps are remembered, and it goes on after a hot reload, also when you changed it.
- `part`, `forever`, `whenever`, `until`, `wait`, `ask`, `act` and `step` for the order of things and for steps of your own.
- Every step ends, done or with a sentence that says what is wrong, also when nothing happens any more. A step that waits says for what.
- An alarm of `whenever` that stays true comes again after ten seconds, so the script gets on in between.

### Walking

- `goto` and `follow` over hills, through forests, snow, jungle and water. He sprints, jumps on long straights, climbs one block, drops up to three and swims with sprint.
- He plans over everything the game has loaded, plans the next stretch while he walks and does not go back and forth.
- He leaps over gaps of three blocks, and of four when he lands lower. He plays each leap through before he runs up to it, and the next one while he is still in the air.
- He opens wooden doors and fence gates on his way.
- He looks ahead before each step with the same motion as the game, walks around fields and does not walk off a cliff. He comes up for air, and he cuts through leaves when nothing else leads out of them.
- He steps to the side or backwards while the view still turns, and the view speeds up and slows down like a head does.

### Working

- `collect` picks the tree that gives the most logs for the time and cuts every log of it he can get at. For a tall one he goes up on his own blocks and takes them back. Logs in a house stay where they are, also in one of plain stone.
- `dig` takes the quickest tool in the bag, digs on when sand or gravel falls into the place, and refuses a block that would give nothing. `pick_up`, `eat`, `equip`, and `use_on` for doors, levers and beds.
- `place` puts a block on the ground, on another block or under his feet, and `clean_up` takes back everything he placed, also after a reload, a stopped script or a take over in the middle of a jump.
- `store` and `take` count exactly, know chests, double chests and barrels, and go on to the next one when one is full or empty. A chest that is left open is closed by the next step that walks or works.
- He eats on his own when he is hungry, and earlier when he is hurt. An empty bag does not end the script.

### You and the script

- Any key, click or move of the mouse gives you control, in a walk, a dig, a meal and in front of an open chest, and so does a screen that you open. K goes on, Shift and K ends it. While a screen of yours is open, K does nothing.
- After a death the script ends, also on a server that lets the dead come back at once.
- A sign names the step and the reason, and the route and the block he works on are drawn in the world.
- On somebody else's server the first press only asks.

### Tools

- `tools/new`, `tools/pack` and `tools/dev` make, pack and reload a script. `tools/check` checks everything without the game.
- `Stage` is a small world to test scripts without the game.
- `tools/live` plays Sinew in the real game and compares the result with the server and the saved world.

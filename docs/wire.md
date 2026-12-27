# The wire player

`Bot.advance` runs one tick with state held by the caller. Marrow supplies that state to `play`. The wire client holds a bot per connection and provides `Body.Remote`. The library already works out the next movement from the final keys, the turn and nearby collision boxes. The client takes that movement once and sends the position, rotation and flags. The server's position always wins.

The shared map keeps one copy of each section. Every viewer's connection may bring a change. Those that alter the map go to a ring of 8,192 entries. A fresh copy of a chunk is compared with the kept one and its differences go there too. A gap makes the library reread its local ground, and so does land that was out of sight. Each player still keeps an atlas, the nearby sections in the planner's format, routes, entities, recipes and inventory. The foreman reserves work, paths and storage for a shared order.

The client waits for the server to change blocks and inventory. Menu clicks report no predicted changes and the cursor as last seen, because the server only answers when the claim is wrong. A changed slot comes back from the server. Each client knows only the recipes the server has sent it. A stack patch it cannot read ends that connection. There is no physical keyboard, mouse, rendered tooltip or access to another player's bag. Block shapes are the game's sample at the origin. Unusual shapes can depend on neighbours. Other dimensions, arbitrary component patches and the effects of potions are outside the tested scope.

## Reading the numbers

The median and maximum measure one player's tick through its socket write. Lateness measures how far after the due time it started. The loop skips missed deadlines. The means separate the call to the library, including motion prediction and reads through Body, from targeting and applying actions, and from receiving and sending packets. Receiving packets happens between ticks. A long pause at the start of a walk can affect many players at once.

On one thread, the live walk from spawn to the columns starting at x 75, z 0 gave these results. The server ran separately. Memory is client RSS sampled every tenth of a second. Processor share is client CPU time divided by time from the start signal until the last result.

| Players | Ready | Peak | Cores | Median tick | Longest tick | Time to finish |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 17.20 MB | 20.58 MB | 0.0132 | 598 us | 20.59 ms | 15.85 s |
| 100 | 34.12 MB | 741.99 MB | 0.7066 | 240 us | 6.66 ms | 21.98 s |

The difference divided by 99 is 0.17 MB ready, 7.29 MB at peak and 7 ms of processor time per second for each extra player. Spawn and route lengths vary. These estimates include time spent waiting for the slowest player to finish.

For 32,176 player ticks in the hundred-player run, mean times were 426 us in the library, 1.76 us applying the controls and 53.4 us on the wire. The server confirmed all 100 destinations without a correction. The first burst of work can delay other players. The latest tick started 224 ms late. Stagger the first plans when assigning work.

## Survival checks

The area cases ran on a local peaceful server with seed 4242. The same checks in `live/cases/areas.py` passed for all five orders, including keeping both houses in the forest, leaving a protected vein alone, plugging lava, depositing a stack and changing picks. A separate run made a wooden pick at a table. At 300, 300 the server showed a crafting table in the bag and 21 oak logs in the chest after 45.83 seconds.

The natural forest run took 134.32 seconds. The report counted 21 trees, with none left or unseen. The server counted 95 oak and 17 birch logs in the bag. A scan of the saved area found no remaining logs. The recorded game run took 177 seconds for 17 of 18 trees. The tree counts differ, so these runs cannot establish a speed ratio. A separate walk from x 6.5 to 220 took 41.25 seconds with no position corrections.

## Corrections to the 26.4.1 protocol notes

* Section 4.1 squares the threshold twice. The server compares squared displacement less squared velocity with 100 times the movement packet count, or 300 times that count during fall flight. The constants come from the server's movement handler.
* Section 4.3 gives 45 ticks for stone by hand. Stone needs a correct tool for drops. The divisor in the game's destroy progress calculation is 100 without one and 30 with one. With hardness 1.5 and speed 1 that is 150 ticks by hand.
* Section 6.1 lists the crafting slots in columns. Both grids run across a row first. The player's slots 1 and 2 are the top row, 3 and 4 the bottom row. On a table, 1 through 3 are the top row. The positions come from the game's crafting menu.

## Giving the crew an order

Use a local offline survival server. Put down the chests first. The launcher builds the wire program and replaces itself with that process. The server runs separately.

```sh
tools/swarm fell --area "240 50 240 360 120 360" --store "295 66 305" --store "303 66 305" --bots 100 --server localhost:25565
tools/swarm mine "*iron_ore" --area "252 10 252 347 60 347" --store "295 66 305" --bots 20 --server localhost:25565
```

The corners are inclusive. Quote the ore pattern. Each horizontal side can span up to 1,024 blocks, with heights from -64 through 319. The survey stops above 65,536 entries, counting both trunks and roots. The crew can keep its harvest in its bags if no storage is given. Ctrl-C releases the controls, closes menus and leaves. An interrupted or incomplete order exits with a failure. The five-second display estimates the time left from the rate of completed pieces. It can be optimistic while workers retry hard pieces or return to storage. Chest counts are the last contents seen, with unopened chests listed separately.

The foreman reads each visible chunk column once. It sends the nearest available scout to an unseen column. The library groups ore in touching veins and trees by their feet. A lock on connected logs keeps two workers out of the same crown. A free worker gets the cheapest available piece by horizontal distance plus twice the height change. Starts are at least 25 ms apart. A failed tree can pass its checked trunk to the next worker even after the foot is gone. A piece has up to three distinct workers, with 180 seconds per attempt. A visit has 120 seconds. Disconnected clients can rejoin up to three times. The final report lists failed attempts, including refusals to cut a structure, and labels blocks outside the current view as unverified. A report can include logs in the test houses.

One thread shares the world and the collision shapes. Each bot has its own nearby atlas and allocates planner nodes in pages of 512. The planner and the last check before swinging protect tunnel floors for the order. The miners avoid opening rock in the column of another worker or its eight neighbours from the worker's floor upward. A miner records points along the walk for coming back to the surface. A failed route home leaves the worker with its inventory and lets the others carry on. The client follows server corrections. It does not simulate player pushes.

A chest has one visitor at a time, including the final approach and all slot changes. Other carriers can walk to a staging distance of seven blocks. This reserves all free space for the visitor. A worker checks its bag, tools in known chests, and crafting materials. Crafting takes priority over a trip longer than 20 blocks if the worker has materials. This distance is an estimate. Workers can cut wood by hand. Miners without a suitable pick wait for supplies. Food requests take one item at a time. A recent cut gives the worker first choice of nearby drops for eight seconds. Merging stacks and automatic collection can change ownership. Workers record visible drops and try to collect the last ones separately. High leaves, water and holes can keep drops out of reach.

The server supplies the tick rate, down to one tick a second. Workers use the library's survival routines during jobs and when exposed while waiting. The wire body recognizes common hostile types and checks the crosshair against blocks and other living entities before swinging. Death releases the piece and requests a respawn. A replacement tool may be needed. Recovering a dead worker's whole inventory is not guaranteed.

## Checking a crew

Run `live/cases/crew.py` with the compiled binary, a fresh output directory and the number of workers. Use a private `TMPDIR` and prepare its first world before starting other cases. The case copies the same saved world from that directory for every crew. Use `--mine` for natural iron, `--fault` for ten kicks and ten kills, and `--night` for normal difficulty. A limit sends Ctrl-C and fails the check. The small `--supplies`, `--supplies --mine` and `--full` cases use two players, two chests and ten ticks a second.

The large cases use an unmodified 26.4.1 survival server with seed 4242, view and simulation distances of three chunks, 110 slots and a heap limit of 2300M or 3500M for 50 or more players. Each worker starts with an Efficiency V netherite tool and 32 bread. The five chests start empty. The forest covers 121 by 121 blocks from heights 50 to 120. The iron area covers 96 by 96 from 10 to 60. The checks read the saved terrain, all the blocks of both houses and the chest inventories after shutdown. They reject stalls, missing coordinates and missing goods. A benchmark line prints even when the check fails.

## Crew measurements

The times start at the release signal after joining. Rates count goods in the five chests per minute. MB is peak client RSS sampled every tenth of a second. Cores are client CPU seconds per second. The client tick column gives the range of per-minute medians, including the final partial minute, followed by the single longest player tick. Server time averages the server's tick queries. TPS uses the change in game time between queries. Local servers ran side by side, with only one hundred-player server at a time. Spawn positions and dropped items vary.

| Order | Bots | Seconds | Stored | Per minute | MB | Cores | Median us / max ms | Server ms | TPS |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Forest | 1 | 526.5 | 412 | 47.0 | 20.60 | 0.004 | 50-205 / 22.98 | 2.02 | 20.00 |
| Forest | 10 | 120.0 | 420 | 210.1 | 65.62 | 0.031 | 74-160 / 13.92 | 3.98 | 20.01 |
| Forest | 50 | 104.4 | 418 | 240.3 | 248.40 | 0.092 | 78-176 / 16.56 | 7.93 | 20.01 |
| Forest | 100 | 86.9 | 418 | 288.8 | 405.48 | 0.161 | 104-140 / 7.14 | 19.19 | 20.01 |
| Forest with kicks and deaths | 20 | 97.9 | 410 | 251.3 | 113.84 | 0.058 | 63-181 / 18.46 | 5.08 | 20.02 |
| Iron | 1 | 550.1 | 52 | 5.7 | 23.12 | 0.003 | 54-72 / 6.87 | 1.70 | 20.00 |
| Iron | 20 | 550.1 | 774 | 84.4 | 162.63 | 0.088 | 48-78 / 53.97 | 3.67 | 20.00 |
| Iron at night | 20 | 565.1 | 516 | 54.8 | 143.15 | 0.069 | 47-93 / 37.16 | 5.14 | 20.00 |

The single-worker and iron measurements started before the last water, vine and loose-item fixes. The single worker left 14 of 435 original logs standing, all named. Four lay loose and five were unaccounted for. The storage check failed. A refusal near a build, a bee nest or a chest also counts as a skipped piece in the command's exit status. Both houses stayed intact in the forest measurements.

The last 10, 50 and 100 player runs named all 14, 16 and 16 remaining logs respectively. Each left one oak log at height 71, eight blocks above the workers at the foot of the canopy. Walking to the column and trying to cut the leaves from below did not bring it down. All three failed the storage check. Earlier runs with 50 and 100 players passed the saved-world checks with 420 and 419 logs stored in 75.52 and 67.69 seconds. Complete collection is unreliable.

At 12 seconds the server kicked ten workers and killed the other ten. All 20 loaded again and were alive at shutdown. The report named all 23 standing logs. Two logs were missing from storage, bags and the search for loose items. The recovery check failed.

With 100 workers the last player joined after 10.55 seconds. The latest tick started 59.44 ms late. Completed actions recorded no position corrections in these forest runs. Crowding did not prevent the workers reaching storage, though this test does not isolate the effect of pushes. With the server holding 20 TPS and the client averaging 0.161 of a core, the last walks, repeated pickup attempts and the final chest visits account for much of the wait. The same worker can spend longer reaching a drop than cutting the tree.

Both peaceful iron orders reached the 550-second limit and failed. Of 1,605 blocks, one miner left 1,541 in the world and carried 12 raw iron. Of the blocks left, 578 were outside the current view and marked unverified. Twenty miners left 543, carried 285 and left one raw iron loose. Two were unaccounted for. The crews completed 18 and 184 of 306 veins. Tunnel steps can still stall. Some workers fail to find their way back even with intermediate positions recorded. These rates measure partial progress.

The normal-difficulty run started at night and spanned 11,241 measured game ticks. The crew finished 142 veins before the test interrupt. Twelve players never died. All 20 were alive in the save after 11 respawns. Skeletons and zombies caused four deaths each, creepers two and a drowned one. In the ten-TPS tests both empty-handed workers took a tool and bread, then delivered all eight logs or all eight raw iron. With both chests full, the crew stopped and left the chest contents unchanged.

These runs do not establish safe escape from every tunnel, recovery of every drop after death, or reliable combat survival. Large diamond orders, a hundred workers crafting from scratch and a full forest at ten TPS remain untested.

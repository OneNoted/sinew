# The wire player

`Bot.advance` runs one tick with state held by the caller. Marrow supplies that state to `play`. The wire client holds a bot per connection and provides `Body.Remote`. The library already works out the next movement from the final keys, the turn and nearby collision boxes. The client takes that movement once and sends the position, rotation and flags. The server's position always wins.

The shared map keeps one copy of each section. Every viewer's connection may bring a change. Those that alter the map go to a ring of 65,536 entries. A fresh copy of a chunk is compared with the kept one and its differences go there too. The library turns each section once into the format of the planner and keeps it for all players. A gap makes it read the land again, and so does a chunk that was out of sight. Each player keeps only an index into that land, his route, entities, recipes and inventory. The foreman reserves work, paths and storage for a shared order.

The client waits for the server to change blocks and inventory. Menu clicks report no predicted changes and the cursor as last seen, because the server only answers when the claim is wrong. A changed slot comes back from the server. Each client knows only the recipes the server has sent it. It reads the item properties that survival brings along, tried with bytes the game itself wrote. An unknown one in its own bag or an open chest ends that connection, on somebody else it is passed over. There is no physical keyboard, mouse, rendered tooltip or access to another player's bag. Block shapes are the game's sample at the origin. Unusual shapes can depend on neighbours. Other dimensions, arbitrary component patches and the effects of potions are outside the tested scope.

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

The foreman reads each visible chunk column once. It sends the nearest available scout to an unseen column. Trees whose trunk touches no unseen chunk are handed out while the scouts still look, ore only when everything is seen. The library groups ore in touching veins and trees by their feet. A lock on connected logs keeps two workers out of the same crown. A free worker gets the cheapest available piece by horizontal distance plus twice the height change. Starts are at least 25 ms apart, and closer together with more than a hundred players. A failed tree can pass its checked trunk to the next worker even after the foot is gone. A piece has up to three distinct workers, with 3,600 ticks of its worker per attempt, three minutes at full speed. A visit has 2,400 ticks, a walk to a lost drop 900. Disconnected clients can rejoin up to three times. The final report lists failed attempts, including refusals to cut a structure, and labels blocks outside the current view as unverified. A report can include logs in the test houses.

One thread shares the world, the collision shapes and the land. Each bot allocates planner nodes in pages of 512. The planner and the last check before swinging protect tunnel floors for the order. The miners avoid opening rock in the column of another worker or its eight neighbours from the worker's floor upward. A miner records points along the walk for coming back to the surface. A failed route home leaves the worker with its inventory and lets the others carry on. The client follows server corrections. It does not simulate player pushes. With more than 150 players they run without the jump planner, which would take half of the time, and use it only for gaps. A chunk that six others already watch is not unpacked again.

A chest has one visitor at a time, including the final approach and all slot changes. Other carriers can walk to a staging distance of seven blocks. This reserves all free space for the visitor. A worker checks its bag, tools in known chests, and crafting materials. Crafting takes priority over a trip longer than 20 blocks if the worker has materials. This distance is an estimate. Workers can cut wood by hand. Miners without a suitable pick wait for supplies. Food requests take one item at a time. A recent cut gives the worker first choice of nearby drops for eight seconds. Merging stacks and automatic collection can change ownership. Workers record visible drops and try to collect the last ones separately. High leaves, water and holes can keep drops out of reach.

The server supplies the tick rate, down to one tick a second. The players also measure how fast its clock really runs and never play ahead of a server that cannot keep up. The server sends its clock every 20 ticks. When 28 have passed without it they wait, because one that runs more than ten blocks ahead is put back. Workers use the library's survival routines during jobs and when exposed while waiting. The wire body recognizes common hostile types and checks the crosshair against blocks and other living entities before swinging. Death releases the piece and requests a respawn. A replacement tool may be needed. Recovering a dead worker's whole inventory is not guaranteed.

## Checking a crew

Run `live/cases/crew.py` with the compiled binary, a fresh output directory and the number of workers. Use a private `TMPDIR` and prepare its first world before starting other cases. The case copies the same saved world from that directory for every crew. Use `--mine` for natural iron, `--fault` for ten kicks and ten kills, and `--night` for normal difficulty. A limit sends Ctrl-C and fails the check. The small `--supplies`, `--supplies --mine` and `--full` cases use two players, two chests and ten ticks a second.

The large cases use an unmodified 26.4.1 survival server with seed 4242, view and simulation distances of three chunks, 110 slots and a heap limit of 2300M or 3500M for 50 or more players. Each worker starts with an Efficiency V netherite tool and 32 bread. The five chests start empty. The forest covers 121 by 121 blocks from heights 50 to 120. The iron area covers 96 by 96 from 10 to 60. The checks read the saved terrain, all the blocks of both houses and the chest inventories after shutdown. They reject stalls, missing coordinates and missing goods. A benchmark line prints even when the check fails.

## Crew measurements

The times start at the release signal after joining. Rates count goods in the five chests per minute. MB is the most memory of the client, sampled every tenth of a second. Cores are client CPU seconds per second. Server time averages the server's tick queries, TPS uses the change in game time. All orders used the same saved world on an unmodified local server with view and simulation distances of three chunks. Other programs ran on the machine at the same time.

| Order | Bots | Seconds | Stored | Per minute | MB | Cores | Server ms | TPS |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Forest | 10 | 76.3 | 442 | 347.6 | 62.5 | 0.035 | 3.1 | 20.0 |
| Forest | 100 | 72.3 | 440 | 365.4 | 434.4 | 0.155 | 19.7 | 20.0 |
| Forest, no locator bar | 100 | 36.0 | 442 | 736.4 | 426.4 | 0.222 | 15.6 | 20.0 |
| Forest | 200 | 63.2 | 437 | 414.7 | 706.5 | 0.234 | 37.2 | 19.3 |
| Forest, no locator bar | 200 | 50.6 | 442 | 524.5 | 543.8 | 0.206 | 25.1 | 20.0 |
| Forest | 300 | 118.0 | 439 | 223.2 | 963.7 | 0.222 | 76.4 | 11.2 |
| Forest, no locator bar | 300 | 84.8 | 436 | 308.5 | 1046.9 | 0.269 | 43.6 | 19.1 |
| Iron | 20 | 480.1 | 1143 | 142.9 | 154.1 | 0.067 | 3.0 | 20.0 |
| Diamonds | 40 | 420.1 | 804 | 114.8 | 290 | 0.107 | | |

The forest has 454 logs in 121 by 121 blocks. The runs with 10 players and with 100 and 200 without the locator bar left the same 12 logs, two birches that touch a house and a chest, and brought everything else to the chests. In the others one or two more trees stayed. Both houses stayed whole. More players than trees do not make this order faster. The time of single runs varies by a third, because the last tree decides.

The film shows 500 players in a forest of 391 by 371 blocks with 3,455 trees and trunks, the server slowed to 8 ticks a second and without the locator bar and compression, with 60 chests and a camera with a view of 22 chunks. The order took about 345 seconds of game time. 3,303 were cut and 19,447 logs stored. Nobody died and no connection was lost. The client used 0.42 cores and up to 4 GB. The server swept up saplings, sticks and apples every five seconds, because it looks at every item on the ground for every step of every player.

With ten players thrown out and ten killed after twelve seconds, all twenty came back and all 442 logs reached the chests after 91 seconds.

The diamond area covers 96 by 96 blocks from height -60 to 16 and holds 819 diamond ores in 196 veins. Forty miners mined 809 of them, stored 804 and had no death. Of the seven veins left, two touch lava, two water and one the wall of a trial chamber. To the other two at bedrock nobody found a safe tunnel.

The iron area covers 96 by 96 from 10 to 60 with 1,605 ores in 306 veins. The run ended at the time limit with 1,391 mined, 245 of them still in the bags. Of the 56 veins left, 43 were not finished yet and most of the others touch water.

An earlier run at normal difficulty began at night and spanned 11,241 game ticks with 20 miners. Twelve never died. All 20 were alive in the save after 11 respawns. In the ten-TPS tests two players without tools took a tool and bread and delivered everything. With both chests full the crew stopped and left the contents unchanged.

## How a mine is shared

A miner under the open sky gets the cheapest way down to its vein. That is a tunnel some other miner has finished, or a new entrance on natural ground away from every other one, from water and from loose sand. When a miner cannot get through a tunnel any more, it is closed at that place for all of them. Tunnels stay known when their miner dies or delivers. Veins near one that is being worked at cost more, so the miners spread out.

A block is off limits when it is the floor of a tunnel, unless it is ore. It is also off limits while another player stands on it, or when gravel would fall on another player. A miner waits up to three seconds for somebody to pass and then looks for another way.

Failures that say something about the miner and not about the vein do not count against the vein. A miner that is shut in digs straight up on its own blocks until it reaches a larger open space. It stops below water, lava, loose ground and anything built. After four failures it is reported as stranded.

Ore next to water, lava or something built is left and named in the report. Complete recovery after a death and combat in a mine remain unproven.

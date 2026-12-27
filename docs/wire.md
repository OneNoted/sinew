# The wire player

`Bot.advance` runs one tick with state held by the caller. Marrow supplies that state to `play`. The wire client holds a bot per connection and provides `Body.Remote`. The library already works out the next movement from the final keys, the turn and nearby collision boxes. The client takes that movement once and sends the position, rotation and flags. The server's position always wins.

The shared map keeps one copy of each section. Its first viewer writes changes to a ring of 8,192 entries. A gap makes the library reread its local ground. Each player still keeps an atlas, the nearby sections in the planner's format, routes, entities, recipes and inventory. Splitting one job among players will also need to reserve trees, veins and chest space and to release each reservation on failure.

The client waits for the server to change blocks and inventory. Menu clicks report no predicted changes and an empty cursor. A changed slot or a nonempty cursor comes back from the server. Each client knows only the recipes the server has sent it. A stack patch it cannot read ends that connection. There is no physical keyboard, mouse, rendered tooltip or access to another player's bag. Block shapes are the game's sample at the origin. Unusual shapes can depend on neighbours. Combat, other dimensions, arbitrary component patches and the effects of potions are outside the tested scope.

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

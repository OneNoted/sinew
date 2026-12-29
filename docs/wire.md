# How the crew works

The swarm speaks the protocol of Minecraft 26.4.1 itself. One program on one thread plays all players. The [readme](../README.md#a-whole-crew-on-one-order) says how to give an order.

## A player without a game

`Bot.advance` runs one tick with state held by the caller. In the game Marrow keeps that state. The swarm keeps one bot for each connection and answers his questions through `Body.Remote`. The library works out the next movement from the keys, the turn and the collision boxes around. The swarm sends it, and the position of the server always wins. It does not simulate how players push each other.

Every tick a player reads what arrived, thinks, and sends. Packets that no player needs are passed over by their number, without unpacking them. A chunk that six others already watch is not unpacked again.

`tools/facts` reads the block states, collision boxes, items and creatures from the game itself. The properties of an item have no length on the wire, so one it does not know hides the items behind it. Those slots then count as full, and the log names the number of the property. The effects of potions apart from haste are not in there.

## An account

A server that checks accounts sends a key. Both sides make a shared secret, and everything after that is encrypted. The bot never sees the login. It asks the helper that holds it, over its own standard input and output, for three things: to tell Mojang about the join, for the public key of the chat, and to sign one message.

The server refuses the first message when it arrives together with the key, and then every later one, because each signature counts on the one before. So a bot shows his key and speaks a second later.

In a boat it is the player who moves the boat and not the server. The swarm therefore works out the water, the push of the oars and the walls itself. A horse would need its own legs.

A single player waits for the answer to each click in a menu before he thinks on. Otherwise a slow line would make him throw or buy twice. He sends an old revision with the click, because the server then always answers with the whole menu.

## One land for everybody

All connections feed one map of one dimension. A change that alters it goes to a ring of 65,536 entries. A fresh copy of a chunk is compared with the kept one, and the differences go there too. The library turns each section of the map once into the format of its planner and keeps it for all players, so a player only holds an index into that land. A gap in the ring makes it read the land again, and so does a chunk that comes back into sight.

## Keeping pace with the server

- The server sends its clock every 20 ticks. The players measure how fast it really runs, between one tick a second and a hundred, and play at that speed. After 28 ticks without it they wait, because the server puts back whoever runs more than ten blocks ahead.
- At most 64 players stand in the doorway at once. The server throws out who waits longer than 30 seconds.
- For every report of a place the server looks at each player and each item in the world. A crew of more than 150 therefore reports only every second step and the end of a fall, and turns of the head together with the next step.
- In such a crew nobody begins a block before the server has confirmed the last one. Otherwise its queues grow until some players hear of a change half a minute later.
- With more than 150 players they run without the jump planner, which would take half of the time, and use it only for gaps.

## The foreman

**Trees and ore.** The foreman reads each chunk of the area once and sends a scout where nobody looked yet. Trees are handed out while the scouts still look, ore when everything is seen. A lock on logs that touch keeps two workers out of the same crown. A free worker gets the piece that is nearest by horizontal distance plus twice the height. A piece has up to three workers, with 3,600 ticks each. A visit to a chest has 2,400 ticks, a walk to a lost drop 900.

**Clearing.** The box is cut into as many shares as there are players, in steps of three blocks. Nobody digs before nearly all are in their place, then nobody gets more than 16 layers ahead of the others. The slowest four in a hundred do not count, so that one who fell into a cave holds up nobody. At most 200 walk to their place at the same time.

**Chests.** A chest has one visitor at a time. The others walk up to seven blocks near. Crafting goes before a trip of more than 20 blocks when a worker has the material. Whoever cut something has the first choice of the drops there for eight seconds.

**Mines.** A miner under the open sky gets the cheapest way down to his vein. That is a tunnel some other miner has finished, or a new entrance on natural ground away from every other one, from water and from loose sand. When somebody cannot get through a tunnel any more, it is closed there for all of them. The floor of a tunnel stays, unless it is ore, and nobody digs under the feet of another player or lets gravel fall on him.

**Trouble.** Failures that say something about the miner and not about the vein do not count against the vein. Whoever is shut in goes up on his own blocks until he comes to open space, and after four failures he is reported as stranded. A death or a lost connection gives the piece back. A player comes back up to three times.

## What was measured

All runs used an unmodified local server with view and simulation distances of three chunks and seed 4242, tools with Efficiency V and 32 bread for everybody. The times start at the signal after joining. Single runs vary by a third, because the last tree decides.

| Order | Bots | Seconds | In the chests | Server ms | TPS |
| --- | ---: | ---: | ---: | ---: | ---: |
| Forest | 10 | 76 | 442 | 3 | 20 |
| Forest, no locator bar | 100 | 36 | 442 | 16 | 20 |
| Forest, no locator bar | 200 | 51 | 442 | 25 | 20 |
| Forest, no locator bar | 300 | 85 | 436 | 44 | 19 |
| Diamonds | 40 | 420 | 804 | | |
| Iron | 20 | 480 | 1,143 | 3 | 20 |

The forest is 121 by 121 blocks with 454 logs. Two birches touch a house and a chest and stay. With ten players thrown out and ten killed after twelve seconds all twenty came back, and all 442 logs reached the chests after 91 seconds.

The diamonds are 819 ores in 96 by 96 blocks from -60 to 16. Of the seven veins that were left two touch lava, two water and one the wall of a trial chamber, and to two at bedrock nobody found a safe tunnel. The iron is 1,605 ores in 96 by 96 blocks from 10 to 60. Near the surface much of it touches water.

1,024 players clearing 96 by 96 blocks of stone kept the server at 20 ticks a second with 26 to 36 ms each. The swarm used under one core.

## Checking a crew

`tools/live swarm` checks the map block by block and what happens when somebody is kicked. `live/wire.py` plays every order with a single player. `live/cases/crew.py` takes the compiled program, a new folder and the number of workers. It plays the forest, `--mine` the iron, `--fault` throws out ten and kills ten, `--night` is normal difficulty. `--supplies` and `--full` are small cases for tools from a chest and for chests without room. It reads the saved world and the chests after the server has closed, and rejects stalls and missing goods.

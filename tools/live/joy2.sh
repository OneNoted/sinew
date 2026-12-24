J=$S/bot/tmp/joy; M=$S/bot/tmp/marrowstudy/main
. $S/v3/lab/k.sh
c() { echo "$1" > "$OUT/srv.fifo"; echo "$(date +%T) $1" >> "$OUT/steps.txt"; }
sleep 6
c "gamerule spawn_mobs false"; c "time set day"
c "tp Dev 0.5 160 0.5 0 0"; sleep 2
c "fill -12 150 -12 12 150 14 minecraft:stone"; c "fill -12 151 -12 12 156 14 minecraft:air"
c "tp Dev 0.5 151 0.5 0 0"; sleep 2
c "fill -8 151 6 7 151 6 minecraft:oak_log"; c "setblock -3 151 0 minecraft:chest"
c "gamemode survival Dev"; c "clear Dev"; c "item replace entity Dev hotbar.3 with minecraft:iron_axe"; c "item replace entity Dev hotbar.8 with minecraft:bread 16"
sleep 2
key
sleep 1
c "effect give Dev minecraft:hunger 5 255"
sleep 8
sed -i 's/"16 logs are/"edited while it ran, 16 logs are/' $J/build-lumberjack/lumberjack/lib.blood
date +%T.%N >> $OUT/dev.txt
$J/m.sh dev $J/build-lumberjack --game-dir "$GAME" --sdk $M --once >> $OUT/dev.txt 2>&1; echo "exit $?" >> $OUT/dev.txt
date +%T.%N >> $OUT/dev.txt
"$T" drive shot --out "$OUT/mid.png" --game-dir "$GAME" > /dev/null 2>&1
for i in $(seq 100); do sleep 1; "$T" drive logs --game-dir "$GAME" > "$OUT/l.json" 2>&1; grep -q "done\|gave up" "$OUT/l.json" && break; done
sleep 1
c "data get block -3 151 0 Items"
sleep 1

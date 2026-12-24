. $S/v3/lab/k.sh
W=$S/bot/tmp/judge
act() { echo "$(date +%T.%N) $1" >> "$OUT/steps.txt"; "$T" drive act "$1" --game-dir "$GAME" >> "$OUT/during.txt" 2>&1; }
c() { if [ -n "${REMOTE:-}" ]; then echo "$1" > "$OUT/srv.fifo"; echo "$(date +%T) $1" >> "$OUT/steps.txt"; else cmd "/$1"; fi; }
rm -f $OUT/stop; python3 -I $S/bot/tmp/marrowstudy/logs.py "$T" "$GAME" "$OUT" & L=$!
sleep 5; c "difficulty easy"; c "gamerule spawn_mobs false"; c "time set day"; c "gamemode creative Dev"; set -- ${AT:-300 300}; c "tp Dev $1 200 $2"; sleep 8; c "execute in overworld positioned $1.5 0 $2.5 positioned over motion_blocking_no_leaves run tp Dev ~ ~ ~"; sleep 3; c "gamemode survival Dev"; c "clear Dev"; c "item replace entity Dev hotbar.8 with bread 16"; c "item replace entity Dev hotbar.2 with iron_axe"; c "execute at Dev run setblock ~2 ~ ~ chest"; sleep 1; c "effect give Dev hunger 14 120"
act '{"type":"key","key":"KeyK","action":"tap"}'
for i in $(seq ${WAIT:-90}); do sleep 1; [ $i = 8 ] && "$T" drive shot --out $OUT/mid.png --game-dir "$GAME" >/dev/null 2>&1; "$T" drive logs --game-dir "$GAME" > "$OUT/l.json" 2>&1; grep -q "Birch: " "$OUT/l.json" && break; done
"$T" drive shot --out $OUT/end.png --game-dir "$GAME" >/dev/null 2>&1
c "data get entity Dev Inventory"; sleep .5; c "execute positioned $(($1+2)).5 0 $2.5 positioned over motion_blocking run data get block ~ ~-1 ~ Items"; sleep 1; touch $OUT/stop; wait $L

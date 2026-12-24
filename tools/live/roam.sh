. $S/v3/lab/k.sh
W=$S/bot/tmp/judge
act() { echo "$(date +%T.%N) $1" >> "$OUT/steps.txt"; "$T" drive act "$1" --game-dir "$GAME" >> "$OUT/during.txt" 2>&1; }
c() { if [ -n "${REMOTE:-}" ]; then echo "$1" > "$OUT/srv.fifo"; echo "$(date +%T) $1" >> "$OUT/steps.txt"; else cmd "/$1"; fi; }
rm -f $OUT/stop; python3 -I $S/bot/tmp/marrowstudy/logs.py "$T" "$GAME" "$OUT" & L=$!
sleep 5; c "difficulty peaceful"; c "gamerule spawn_mobs false"; c "time set day"; c "gamemode creative Dev"; set -- ${AT:-0 0}; c "tp Dev $1 200 $2"; sleep 8; c "execute in overworld positioned $1.5 0 $2.5 positioned over motion_blocking_no_leaves run tp Dev ~ ~ ~"; sleep 4; c "gamemode survival Dev"; sleep 1
act '{"type":"key","key":"KeyK","action":"tap"}'; sleep 4
act '{"type":"key","key":"KeyS","action":"down"}'; sleep .5; act '{"type":"key","key":"KeyS","action":"up"}'; sleep 1.5
"$T" drive shot --out $OUT/yield.png --game-dir "$GAME" >/dev/null 2>&1
act '{"type":"key","key":"KeyK","action":"tap"}'; sleep 3
act '{"type":"mouse_move","relative":true,"dx":60,"dy":0}'; sleep 1.5
"$T" drive shot --out $OUT/yield2.png --game-dir "$GAME" >/dev/null 2>&1
act '{"type":"key","key":"KeyK","action":"tap"}'
for i in $(seq ${WAIT:-60}); do sleep 1; [ $i = 3 ] && "$T" drive shot --out $OUT/mid.png --game-dir "$GAME" >/dev/null 2>&1; "$T" drive logs --game-dir "$GAME" > "$OUT/l.json" 2>&1; grep -q "Roam: " "$OUT/l.json" && break; done
sleep 1; touch $OUT/stop; wait $L

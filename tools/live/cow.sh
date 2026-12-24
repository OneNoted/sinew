. $S/v3/lab/k.sh
W=$S/bot/tmp/judge
act() { echo "$(date +%T.%N) $1" >> "$OUT/steps.txt"; "$T" drive act "$1" --game-dir "$GAME" >> "$OUT/during.txt" 2>&1; }
c() { if [ -n "${REMOTE:-}" ]; then echo "$1" > "$OUT/srv.fifo"; else cmd "/$1"; fi; echo "$(date +%T) $1" >> "$OUT/steps.txt"; }
rm -f $OUT/stop; python3 -I $S/bot/tmp/marrowstudy/logs.py "$T" "$GAME" "$OUT" & L=$!
sleep 5; c "gamerule spawn_mobs false"; c "difficulty peaceful"; c "time set day"; c "fill -8 150 -8 24 150 8 minecraft:stone"; c "tp Dev 0.5 151 0.5"; sleep 3; c "fill 6 151 -6 6 153 8 minecraft:stone"; c "summon cow 14.5 151 0.5"; c "gamemode survival Dev"; sleep 1
act '{"type":"key","key":"KeyK","action":"tap"}'
for i in $(seq 60); do sleep 1; [ $i = 3 ] && "$T" drive shot --out $OUT/mid.png --game-dir "$GAME" >/dev/null 2>&1; "$T" drive logs --game-dir "$GAME" > "$OUT/l.json" 2>&1; grep -q "Cow: " "$OUT/l.json" && break; done
sleep 1; touch $OUT/stop; wait $L

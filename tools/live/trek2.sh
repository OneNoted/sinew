. $S/v3/lab/k.sh
W=$S/bot/tmp/judge
k() { echo "KEY $1 $(date +%T.%N)" >> "$OUT/steps.txt"; "$T" drive act "{\"type\":\"key\",\"code\":$1}" --game-dir "$GAME" >> "$OUT/during.txt" 2>&1; }
c() { echo "$1" > "$OUT/srv.fifo"; echo "$(date +%T) $1" >> "$OUT/steps.txt"; }
rm -f $OUT/stop $W/agent/want; python3 -I $S/bot/tmp/marrowstudy/logs.py "$T" "$GAME" "$OUT" & L=$!
sleep 5; c "difficulty peaceful"; c "gamerule spawn_mobs false"; c "time set day"; c "gamemode creative Dev"; c "spreadplayers ${AT:-0 0} 1 12 false Dev"; sleep 7; c "gamemode survival Dev"; sleep 1
"$T" drive shot --out $OUT/start.png --game-dir "$GAME" >/dev/null 2>&1
k 75; sleep 5
echo 22 > $W/agent/want; sleep .4; rm -f $W/agent/want; sleep 1.5
"$T" drive shot --out $OUT/yield.png --game-dir "$GAME" >/dev/null 2>&1
k 75; for i in $(seq ${WAIT:-50}); do sleep 1; "$T" drive logs --game-dir "$GAME" > "$OUT/l.json" 2>&1; grep -q "done after\|ends: " "$OUT/l.json" && break; done
sleep 1; touch $OUT/stop; wait $L

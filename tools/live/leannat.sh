. $S/v3/lab/k.sh
W=$S/bot/tmp/design-lean
c() { if [ -n "${REMOTE:-}" ]; then echo "$1" > "$OUT/srv.fifo"; echo "$(date +%T) $1" >> "$OUT/steps.txt"; else cmd "/$1"; fi; }
rm -f $OUT/stop; python3 -I $S/bot/tmp/marrowstudy/logs.py "$T" "$GAME" "$OUT" & L=$!
sleep 6
c "gamerule spawn_mobs false"; c "time set day"; c "difficulty peaceful"
c "spreadplayers ${AT:-0 0} 1 20 false Dev"; sleep 4
c "gamemode survival Dev"; c "clear Dev"; c "item replace entity Dev hotbar.3 with minecraft:iron_axe"; sleep 1
"$T" drive shot --out "$OUT/start.png" --game-dir "$GAME" > /dev/null 2>&1
key
for i in $(seq 60); do sleep 1; [ $i = 6 ] && "$T" drive shot --out "$OUT/mid.png" --game-dir "$GAME" > /dev/null 2>&1; "$T" drive logs --game-dir "$GAME" > "$OUT/l.json" 2>&1; grep -q '"done\|gave up\|stopped' "$OUT/l.json" && break; done
"$T" drive shot --out "$OUT/end.png" --game-dir "$GAME" > /dev/null 2>&1
touch $OUT/stop; wait $L

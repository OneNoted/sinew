. $S/v3/lab/k.sh
k() { echo "KEY $1 $(date +%T.%N)" >> "$OUT/steps.txt"; "$T" drive act "{\"type\":\"key\",\"code\":$1}" --game-dir "$GAME" >> "$OUT/during.txt" 2>&1; }
c() { if [ -n "${REMOTE:-}" ]; then echo "$1" > "$OUT/srv.fifo"; echo "$(date +%T) $1" >> "$OUT/steps.txt"; else cmd "/$1"; fi; }
rm -f $OUT/stop; python3 -I $S/bot/tmp/marrowstudy/logs.py "$T" "$GAME" "$OUT" & L=$!
sleep 6; c "gamemode survival Dev"; c "difficulty peaceful"; c "time set day"; c "clear Dev"; c "give Dev iron_axe[damage=40,enchantments={efficiency:3}]"; sleep 1
k 74; sleep 1; c "time set midnight"; c "weather rain"; sleep 1; k 74; sleep 1; k 75; sleep 4; c "kill Dev"; sleep 5; c "give Dev oak_log 4"; sleep 1; k 74; sleep 1
touch $OUT/stop; wait $L

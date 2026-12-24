. $S/v3/lab/k.sh
W=$S/bot/tmp/judge
act() { echo "$(date +%T.%N) $1" >> "$OUT/steps.txt"; "$T" drive act "$1" --game-dir "$GAME" >> "$OUT/during.txt" 2>&1; }
c() { if [ -n "${REMOTE:-}" ]; then echo "$1" > "$OUT/srv.fifo"; else cmd "/$1"; fi; echo "$(date +%T) $1" >> "$OUT/steps.txt"; }
rm -f $OUT/stop; python3 -I $S/bot/tmp/marrowstudy/logs.py "$T" "$GAME" "$OUT" & L=$!
sleep 5; c "difficulty peaceful"; c "time set day"; c "fill -8 150 -8 24 150 8 minecraft:stone"; c "tp Dev 0.5 151 0.5"; sleep 3; c "gamemode survival Dev"; sleep 1
act '{"type":"key","key":"KeyK","action":"tap"}'; sleep 7
cp $W/edit/lib.blood $OUT/first.blood
sed -i 's/bot.say("one")?/bot.say("two")?/; s/bot.wait(400)?/bot.wait(10)?/' $W/build-edit/edit/lib.blood
t=$(cat $S/toolchains/current); PATH=$t:$PATH BLOOD_STD_STORE=$t/std-store TMPDIR=$W/tmpd "$T" dev $W/build-edit --game-dir "$GAME" --sdk $W/up --once > $OUT/dev.txt 2>&1; echo "exit $?" >> $OUT/dev.txt
for i in $(seq 40); do sleep 1; "$T" drive logs --game-dir "$GAME" > "$OUT/l.json" 2>&1; grep -q "Edit: " "$OUT/l.json" && break; done
c "data get entity Dev Pos"; sleep 1; touch $OUT/stop; wait $L

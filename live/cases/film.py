import math
import subprocess
import time

import common
from cases.walks import LANE, blocks_in_the_air, lane
from rig import case, held, until

BLUR = "scale=1280:720:flags=lanczos,gblur=sigma=14,eq=brightness=-0.22:saturation=0.8"
CARD = 5


def nap(g, seconds):
    """Waits for some seconds of game time, which runs slower while the film is made."""
    time.sleep(seconds * g.me.slower)


def until_it(g, does):
    while does not in held(g.me.ticks()[-1]):
        time.sleep(0.05)


def look_around(g):
    """The player moves the mouse to one side and back, in small steps like a hand does."""
    before = 0
    for step in range(1, 61):
        now = 330 * math.sin(step / 60 * math.pi) ** 2 * (1 if step < 30 else 0.6)
        g.me.pull(round(now - before), round(math.cos(step / 60 * math.pi) * 2))
        before += round(now - before)
        nap(g, 1 / 30)


def text(words, more):
    """One line of text for ffmpeg."""
    safe = words.replace("\\", "\\\\\\\\").replace("'", "\\\\\\'").replace(":", "\\:").replace("%", "\\\\%").replace(",", "\\,")
    font = subprocess.run(["fc-match", "monospace", "-f", "%{file}"], capture_output=True, text=True).stdout
    return f"drawtext=fontfile={font}:text='{safe}':{more}"


def finish(raw, out, lines, captions):
    """Puts the script in front of the film and the captions under it."""
    code = [text(line.strip(), f"fontcolor={'0x8FA08A' if line.startswith('///') else 'white'}:fontsize=22:x={110 + 13.2 * (len(line) - len(line.lstrip())):.0f}:y={250 + 38 * i}") for i, line in enumerate(lines)]
    box = f"drawbox=x=70:y=170:w=1140:h={104 + 38 * len(lines)}:color=black@0.62:t=fill"
    card = ",".join([BLUR, box, text("lumberjack/lib.blood", "fontcolor=0x9AD67B:fontsize=20:x=110:y=196"), *code, "fps=60,format=yuv420p,setpts=PTS-STARTPTS"])
    ends = [at for at, _ in captions[1:]] + [1e6]
    under = [text(words, f"fontcolor=white:fontsize=30:box=1:boxcolor=black@0.55:boxborderw=14:x=(w-text_w)/2:y=h-150:enable='between(t,{at:.2f},{min(at + 3.2, end):.2f})'") for (at, words), end in zip(captions, ends)]
    film = ",".join(["scale=1280:720:flags=lanczos", *under, "fps=60,format=yuv420p,setpts=PTS-STARTPTS"])
    first = raw.with_name("first.png")
    command = ["ffmpeg", "-loglevel", "error", "-y"]
    subprocess.run([*command, "-i", raw, "-frames:v", "1", first], check=True)
    graph = f"[0:v]{card}[a];[1:v]{film}[b];[a][b]xfade=transition=fade:duration=0.8:offset={CARD - 0.8}[v]"
    subprocess.run([*command, "-loop", "1", "-t", str(CARD), "-i", first, "-i", raw, "-filter_complex", graph, "-map", "[v]", "-an", "-c:v", "libx264", "-crf", "26", "-preset", "slow", "-movflags", "+faststart", out], check=True)


@case("lumberjack", places=((324, 320), (300, 300)), single=False, wide=True, named=True)
def film(g):
    """One film with sixty pictures a second: the script, its start, a take over, going on and the chest. It only plays when it is named."""
    g.stand()
    g.tell("clear Dev")
    g.give(0, "iron_axe")
    g.give(8, "bread", 16)
    chest = g.put("chest", dx=1, dz=2)
    g.tell("execute as Dev at @s run tp @s ~ ~ ~ 60 4")
    time.sleep(12)
    with g.film("film", rate=1.5) as camera:
        nap(g, 1)
        camera.caption("K starts it")
        g.play()
        until_it(g, "forward")
        nap(g, 1.2)
        camera.caption("Touch the mouse and you have control")
        look_around(g)
        nap(g, 1.5)
        camera.caption("K goes on")
        g.me.press("K")
        said = g.finish(100 * g.me.slower)
        nap(g, 1)
        camera.caption("The logs are in the chest")
        g.me.press("R")
        nap(g, 3)
    g.check("the script says it is done", said == "Lumberjack: done", said)
    g.check("it was taken over once", sum("you have control" in line for line in g.lines()) == 1, g.lines())
    logs = g.saved().items(chest)
    g.check("the logs are in the chest", logs.get("oak_log", 0) >= 16, logs)
    source = (common.ROOT / "lumberjack/lib.blood").read_text().splitlines()
    finish(g.folder / "film.mp4", g.folder / "lumberjack.mp4", source[source.index("") + 1:], camera.captions)


@case("live.parkour", single=False, wide=True, named=True)
def parkour_film(g):
    """A film of the parkour with sixty pictures a second. It only plays when it is named."""
    blocks_in_the_air(g)
    time.sleep(12)
    with g.film("film", rate=1.5):
        nap(g, 0.5)
        g.play()
        said = g.finish(60 * g.me.slower)
        nap(g, 1)
    g.check("the script says it is done", said == "Parkour: done", said)


def under(raw, out, captions):
    """Puts the captions under a film."""
    ends = [at for at, _ in captions[1:]] + [1e6]
    lines = [text(words, f"fontcolor=white:fontsize=30:box=1:boxcolor=black@0.55:boxborderw=14:x=(w-text_w)/2:y=h-150:enable='between(t,{at:.2f},{min(at + 3.5, end):.2f})'") for (at, words), end in zip(captions, ends)]
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", raw, "-vf", ",".join(["scale=1280:720:flags=lanczos", *lines, "format=yuv420p"]), "-an", "-c:v", "libx264", "-crf", "24", "-preset", "slow", "-movflags", "+faststart", out], check=True)


@case("live.moves", single=False, wide=True, named=True)
def moves_film(g):
    """A film of the ladder, the bucket, the dive and the vine with sixty pictures a second. It only plays when it is named."""
    lane(
        g, ("quartz_bricks", -3, 0, 10, 3, 17, 17), ("ladder[facing=north]", 0, 0, 9, 0, 17, 9), ("water", -5, -7, 30, 5, -1, 48),
        ("prismarine_bricks", -6, -7, 38, 6, 10, 39), ("water", -2, -5, 38, 2, -3, 39), ("sea_lantern", -6, -6, 34, -6, -6, 34), ("sea_lantern", 6, -6, 43, 6, -6, 43),
        ("moss_block", -6, 0, 57, 6, 6, 63), ("vine[south=true]", -2, 0, 56, 2, 6, 56),
    )
    g.tell("clear Dev")
    g.give(4, "water_bucket")
    time.sleep(12)
    with g.film("film", rate=1.5) as camera:
        nap(g, 0.5)
        g.play()
        camera.caption("Up a ladder")
        for ready, words in ((lambda t: t.y > LANE + 17.9, "Off the tower, with a water bucket"), (lambda t: t.z > 28, "Through a hole in the wall under water"), (lambda t: t.z > 50, "Up a vine and down again")):
            until(lambda: ready(g.me.ticks()[-1]), 60 * g.me.slower, words)
            camera.caption(words)
        said = g.finish(60 * g.me.slower)
        nap(g, 1)
    g.check("the script says it is done", said == "Moves: done", said)
    g.check("nothing hurt it", min(t.health for t in g.me.ticks() if t.n >= g.first) >= 20)
    under(g.folder / "film.mp4", g.folder / "moves.mp4", camera.captions)

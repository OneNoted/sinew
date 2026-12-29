import base64
import calendar
import hashlib
import http.client
import json
import time
import urllib.error
import urllib.request

JOIN = "https://sessionserver.mojang.com/session/minecraft/join"
KEYS = "https://api.minecraftservices.com/player/certificates"
SHA256 = bytes.fromhex("3031300d060960864801650304020105000420")


def numbers(der):
    at = 0
    while at < len(der):
        kind, size, at = der[at], der[at + 1], at + 2
        if size > 127:
            size, at = int.from_bytes(der[at:at + size - 128], "big"), at + size - 128
        body, at = der[at:at + size], at + size
        if kind == 2:
            yield int.from_bytes(body, "big")
        elif kind in (0x04, 0x30):
            yield from numbers(body)


def unwrap(pem):
    return base64.b64decode("".join(line for line in pem.splitlines() if "-----" not in line))


def seal(data, private):
    _, _, modulus, _, exponent, *_ = numbers(private)
    size = (modulus.bit_length() + 7) // 8
    block = SHA256 + hashlib.sha256(data).digest()
    padded = b"\x00\x01" + b"\xff" * (size - len(block) - 3) + b"\x00" + block
    return pow(int.from_bytes(padded, "big"), exponent, modulus).to_bytes(size, "big")


def millis(text):
    whole, _, part = text.rstrip("Z").partition(".")
    return calendar.timegm(time.strptime(whole, "%Y-%m-%dT%H:%M:%S")) * 1000 + int((part + "000")[:3])


class Account:
    def __init__(self, name, player, token):
        self.name, self.player, self.token = name, player.replace("-", ""), token
        self.keys, self.fresh_until = None, 0

    def post(self, address, body, **headers):
        data = json.dumps(body).encode()
        with urllib.request.urlopen(urllib.request.Request(address, data, {"Content-Type": "application/json", **headers}), timeout=20) as answer:
            return answer.read()

    def join(self, digest):
        self.post(JOIN, {"accessToken": self.token, "selectedProfile": self.player, "serverId": digest})
        return "ok"

    def voice(self, _):
        if time.time() * 1000 > self.fresh_until:
            self.keys = json.loads(self.post(KEYS, {}, Authorization=f"Bearer {self.token}"))
            self.fresh_until = millis(self.keys["refreshedAfter"])
        public = unwrap(self.keys["keyPair"]["publicKey"]).hex()
        return f"{millis(self.keys['expiresAt'])} {public} {base64.b64decode(self.keys['publicKeySignatureV2']).hex()}"

    def sign(self, data):
        return seal(bytes.fromhex(data), unwrap(self.keys["keyPair"]["privateKey"])).hex()

    def answer(self, line):
        word, _, rest = line.strip().partition(" ")
        ways = {"join": self.join, "voice": self.voice, "sign": self.sign}
        try:
            return ways[word](rest) if word in ways else None
        except urllib.error.HTTPError as no:
            return f"Mojang answered {no.code}"
        except OSError:
            return "Mojang does not answer"
        except (http.client.HTTPException, KeyError, TypeError, ValueError):
            return "Mojang gave an answer I do not know"

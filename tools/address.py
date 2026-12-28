import ipaddress
import secrets
import socket
import struct
from pathlib import Path


def names(packet, at):
    out, end = [], None
    while packet[at]:
        if packet[at] >= 192:
            end = end or at + 2
            at = struct.unpack_from(">H", packet, at)[0] & 0x3FFF
        else:
            out.append(packet[at + 1:at + 1 + packet[at]].decode("ascii", "replace"))
            at += packet[at] + 1
    return ".".join(out), end or at + 1


def service(host):
    """A server can publish another address and port for its name, as a DNS record of the kind SRV."""
    ask = secrets.token_bytes(2) + struct.pack(">HHHHH", 0x0100, 1, 0, 0, 0)
    ask += b"".join(bytes([len(part)]) + part.encode("idna") for part in ["_minecraft", "_tcp", *host.split(".")]) + b"\0" + struct.pack(">HH", 33, 1)
    for line in Path("/etc/resolv.conf").read_text().splitlines():
        if not line.startswith("nameserver"):
            continue
        where = line.split()[1]
        try:
            with socket.socket(socket.AF_INET6 if ":" in where else socket.AF_INET, socket.SOCK_DGRAM) as door:
                door.settimeout(3)
                door.connect((where, 53))
                door.send(ask)
                said = door.recv(4096)
        except OSError:
            continue
        if said[:2] != ask[:2]:
            continue
        at = len(ask)
        for _ in range(struct.unpack_from(">H", said, 6)[0]):
            _, at = names(said, at)
            kind, _, _, size = struct.unpack_from(">HHIH", said, at)
            at += 10
            if kind == 33:
                return names(said, at + 6)[0], struct.unpack_from(">H", said, at + 4)[0]
            at += size
        return None
    return None


def find(server):
    """The name, the port and the numeric address of `host`, `host:port` or `[v6]:port`."""
    host, _, port = server.rpartition(":") if server.count(":") == 1 or "]:" in server else (server, "", "")
    host = host.strip("[]")
    try:
        ipaddress.ip_address(host)
        other = None
    except ValueError:
        other = None if port or host == "localhost" else service(host)
    host, port = other or (host, int(port or 25565))
    found = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    where = min(found, key=lambda one: one[0] != socket.AF_INET)[4][0]
    return host, port, where


def is_here(where):
    return ipaddress.ip_address(where).is_loopback

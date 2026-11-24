import struct, sys, hashlib, gzip, lzma
def load(p):
    b = open(p, "rb").read()
    ks, ka, rs, ra, ss, sa, ta, pg, dt, osv = struct.unpack("<10I", b[8:48])
    up = lambda n: (n + pg - 1) // pg * pg
    k = b[pg:pg + ks]; o = pg + up(ks)
    r = b[o:o + rs]; o += up(rs) + up(ss)
    print("##", p, "addrs", hex(ka), hex(ra), hex(ta), "page", pg, "dt", dt)
    print(" cmdline", b[64:576].rstrip(b"\0").decode("latin1"))
    for n, x in (("kernel", k), ("ramdisk", r), ("dt", b[o:o + dt])):
        print(" ", n, len(x), hashlib.sha256(x).hexdigest()[:16], x[:6].hex())
    c = lzma.decompress(r) if r[:6] == bytes.fromhex("fd377a585a00") else gzip.decompress(r)
    out, i = {}, 0
    while c[i:i+6] == b"070701":
        f = [int(c[i+6+8*j:i+14+8*j], 16) for j in range(13)]
        name = c[i+110:i+110+f[11]-1].decode()
        s = (i + 110 + f[11] + 3) & ~3
        if name == "TRAILER!!!":
            break
        out[name] = (f[6], oct(f[1]), hashlib.sha256(c[s:s+f[6]]).hexdigest()[:10])
        i = (s + f[6] + 3) & ~3
    return out
a, b = load(sys.argv[1]), load(sys.argv[2])
for n in sorted(set(a) | set(b)):
    if a.get(n) != b.get(n):
        print(" diff", n, a.get(n), "->", b.get(n))

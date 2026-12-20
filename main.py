from os import listdir

name = listdir("/input")[0]
with open("/input/" + name, "rb") as f:
    s = f.read()
# n excludes any line end; the masks below are only n bytes wide, so
# a trailing CR/LF in s is masked out rather than encoded as a run.
n = len(s)
while n and s[n - 1] in (10, 13):
    n -= 1

# Packed-byte SWAR in a Python bigint: byte i of each integer below
# describes input position i, so every step runs in C over all
# positions at once instead of a Python loop over runs.
S = int.from_bytes(s, "little")
C = int.from_bytes(b"\x01" * n, "little")

# A has byte 1 exactly where s[i] == s[i+1]: the xor byte is 0 there,
# and adding 0x7f per byte sets its top bit exactly when it was
# nonzero (xor bytes of lowercase letters stay below 0x80, so the
# addition never carries into the next byte).
X = S ^ (S >> 8)
A = C ^ (((X + C * 127) >> 7) & C)

# start has byte 1 at each run's first position; ff expands that to
# a 0xff byte mask over run starts.
start = C ^ (A << 8)
ff = start * 255

# total byte i is min(run length from i, 10) - 1, built by doubling:
# b2 marks at least 2 more equal neighbours, t2 caps the count at 2,
# t4 at 4 and t8 at 8 by adding the capped count two/four positions
# ahead where the run is known to continue that far; the last term
# adds the ninth step, so a byte of 9 means a run of 10 or more.
b2 = A & (A >> 8)
t2 = A + b2
t4 = t2 + ((t2 >> 16) & (b2 * 3))
b4 = b2 & (b2 >> 16)
t8 = t4 + ((t4 >> 32) & (b4 * 7))
b8 = b4 & (b4 >> 32)
total = t8 + (b8 & (A >> 64))

# D holds the digit character at run starts ('1'..'9', or ':' as a
# marker for runs of 10+) and zero elsewhere; masking S with ff
# likewise keeps only each run's letter. Deleting the zero bytes
# compacts both, and slice assignment interleaves letter/digit.
D = start * 49 + (total & ff)
letters = (S & ff).to_bytes(n, "little").translate(None, delete=b"\0")
Db = D.to_bytes(n, "little")
digits = Db.translate(None, delete=b"\0")
buf = bytearray(2 * len(letters))
buf[::2] = letters
buf[1::2] = digits
out = bytes(buf)

if b":" in digits:
    # Rare long runs: each marker's true length is the distance to
    # the next run start (or to the end of the line).
    sb = start.to_bytes(n, "little")
    parts = out.split(b":")
    pieces = [parts[0]]
    pos = -1
    for part in parts[1:]:
        pos = Db.find(b":", pos + 1)
        nxt = sb.find(b"\x01", pos + 1)
        pieces.append(str((nxt if nxt >= 0 else n) - pos).encode())
        pieces.append(part)
    out = b"".join(pieces)

with open("/output/" + name[:-3] + ".out", "wb") as f:
    f.write(out)

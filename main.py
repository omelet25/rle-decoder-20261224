import os
from _struct import pack
from operator import itemgetter

TO_S = bytes.maketrans(b"abcdefghijklmnopqrstuvwxyz", b"s" * 26)
DIGITS = b"0123456789"
ZERO_CHUNK = b"\0" * 4096


def decode_small(data):
    parts = []
    append = parts.append
    i = 0
    n = len(data)
    while i < n:
        letter = data[i]
        i += 1
        count = data[i] - 48
        i += 1
        while i < n and 48 <= data[i] <= 57:
            count = count * 10 + data[i] - 48
            i += 1
        append(bytes([letter]) * count)
    append(b"\n")
    return b"".join(parts)


def decode_large(data):
    letters = data.translate(None, DIGITS)
    fmt = data.translate(TO_S)[1:] + b"s"
    table = [b""] * 256
    for code in range(97, 123):
        table[code] = bytes([code]) * 5000
    out = pack(fmt, *itemgetter(*letters)(table))
    if b"\0" in out:
        patched = bytearray(out)
        size = len(patched)
        i = patched.find(0)
        while i >= 0:
            letter = patched[i - 1]
            j = i
            while j + 4096 <= size and patched[j:j + 4096] == ZERO_CHUNK:
                j += 4096
            while j < size and patched[j] == 0:
                j += 1
            patched[i:j] = bytes([letter]) * (j - i)
            i = patched.find(0, j)
        out = bytes(patched)
    return out


def main():
    input_dir = os.environ.get("MAKEFUN_INPUT_DIR") or "/input"
    output_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    name = [entry for entry in os.listdir(input_dir)
            if entry.endswith(".in")][0]
    fd = os.open(input_dir + "/" + name, os.O_RDONLY)
    data = os.read(fd, 1048576)
    if len(data) == 1048576:
        parts = [data]
        while True:
            chunk = os.read(fd, 1048576)
            if not chunk:
                break
            parts.append(chunk)
        data = b"".join(parts)
    if data[-1:] == b"\n":
        data = data[:-1]
    if len(data) < 128:
        payload = decode_small(data)
        chunks = (payload,)
    else:
        chunks = (decode_large(data), b"\n")
    os.umask(0o022)
    out_fd = os.open(output_dir + "/" + name[:-3] + ".out",
                     os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o644)
    for chunk in chunks:
        view = memoryview(chunk)
        while view:
            written = os.write(out_fd, view)
            view = view[written:]
    os._exit(0)


main()

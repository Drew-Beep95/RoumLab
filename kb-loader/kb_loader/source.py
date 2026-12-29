"""Baca sumber dokumen 10: satu fail, atau satu folder fail .md yang digabung ikut nama (10-00 hingga 10-13).
Gabungan folder sama persis dengan dokumen asal, jadi parse, cincang dan ID rekod tidak berubah."""
import glob, os, re


def source_files(path):
    """Senarai fail sumber mengikut susunan gabungan."""
    if os.path.isdir(path):
        return sorted(glob.glob(os.path.join(path, "*.md")))
    return [path]


def read_source_bytes(path):
    out = b""
    for p in source_files(path):
        with open(p, "rb") as f:
            out += f.read()
    return out


def read_source(path):
    return read_source_bytes(path).decode("utf-8")


def relabel(message, path):
    """Tukar 'baris N' (nombor dalam teks gabungan) kepada 'FAIL baris M' supaya ralat menunjuk ke fail sebenar."""
    spans, start = [], 1
    for p in source_files(path):
        with open(p, "rb") as f:
            n = f.read().decode("utf-8").count("\n")
        spans.append((start, os.path.basename(p)))
        start += n
    if len(spans) == 1:
        return message

    def sub(m):
        line = int(m.group(1))
        name, first = spans[0][1], spans[0][0]
        for s, nm in spans:
            if s <= line:
                name, first = nm, s
        return "%s baris %d" % (name, line - first + 1)
    return re.sub(r"baris (\d+)", sub, message)

"""Shared helpers for the scripts: finding embroidery files in folders and zips, and loading them safely."""
import argparse
import concurrent.futures
import csv
import os
import struct
import sys
import zipfile
import zlib

import embread
import palettes

MAX_FILE = 64 * 1024 * 1024  # 64 MB: bigger than any real design
SIDE_FILES = ("inf", "edr", "rgb", "col")  # thread colors that some programs save next to a DST or EXP


class InputError(Exception):
    """Bad input; the message says why in plain words."""


def extension(name):
    return os.path.splitext(name)[1].lower().lstrip(".")


class Source:
    """One input file: a path on disk, or a member of the zip at that path."""

    def __init__(self, label, path, member=None, sides=()):
        self.label, self.path, self.member = label, path, member
        self.sides = sides  # color files with the same name

    def _read(self, name):
        if self.member is None:
            if os.path.getsize(name) > MAX_FILE:
                raise embread.EmbError("it is over 64 MB, far bigger than any embroidery design")
            with open(name, "rb") as fh:
                return fh.read()
        with zipfile.ZipFile(self.path) as z:
            if z.getinfo(name).file_size > MAX_FILE:
                raise embread.EmbError("it is over 64 MB, far bigger than any embroidery design")
            return z.read(name)

    def read(self):
        return self._read(self.member or self.path)

    def side_colors(self):
        for name in self.sides:
            threads = embread.side_colors(self._read(name), extension(name))
            if threads:
                return threads, os.path.basename(name)
        return [], ""


def _sides(name, neighbours):
    """Files called rose.inf or rose.dst.inf next to rose.dst. neighbours maps lower-case names to real ones."""
    stem = os.path.splitext(name)[0].lower()
    tries = ["%s.%s" % (s, e) for e in SIDE_FILES for s in (stem, name.lower())]
    return tuple(neighbours[t] for t in tries if t in neighbours)


def _pick(names, make):
    """Sources for the embroidery files among names, plus how many unsupported ones were passed over."""
    neighbours, out, passed = {n.lower(): n for n in names}, [], []
    for n in sorted(names, key=str.lower):
        ext = extension(n)
        if ext in embread.READERS:
            out.append(make(n, _sides(n, neighbours)))
        elif ext in embread.UNSUPPORTED:
            passed.append(n)
    return out, passed


def collect(inputs, recursive=True):
    """Expand paths (files, folders, .zip files) into Sources. Returns (sources, skipped notes)."""
    out, notes = [], []
    for raw in inputs:
        path = os.path.expanduser(raw)
        if not os.path.exists(path):
            raise InputError("%s doesn't exist (check the path; wrap it in quotes if it has spaces)" % raw)
        before = len(out)
        if os.path.isdir(path):
            for root, dirs, files in os.walk(path):
                dirs[:] = sorted(d for d in dirs if not d.startswith((".", "__MACOSX")))
                rel = os.path.relpath(root, path)
                got, passed = _pick([f for f in files if not f.startswith(".")], lambda n, sides: Source(
                    n if rel == "." else os.path.join(rel, n), os.path.join(root, n),
                    sides=tuple(os.path.join(root, s) for s in sides)))
                out += got
                _note_passed(passed, notes)
                for f in sorted(files):
                    if extension(f) == "zip":
                        out += _zip_sources(os.path.join(root, f), notes)
                if not recursive:
                    break
            if len(out) == before:
                notes.append("no embroidery files in %s" % raw)
        elif extension(path) == "zip":
            out += _zip_sources(path, notes)
            if len(out) == before:
                notes.append("no embroidery files inside %s" % raw)
        else:
            folder = os.path.dirname(path) or "."
            neighbours = {n.lower(): n for n in os.listdir(folder)}
            out.append(Source(os.path.basename(path), path,
                              sides=tuple(os.path.join(folder, s) for s in _sides(os.path.basename(path), neighbours))))
    return out, notes


def _note_passed(names, notes):
    for n in names:
        notes.append("%s: %s files can't be read" % (n, embread.UNSUPPORTED[extension(n)]))


def _zip_sources(path, notes):
    short = os.path.basename(path)
    try:
        with zipfile.ZipFile(path) as z:
            names = [i.filename for i in z.infolist() if not i.is_dir() and "__MACOSX" not in i.filename]
    except (zipfile.BadZipFile, OSError):
        notes.append("%s is not a readable zip file" % short)
        return []
    notes += ["%s inside %s is a zip in a zip; unzip it and pass it again" % (n, short)
              for n in names if extension(n) == "zip"]
    got, passed = _pick(names, lambda n, sides: Source("%s/%s" % (short, n), path, n, sides))
    _note_passed(passed, notes)
    return got


def load(source, colors=()):
    """(Design, None) or (None, reason). colors replaces the file's thread colors, in sewing order."""
    try:
        d = embread.load(source.read(), os.path.basename(source.label))
        if d.fmt != "emb":
            _color(d, source, colors)
        return d, None
    except embread.EmbError as e:
        return None, str(e)
    except (OSError, zipfile.BadZipFile, RuntimeError, zlib.error, EOFError) as e:
        return None, "couldn't read it (%s)" % e
    except (MemoryError, RecursionError, ValueError, IndexError, KeyError, TypeError, OverflowError, struct.error):
        return None, "it is too damaged to read"


def _color(d, source, colors):
    if colors:
        for b, t in zip(d.blocks, colors):
            b.thread = t
        if len(colors) != len(d.blocks):
            d.notes.append("%d colors were given and the design has %d; %s" % (
                len(colors), len(d.blocks), "the extra ones weren't used" if len(colors) > len(d.blocks)
                else "the rest keep the ones they had"))
        return
    if d.colors_known:
        return
    threads, name = source.side_colors()
    for b, t in zip(d.blocks, threads):
        b.thread = t
    if threads:
        d.notes.append("thread colors come from %s next to it" % name)
    if not d.colors_known:
        d.notes.append("%s files don't store thread colors, so the ones shown are made up to tell the parts apart; "
                       "use the maker's color list" % d.fmt.upper() if d.fmt in embread.NO_COLORS else
                       "the file doesn't say every thread color; the missing ones are made up")


def color_list(value):
    """argparse type for --colors: 'navy,#FF0000,white'."""
    try:
        return [palettes.parse_color(c) for c in value.split(",") if c.strip()]
    except ValueError as e:
        raise argparse.ArgumentTypeError(str(e))


def one_color(value):
    return color_list(value)[0].rgb if color_list(value) else None


def safe_stem(label, used):
    base = os.path.splitext(os.path.basename(label))[0] or "design"
    base = "".join(c if c.isalnum() or c in " ._-()&,+" else "_" for c in base).strip(" .") or "design"
    stem, n = base, 2
    while stem.lower() in used:
        stem = "%s (%d)" % (base, n)
        n += 1
    used.add(stem.lower())
    return stem


def write_csv(path, heads, rows):
    with open(path, "w", encoding="utf-8-sig", newline="") as fh:  # the BOM makes Excel read accents correctly
        w = csv.writer(fh)
        for r in [heads] + rows:
            # a leading = + - @ would run as a formula when the CSV is opened in a spreadsheet
            w.writerow(["'" + c if isinstance(c, str) and c[:1] in ("=", "+", "-", "@") else c for c in r])


def gather(inputs, recursive):
    """collect() for a script's main(): prints the problem and returns None when there is nothing to work on."""
    try:
        sources, notes = collect(inputs, recursive)
    except (InputError, OSError) as e:
        print("Error: %s" % e, file=sys.stderr)
        return None, []
    if not sources:
        print("Error: nothing to read: %s" % "; ".join(notes), file=sys.stderr)
        return None, []
    return sources, notes


def each(work, *lists):
    """[work(a, b...), ...] in several processes when there is enough to do. work must be a plain function."""
    if len(lists[0]) >= 8:
        try:
            with concurrent.futures.ProcessPoolExecutor() as pool:
                return list(pool.map(work, *lists, chunksize=4))
        except (OSError, ImportError, NotImplementedError, RuntimeError):
            pass  # some sandboxes don't allow worker processes
    return [work(*args) for args in zip(*lists)]

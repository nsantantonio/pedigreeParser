# Expand backcross notation in a Purdy pedigree into explicit crosses.
#
# In Purdy notation the backcross marker sits next to the cross symbol it
# belongs to, and n is the total number of times the recurrent parent was used:
#   A*n<cross>B  recurrent parent A on the left  (the nearest name to the left of the cross)
#   A<cross>n*B  recurrent parent B on the right (the nearest name to the right of the cross)
#
# The pedigree is read into a tree (highest cross level splits first; equal
# levels are read left to right), the backcrosses are added as extra crosses,
# and the tree is written back out. Crosses keep the level they were written
# with; crosses above an expanded backcross are raised so every level stays
# unambiguous: '/', '//', '/3/', '/4/', ...
#
# Examples:
# >>> formatBC("AAA*3/BB")
# 'AAA/3/AAA//AAA/BB'
# >>> formatBC("AAA/3*BB")
# 'AAA/BB//BB/3/BB'
# >>> formatBC("AA*2//BB/CC")
# 'AA/3/AA//BB/CC'
# >>> formatBC("SS8641// McCormick*2 / Ning7840")
# 'SS8641/3/McCormick//McCormick/Ning7840'
# >>> formatBC("D/A*3/3/B//C")
# 'A/5/A/4/D/A/3/B//C'
#
# Nested information in (), [] or {} stays attached to its name and is not expanded:
# >>> formatBC("Shirley(VA03W-409)*2/Sr26recA")
# 'Shirley(VA03W-409)//Shirley(VA03W-409)/Sr26recA'
#
# Pedigrees without a backcross marker are returned unchanged.
# A '*' that is not of the form name*n<cross> or <cross>n*name with n from 2 to 9
# (e.g. the typo 'A/*2B/C', or TAM*114) is left as it is.

import re

# cross symbols: /n/ (n >= 2), //, /
CROSS_RE = re.compile(r'/(\d+)/|//|/')
# backcross counts are a single digit, 2-9 (so a name like TAM*114 is left alone)
LEFT_BC_RE = re.compile(r'^(.*?)\s*\*\s*([2-9])$')   # "McCormick*2"
RIGHT_BC_RE = re.compile(r'^([2-9])\s*\*\s*(.*)$')   # "3*BB"


def _level(sym):
    if sym == "/":
        return 1
    if sym == "//":
        return 2
    return int(sym.strip("/"))


def _symbol(level):
    if level == 1:
        return "/"
    if level == 2:
        return "//"
    return "/" + str(level) + "/"


def _tokenize(ped):
    """Split a pedigree into names and crosses (level, left multiplier, right multiplier)."""
    names, levels = [], []
    pos = 0
    for m in CROSS_RE.finditer(ped):
        names.append(ped[pos:m.start()].strip())
        levels.append(_level(m.group(0)))
        pos = m.end()
    names.append(ped[pos:].strip())

    # attach backcross multipliers to the cross they sit next to
    lmult = [1] * len(levels)
    rmult = [1] * len(levels)
    for i in range(len(levels)):
        left = LEFT_BC_RE.match(names[i])
        if left and left.group(1):
            names[i] = left.group(1).strip()
            lmult[i] = int(left.group(2))
        right = RIGHT_BC_RE.match(names[i + 1])
        if right and right.group(2):
            names[i + 1] = right.group(2).strip()
            rmult[i] = int(right.group(1))
    return names, list(zip(levels, lmult, rmult))


def _leftmost(node):
    while isinstance(node, tuple):
        node = node[0]
    return node


def _rightmost(node):
    while isinstance(node, tuple):
        node = node[1]
    return node


def _build(names, crosses):
    """Build a binary tree (female, male, written level) from names and crosses."""
    if not crosses:
        return names[0]
    top = max(c[0] for c in crosses)
    # equal levels are read left to right, so split on the last one
    k = max(i for i, c in enumerate(crosses) if c[0] == top)
    _, lmult, rmult = crosses[k]
    left = _build(names[:k + 1], crosses[:k])
    right = _build(names[k + 1:], crosses[k + 1:])
    node = (left, right, crosses[k][0])  # keep the cross level as written
    # recurrent parent on the left: cross it back on (lmult - 1) more times
    rec = _rightmost(left)
    for _ in range(lmult - 1):
        node = (rec, node, 0)
    # recurrent parent on the right
    rec = _leftmost(right)
    for _ in range(rmult - 1):
        node = (node, rec, 0)
    return node


def _write(node):
    """Write a tree back to a Purdy string; returns (string, level).
    A cross keeps its written level unless the crosses under it now need a higher one."""
    if not isinstance(node, tuple):
        return node, 0
    ls, ll = _write(node[0])
    rs, rl = _write(node[1])
    level = max(ll + 1, rl + 1, node[2])
    return ls + _symbol(level) + rs, level


def _mask(ped):
    """Hide nested information in (), [] or {} so its crosses are not read as top-level ones."""
    saved = []
    out, depth, start = [], 0, 0
    for i, ch in enumerate(ped):
        if ch in "([{":
            if depth == 0:
                start = i
            depth += 1
        elif ch in ")]}" and depth > 0:
            depth -= 1
            if depth == 0:
                out.append("\x00" + str(len(saved)) + "\x00")
                saved.append(ped[start:i + 1])
        elif depth == 0:
            out.append(ch)
    if depth > 0:  # unbalanced brackets: give up on masking
        return ped, []
    return "".join(out), saved


def _unmask(ped, saved):
    return re.sub("\x00(\\d+)\x00", lambda m: saved[int(m.group(1))], ped)


def formatBC(ped):
    masked, saved = _mask(ped)
    names, crosses = _tokenize(masked)
    if all(lm == 1 and rm == 1 for _, lm, rm in crosses):
        return ped  # no backcross marker that we recognise: leave untouched
    return _unmask(_write(_build(names, crosses))[0], saved)

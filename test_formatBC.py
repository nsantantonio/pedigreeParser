# Tests for backcross expansion and for parsing backcross pedigrees end to end.
# Run with:  python3 test_formatBC.py   (or: pytest test_formatBC.py)

import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from formatBC import formatBC

# (pedigree, expected expansion)
CASES = [
    ("AAA*3/BB", "AAA/3/AAA//AAA/BB"),            # recurrent parent on the left
    ("AAA/3*BB", "AAA/BB//BB/3/BB"),              # recurrent parent on the right
    ("AA*2//BB/CC", "AA/3/AA//BB/CC"),
    ("McCormick*2/Ning7840", "McCormick//McCormick/Ning7840"),
    ("SS8641// McCormick*2 / Ning7840", "SS8641/3/McCormick//McCormick/Ning7840"),  # MDC07026-F2-19-13-1
    ("SS8641//McCormick*2/Ning7840", "SS8641/3/McCormick//McCormick/Ning7840"),
    ("D/A*3/3/B//C", "A/5/A/4/D/A/3/B//C"),
    ("A*2/B//C*2/D", "A//A/B/3/C//C/D"),          # two backcrosses
    ("Shirley(VA03W-409)*2/Sr26recA", "Shirley(VA03W-409)//Shirley(VA03W-409)/Sr26recA"),  # nested info kept
    ("Pioneer26R38/ 2*GA961565-2E46", "Pioneer26R38/GA961565-2E46//GA961565-2E46"),
    # left unchanged
    ("A/B//C", "A/B//C"),
    ("A/*2B/C", "A/*2B/C"),                       # typo, not a backcross
    ("TAM*114/B", "TAM*114/B"),                   # asterisk in a name, not a 2-9 count
    ("P992231A1-2-1 / LA01*425 (PION2571/Y91-6B) // Shirley (VA03W-409)",
     "P992231A1-2-1 / LA01*425 (PION2571/Y91-6B) // Shirley (VA03W-409)"),
]

# (line, pedigree, expected rows of line/mother/father from parsePed.py)
PARSE_CASES = [
    ("MDC07026-F2-19-13-1", "SS8641// McCormick*2 / Ning7840", [
        ["MDC07026-F2-19-13-1", "SS8641", "McCormick//McCormick/Ning7840"],
        ["McCormick//McCormick/Ning7840", "McCormick", "McCormick/Ning7840"],
        ["McCormick/Ning7840", "McCormick", "Ning7840"],
    ]),
    ("UX1334-4", "Shirley/3/Shirley(VA03W-409)/ Sr26recA//Shirley", [
        ["UX1334-4", "Shirley", "Shirley/Sr26recA//Shirley"],
        ["Shirley/Sr26recA//Shirley", "Shirley/Sr26recA", "Shirley"],
        ["Shirley/Sr26recA", "Shirley", "Sr26recA"],
    ]),
]


def test_formatBC():
    for ped, expected in CASES:
        got = formatBC(ped)
        assert got == expected, "formatBC(%r) gave %r, expected %r" % (ped, got, expected)


def test_parsePed_backcross():
    with tempfile.TemporaryDirectory() as tmp:
        for line, ped, expected in PARSE_CASES:
            infile = os.path.join(tmp, "in.csv")
            out = os.path.join(tmp, "out")
            with open(infile, "w") as f:
                f.write(line + "," + ped + "\n")
            subprocess.run([sys.executable, "-W", "ignore", os.path.join(HERE, "parsePed.py"),
                            "-f", infile, "-o", out, "-n"],
                           check=True, timeout=30, capture_output=True, cwd=HERE)
            with open(out + ".ped") as f:
                rows = [r.rstrip("\n").split("\t") for r in f if r.strip()]
            assert rows == expected, "%s parsed as %r" % (line, rows)


if __name__ == "__main__":
    test_formatBC()
    test_parsePed_backcross()
    print("all tests passed")

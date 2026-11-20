#!/usr/bin/env python3
"""Turn a linear expression into step-by-step formulas for board.

Example:
    ./simplify_steps.py "2x+4-2+4x-6x+42x-5" -o steps.txt
    ./board steps.txt steps.mp4 --auto-speed 0 --max-scene-seconds 0

Only one variable and integer coefficients are supported.  The generated
file contains one $...$ formula per step; board renders each as its own
scene, so no column arithmetic is shown.
"""

import argparse
import re
import sys

TERM = re.compile(r"([+-]?)(\d*)([A-Za-z]*)")


def parse(expr: str, var: str) -> list[tuple[int, str]]:
    """Parse a sum of signed integer terms into (coefficient, variable) pairs."""
    compact = "".join(expr.split())
    terms: list[tuple[int, str]] = []
    pos = 0
    while pos < len(compact):
        m = TERM.match(compact, pos)
        if not m or m.end() == pos:
            raise ValueError(f"unexpected input near {compact[pos:]!r}")
        sign, digits, name = m.groups()
        if not digits and not name:
            raise ValueError(f"term without a number at {compact[pos:]!r}")
        if name and name != var:
            raise ValueError(f"only {var!r} is supported (found {name!r})")
        coef = int(digits) if digits else 1
        if sign == "-":
            coef = -coef
        if coef:
            terms.append((coef, name))
        pos = m.end()
    if not terms:
        raise ValueError("expression has no terms")
    return terms


def fmt(terms: list[tuple[int, str]]) -> str:
    """Format terms as a single algebra expression."""
    if not terms:
        return "0"
    parts: list[str] = []
    for coef, var in terms:
        body = f"{abs(coef)}{var}" if var and abs(coef) != 1 else (var if var else str(abs(coef)))
        if not parts:
            parts.append(("-" if coef < 0 else "") + body)
        else:
            parts.append((" - " if coef < 0 else " + ") + body)
    return "".join(parts)


def steps(terms: list[tuple[int, str]], var: str) -> list[str]:
    xs = [t for t in terms if t[1] == var]
    cs = [t for t in terms if not t[1]]

    out = [fmt(terms)]

    def emit(step: str) -> None:
        if step != out[-1]:
            out.append(step)

    if xs and cs:
        emit(fmt(xs + cs))

    # Combine the variable terms one at a time, left to right.
    running = 0
    for i, (coef, _) in enumerate(xs):
        running += coef
        head = [(running, var)] if running else []
        emit(fmt(head + xs[i + 1 :] + cs))

    # Then combine the constant terms.
    total_x = running if xs else 0
    running = 0
    for i, (coef, _) in enumerate(cs):
        running += coef
        head = [(total_x, var)] if total_x else []
        emit(fmt(head + [(running, "")] + cs[i + 1 :]))

    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("expression", help="linear expression, e.g. '2x+4-2+4x'")
    ap.add_argument("-v", "--var", default="x", help="variable name (default: x)")
    ap.add_argument("-o", "--output", help="write the step file here (default: stdout)")
    args = ap.parse_args()

    try:
        terms = parse(args.expression, args.var)
    except ValueError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1

    lines = [
        f"# Generated from: {args.expression}",
        "# Render with: ./board STEPS.txt STEPS.mp4 --auto-speed 0 --max-scene-seconds 0",
    ]
    lines += [f"${step}$" for step in steps(terms, args.var)]
    text = "\n".join(lines) + "\n"

    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(text)
    else:
        sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())

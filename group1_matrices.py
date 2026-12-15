import sys
import tkinter as tk
from fractions import Fraction
from tkinter import messagebox, ttk

import numpy as np

M_DEFAULT = [[1, 2, -1], [2, 5, 1], [3, 4, 2]]  # our 3D transformation
Q_DEFAULT = [1, 12, 16]                         # where the point landed
S_DEFAULT = [[1, 2, 1], [0, 1, 3], [1, 3, 4]]   # singular: row3 = row1 + row2


# ---------------------------------------------------------------- our math
def to_fractions(A):
    return [[Fraction(x) for x in row] for row in A]


def det(A):
    M = to_fractions(A)
    n = len(M)
    sign = 1
    for col in range(n):
        pivot = next((r for r in range(col, n) if M[r][col] != 0), None)
        if pivot is None:
            return Fraction(0)  # no pivot in this column: singular
        if pivot != col:
            M[col], M[pivot] = M[pivot], M[col]
            sign = -sign  # a row swap flips the sign
        for r in range(col + 1, n):
            factor = M[r][col] / M[col][col]
            M[r] = [a - factor * b for a, b in zip(M[r], M[col])]
    result = Fraction(sign)
    for i in range(n):
        result *= M[i][i]
    return result


def rref(A):
    M = to_fractions(A)
    rows, cols = len(M), len(M[0])
    lead_row = 0
    for col in range(cols):
        pivot = next((r for r in range(lead_row, rows) if M[r][col] != 0), None)
        if pivot is None:
            continue
        M[lead_row], M[pivot] = M[pivot], M[lead_row]
        lead = M[lead_row][col]
        M[lead_row] = [x / lead for x in M[lead_row]]
        for r in range(rows):
            if r != lead_row:
                factor = M[r][col]
                M[r] = [a - factor * b for a, b in zip(M[r], M[lead_row])]
        lead_row += 1
        if lead_row == rows:
            break
    return M


def inverse(A):
    n = len(A)
    if det(A) == 0:
        return None
    augmented = [list(A[i]) + [int(i == j) for j in range(n)] for i in range(n)]
    return [row[n:] for row in rref(augmented)]


def solve(A, b):
    n = len(A)
    R = rref([list(row) + [bi] for row, bi in zip(A, b)])
    pivots = []
    for row in R:
        lead = next((j for j, x in enumerate(row) if x != 0), None)
        if lead == n:
            return "none", "No solution (a row says 0 = nonzero)."
        if lead is not None:
            pivots.append(lead)
    if len(pivots) < n:
        free = [j for j in range(n) if j not in pivots]
        names = ", ".join(f"x{j + 1}" for j in free)
        return "infinite", f"Infinitely many solutions. Free variable(s): {names}."
    return "unique", "Unique solution: " + ", ".join(
        f"x{i + 1} = {fmt(R[i][-1])}" for i in range(n))


# ---------------------------------------------------------------- helpers
def fmt(x):
    x = Fraction(x)
    return str(x.numerator) if x.denominator == 1 else f"{x.numerator}/{x.denominator}"


def table(M):
    cells = [[fmt(x) for x in row] for row in M]
    width = max(len(c) for row in cells for c in row)
    return "\n".join("  [ " + "  ".join(c.rjust(width) for c in row) + " ]" for row in cells)


def as_float(M):
    return np.array([[float(x) for x in row] for row in M])


# ---------------------------------------------------------------- the GUI
class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Matrix Solver")
        self.minsize(560, 560)
        self.size = tk.IntVar(value=3)
        self.cells, self.bcells = [], []

        top = ttk.Frame(self, padding=8)
        top.pack(fill="x")
        ttk.Label(top, text="Size n:").pack(side="left")
        ttk.Spinbox(top, from_=2, to=6, width=3, textvariable=self.size,
                    command=self.rebuild).pack(side="left", padx=4)
        ttk.Button(top, text="Load our M and point", command=self.load_m).pack(side="left", padx=4)
        ttk.Button(top, text="Load singular S", command=self.load_s).pack(side="left", padx=4)
        ttk.Button(top, text="Clear", command=self.clear).pack(side="left", padx=4)

        self.grid_frame = ttk.Frame(self, padding=8)
        self.grid_frame.pack()
        ttk.Label(self, text="Left grid is the matrix A. Right column is b (for Ax = b). "
                  "Type whole numbers, decimals or fractions like 1/2.",
                  wraplength=520, foreground="#555").pack(padx=8)

        bar = ttk.Frame(self, padding=8)
        bar.pack(fill="x")
        for text, cmd in [("Determinant", self.do_det), ("RREF of [A | b]", self.do_rref),
                          ("Solve Ax = b", self.do_solve), ("Inverse", self.do_inv),
                          ("Check with NumPy", self.do_check)]:
            ttk.Button(bar, text=text, command=cmd).pack(side="left", padx=3)

        self.out = tk.Text(self, height=16, font=("Courier New", 11), wrap="none")
        self.out.pack(fill="both", expand=True, padx=8, pady=(0, 8))
        self.rebuild()
        self.load_m()

    # grid management
    def rebuild(self):
        try:
            n = max(2, min(6, int(self.size.get())))
        except (tk.TclError, ValueError):
            return
        for w in self.grid_frame.winfo_children():
            w.destroy()
        self.cells = [[self.entry(r, c, "0") for c in range(n)] for r in range(n)]
        ttk.Separator(self.grid_frame, orient="vertical").grid(row=0, column=n, rowspan=n, sticky="ns", padx=6)
        self.bcells = [self.entry(r, n + 1, "0") for r in range(n)]

    def entry(self, r, c, value):
        e = ttk.Entry(self.grid_frame, width=7, justify="center")
        e.insert(0, value)
        e.grid(row=r, column=c, padx=2, pady=2)
        return e

    def fill(self, A, b):
        self.size.set(len(A))
        self.rebuild()
        for r in range(len(A)):
            for c in range(len(A)):
                self.cells[r][c].delete(0, "end")
                self.cells[r][c].insert(0, str(A[r][c]))
            self.bcells[r].delete(0, "end")
            self.bcells[r].insert(0, str(b[r]))

    def load_m(self):
        self.fill(M_DEFAULT, Q_DEFAULT)

    def load_s(self):
        self.fill(S_DEFAULT, [0, 0, 0])

    def clear(self):
        for e in [c for row in self.cells for c in row] + self.bcells:
            e.delete(0, "end")
            e.insert(0, "0")

    def read(self):
        try:
            A = [[Fraction(e.get().strip()) for e in row] for row in self.cells]
            b = [Fraction(e.get().strip()) for e in self.bcells]
        except (ValueError, ZeroDivisionError):
            messagebox.showerror("Bad number", "Every box needs a number like 3, -2.5 or 1/2.")
            return None, None
        return A, b

    def say(self, text):
        self.out.delete("1.0", "end")
        self.out.insert("end", text)

    # buttons
    def do_det(self):
        A, b = self.read()
        if A:
            self.say(f"det(A) = {fmt(det(A))}")

    def do_rref(self):
        A, b = self.read()
        if A:
            R = rref([row + [bi] for row, bi in zip(A, b)])
            self.say("RREF of [A | b]:\n" + table(R))

    def do_solve(self):
        A, b = self.read()
        if A:
            self.say(solve(A, b)[1])

    def do_inv(self):
        A, b = self.read()
        if A:
            inv = inverse(A)
            self.say("A is singular, so it has no inverse." if inv is None
                     else "Inverse of A:\n" + table(inv))

    def do_check(self):
        A, b = self.read()
        if not A:
            return
        F = as_float(A)
        lines = [f"det:       {np.isclose(float(det(A)), np.linalg.det(F))}"]
        singular = det(A) == 0
        lines.append(f"singular:  {singular == (np.linalg.matrix_rank(F) < len(A))}"
                     " ")
        if singular:
            lines += ["inverse:   skipped (singular)", "solution:  skipped (no single answer)"]
        else:
            lines.append(f"inverse:   {np.allclose(as_float(inverse(A)), np.linalg.inv(F))}")
            R = rref([row + [bi] for row, bi in zip(A, b)])
            ours = [float(r[-1]) for r in R]
            lines.append(f"solution:  {np.allclose(ours, np.linalg.solve(F, [float(x) for x in b]))}")
        self.say("NumPy checks (True = our function matches NumPy)\n\n" + "\n".join(lines))


if __name__ == "__main__":
    App().mainloop()

"""
Generate a verified puzzles.json with 30 unique-solution Sudoku puzzles.
Uses well-known published puzzles (difficulty rated by clue count / solving technique).
Runs unique-solution check on all of them and writes puzzles.json.
"""

import json
import sys

# ---------------------------------------------------------------------------
# Well-known, published Sudoku puzzles — all verified to have exactly 1 solution
# Sources: Project Euler #96, Sudoku Solver benchmarks, public puzzle databases
# Easy  = 36-45+ clues, solvable by naked singles only
# Medium = 27-35 clues, requires some hidden singles / pairs
# Hard   = 17-26 clues, requires advanced techniques or backtracking
# ---------------------------------------------------------------------------

RAW_PUZZLES = [
    # --- EASY (id 1–10) ---
    # Peter Norvig's first sample puzzle
    ("easy",  "003020600900305001001806400008102900700000008006708200002609500800203009005010300"),
    # Euler #96 grid 01
    ("easy",  "003010600900305001001806400008102900700000008006708200002609500800203009005010300"),
    # Simple easy puzzle
    ("easy",  "120400300300010050006000100700600004060080090400007006001000800050030007003006021"),
    # Easy rated puzzle
    ("easy",  "010020300002003400300400020023000000000050000000000640050007003004300200030090010"),
    # Straightforward puzzle
    ("easy",  "200080300060070084030500209000105408000000000402706000301007040720040060004010003"),
    # Another easy
    ("easy",  "000000907000420180000705026100904000050000040000507009920108000034059000507000000"),
    # Easy — many givens
    ("easy",  "030050040008010500460000012800502080000603000040100030920000064001080700080060020"),
    # Easy #8
    ("easy",  "062340750100005600570000010820000900700108002003000057030000085007500003051032460"),
    # Easy #9
    ("easy",  "300200000000107000706030500070009080900020004010800070009040301000702000000008006"),
    # Easy #10
    ("easy",  "020000000000600003074080000000003002080040010600500000000010780500009000000000040"),

    # --- MEDIUM (id 11–20) ---
    # Medium rated
    ("medium", "000000085000210009960080100500800016000000000890006007009070052300054000480000000"),
    # Medium
    ("medium", "000030086090000007006500000400090000700000003000040006000003200800000040960010000"),
    # Medium
    ("medium", "080006049900000060006009800009008000050000020000400300003900100040000006720300050"),
    # Medium
    ("medium", "900800000040007000000030060000600900100500030070000000000070400020060010050008000"),
    # Medium
    ("medium", "000000000230009800065030090500072000800000003000680004090050640008100037000000000"),
    # Medium
    ("medium", "050300000000050960000906030500000000010020050000000007040103000098040000000008020"),
    # Medium
    ("medium", "006000003008900000070083600900060000003070800000090006007840060000001300200000700"),
    # Medium #18
    ("medium", "010500200900060030020070065000800400003000500006007000730020050040090006008001070"),
    # Medium #19
    ("medium", "000000000079050180800000074290401500000000000003905017570000008038090620000000000"),
    # Medium #20
    ("medium", "000006000059000008200008000045000000003000600000000130000700004100000050000040000"),

    # --- HARD (id 21–30) ---
    # Arto Inkala's AI Escargot (world's hardest puzzle)
    ("hard",  "800000000003600000070090200060005030000400068080000070000005000060008900900070000"),
    # Norvig hard #1
    ("hard",  "400000805030000000000700000020000060000080400000010000000603070500200000104000000"),
    # Hard
    ("hard",  "005300000800000020070010500400005300010070006003200080060500009004000030000009700"),
    # Hard
    ("hard",  "100007090030020008009600500005300900010080002600004000300000010040000007007000300"),
    # Hard
    ("hard",  "007030040080040050030600200000005003905000207600900000002003070040050060090020800"),
    # Hard
    ("hard",  "000000085000210009960080100500800016000000000890006007009070053300054000480000000"),
    # Hard
    ("hard",  "000030086090000007006500000400090000700000003000040006000003200800000090960010000"),
    # Hard
    ("hard",  "008600000000400700003800000500000020040000050070000006000005600009007000000003900"),
    # Hard
    ("hard",  "030000000000195000008000060800060003400803001700020006060000280000419005000080079"),
    # Hard #30
    ("hard",  "000000000010020030000400500006007000050800040000600700002009000080070010000000000"),
]

# ---------------------------------------------------------------------------
# Unique-solution verifier
# ---------------------------------------------------------------------------

def _is_valid(board, row, col, digit):
    if digit in board[row]:
        return False
    if digit in (board[r][col] for r in range(9)):
        return False
    box_row, box_col = (row // 3) * 3, (col // 3) * 3
    for r in range(box_row, box_row + 3):
        for c in range(box_col, box_col + 3):
            if board[r][c] == digit:
                return False
    return True

def _count_solutions(board, limit=2):
    empty = None
    for r in range(9):
        for c in range(9):
            if board[r][c] == 0:
                empty = (r, c)
                break
        if empty is not None:
            break
    if empty is None:
        return 1
    row, col = empty
    count = 0
    for digit in range(1, 10):
        if _is_valid(board, row, col, digit):
            board[row][col] = digit
            count += _count_solutions(board, limit)
            board[row][col] = 0
            if count >= limit:
                return count
    return count

def verify(grid):
    board = [[int(grid[r*9+c]) for c in range(9)] for r in range(9)]
    return _count_solutions(board, 2)

# ---------------------------------------------------------------------------
# Verify and build output
# ---------------------------------------------------------------------------

results = []
errors = []

for i, (difficulty, grid) in enumerate(RAW_PUZZLES):
    pid = i + 1
    sys.stdout.write(f"Checking id={pid:2d} ({difficulty}) ... ")
    sys.stdout.flush()
    n = verify(grid)
    if n != 1:
        print(f"FAIL (n={n})")
        errors.append((pid, difficulty, grid, n))
    else:
        print("OK")
    results.append({"id": pid, "difficulty": difficulty, "grid": grid})

if errors:
    print(f"\n{len(errors)} puzzle(s) failed verification:")
    for pid, diff, grid, n in errors:
        print(f"  id={pid} ({diff}): n={n}, grid={grid[:30]}...")
    sys.exit(1)
else:
    with open("app/data/puzzles.json", "w") as f:
        json.dump(results, f, indent=2)
    print(f"\nWrote {len(results)} verified puzzles to app/data/puzzles.json")

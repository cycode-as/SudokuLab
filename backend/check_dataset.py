"""Check which puzzles in the dataset have 0 or multiple solutions."""
import json
from pathlib import Path

data_path = Path("app/data/puzzles.json")
with open(data_path) as f:
    puzzles = json.load(f)


def is_valid_placement(board, row, col, digit):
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


def count_solutions(board, limit=2):
    empty = None
    for r in range(9):
        for c in range(9):
            if board[r][c] == 0:
                empty = (r, c)
                break
        if empty:
            break
    if empty is None:
        return 1
    row, col = empty
    count = 0
    for digit in range(1, 10):
        if is_valid_placement(board, row, col, digit):
            board[row][col] = digit
            count += count_solutions(board, limit)
            board[row][col] = 0
            if count >= limit:
                return count
    return count


bad = []
for p in puzzles:
    grid = p["grid"]
    board = [[int(grid[r * 9 + c]) for c in range(9)] for r in range(9)]
    n = count_solutions(board, 2)
    status = "OK" if n == 1 else f"BAD (solutions={n})"
    if n != 1:
        bad.append(p["id"])
    print(f'id={p["id"]:2d}  difficulty={p["difficulty"]:6s}  {status}')

print()
if bad:
    print(f"Puzzles with issues: {bad}")
else:
    print("All 30 puzzles have exactly one solution.")

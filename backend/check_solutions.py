import json
from pathlib import Path

data = json.loads(Path('app/data/puzzles.json').read_text())

def is_valid(board, r, c, d):
    if d in board[r]: return False
    if d in (board[i][c] for i in range(9)): return False
    br, bc = (r//3)*3, (c//3)*3
    for i in range(br, br+3):
        for j in range(bc, bc+3):
            if board[i][j] == d: return False
    return True

def count_solutions(board, limit=2):
    empty = None
    for r in range(9):
        for c in range(9):
            if board[r][c] == 0:
                empty = (r, c); break
        if empty: break
    if empty is None: return 1
    r, c = empty
    count = 0
    for d in range(1, 10):
        if is_valid(board, r, c, d):
            board[r][c] = d
            count += count_solutions(board, limit)
            board[r][c] = 0
            if count >= limit: return count
    return count

issues = []
for entry in data:
    grid = entry['grid']
    board = [[int(grid[r*9+c]) for c in range(9)] for r in range(9)]
    n = count_solutions(board, 2)
    status = "OK" if n == 1 else f"BAD ({n} solutions)"
    if n != 1:
        issues.append(entry['id'])
    print(f"ID {entry['id']:2d} ({entry['difficulty']:6s}): {status}")

print(f"\nIssues found in IDs: {issues}")

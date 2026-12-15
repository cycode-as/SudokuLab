import json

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

with open('app/data/puzzles.json') as f:
    puzzles = json.load(f)

for p in puzzles:
    board = [[int(p['grid'][r*9+c]) for c in range(9)] for r in range(9)]
    n = _count_solutions(board, 2)
    status = 'OK' if n == 1 else f'BAD (n={n})'
    pid = p['id']
    diff = p['difficulty']
    print(f"  id={pid:2d}  difficulty={diff:6s}  {status}")

#!/usr/bin/env python3
"""God Of Blunder 1234: a deliberately bad, legal, standard-chess UCI engine.
Copyright (C) 2026. SPDX-License-Identifier: GPL-3.0-or-later
"""
import math
import sys
import threading
import time
from dataclasses import dataclass, field

try:
    import chess
except ImportError:
    print('Missing dependency. Run: python3 -m pip install -r requirements.txt', file=sys.stderr, flush=True)
    raise SystemExit(1)

NAME = 'God Of Blunder 1234'
MATE = 100000
VALUES = {chess.PAWN: 100, chess.KNIGHT: 320, chess.BISHOP: 330,
          chess.ROOK: 500, chess.QUEEN: 900, chess.KING: 0}
_OUTPUT = threading.Lock()


def send(line):
    with _OUTPUT:
        print(line, flush=True)


class Interrupted(Exception):
    pass


@dataclass
class Task:
    board: object
    deadline: object
    max_depth: int
    node_limit: object = None
    infinite: bool = False
    cancel: threading.Event = field(default_factory=threading.Event)
    publish: bool = True
    nodes: int = 0
    thread: object = None


class Engine:
    def __init__(self):
        self.board = chess.Board()
        self.task = None
        self.overhead = 150
        self.max_depth = 4
        self.eval_cache = {}

    def stop(self, publish=True):
        task = self.task
        if task is not None:
            if not publish:
                task.publish = False
            task.cancel.set()
            task.thread.join()
            self.task = None

    def check(self, task):
        if task.cancel.is_set():
            raise Interrupted()
        if task.deadline is not None and time.monotonic() >= task.deadline:
            raise Interrupted()
        if task.node_limit is not None and task.nodes >= task.node_limit:
            raise Interrupted()

    def evaluate(self, board):
        # Cache only a history-independent static score; search/draw scores
        # are never reused across different repetition histories.
        key = board.board_fen()
        white_score = self.eval_cache.get(key)
        if white_score is None:
            white_score = 0
            for square, piece in board.piece_map().items():
                rank = chess.square_rank(square)
                file = chess.square_file(square)
                advance = rank if piece.color else 7 - rank
                center = 7 - abs(2 * file - 7) - abs(2 * rank - 7)
                positional = 0
                if piece.piece_type == chess.PAWN:
                    positional = advance * 7 + center * 2
                elif piece.piece_type in (chess.KNIGHT, chess.BISHOP):
                    positional = center * 5
                elif piece.piece_type == chess.ROOK:
                    positional = advance * 2
                white_score += (1 if piece.color else -1) * (VALUES[piece.piece_type] + positional)
            if len(self.eval_cache) >= 20000:
                self.eval_cache.clear()
            self.eval_cache[key] = white_score
        return white_score if board.turn == chess.WHITE else -white_score

    @staticmethod
    def move_order(board, move):
        victim = board.piece_at(move.to_square)
        attacker = board.piece_at(move.from_square)
        value = (VALUES[victim.piece_type] * 10 if victim else 0)
        if board.is_en_passant(move):
            value += 1000
        if attacker and board.is_capture(move):
            value -= VALUES[attacker.piece_type]
        if move.promotion:
            value += VALUES[move.promotion] * 10
        if board.gives_check(move):
            value += 500
        return value

    def negamax(self, board, depth, alpha, beta, ply, task):
        self.check(task)
        task.nodes += 1
        moves = list(board.legal_moves)
        if not moves:
            return -MATE + ply if board.is_check() else 0
        if (board.is_insufficient_material() or board.halfmove_clock >= 100
                or board.is_repetition(3)):
            return 0
        if depth <= 0:
            return self.evaluate(board)
        moves.sort(key=lambda move: self.move_order(board, move), reverse=True)
        best = -math.inf
        for move in moves:
            self.check(task)
            board.push(move)
            try:
                value = -self.negamax(board, depth - 1, -beta, -alpha, ply + 1, task)
            finally:
                board.pop()
            best = max(best, value)
            alpha = max(alpha, value)
            if alpha >= beta:
                break
        return best

    def search(self, task):
        board = task.board
        legal = list(board.legal_moves)
        # An immediate legal fallback exists before any interruptible work.
        best_move = legal[0] if legal else None
        best_score = 0
        start = time.monotonic()
        try:
            if legal:
                # First evaluate every move cheaply, so an interruption during
                # deeper search still leaves a deliberately poor legal move.
                scores = []
                for move in legal:
                    self.check(task)
                    board.push(move)
                    try:
                        if board.is_checkmate():
                            score = MATE - 1
                        elif board.is_stalemate() or board.is_insufficient_material():
                            score = 0
                        else:
                            score = -self.evaluate(board)
                    finally:
                        board.pop()
                    scores.append((score, move.uci(), move))
                scores.sort(key=lambda item: (item[0], item[1]))
                best_score, _, best_move = scores[0]
                ordered = [item[2] for item in scores]
                for depth in range(1, task.max_depth + 1):
                    completed = []
                    partial_best = None
                    for move in ordered:
                        self.check(task)
                        board.push(move)
                        try:
                            # After our intentional mistake, BOTH sides are
                            # assumed to play normally. In particular, the
                            # opponent is assumed to exploit the mistake.
                            score = -self.negamax(board, depth - 1, -math.inf, math.inf, 1, task)
                        finally:
                            board.pop()
                        completed.append((score, move.uci(), move))
                        if partial_best is None or (score, move.uci()) < partial_best[:2]:
                            partial_best = (score, move.uci(), move)
                        # A proven immediate forced loss is a useful result
                        # even if a later root move exhausts the time budget.
                        if score <= -MATE + 2:
                            best_score, _, best_move = partial_best
                    completed.sort(key=lambda item: (item[0], item[1]))
                    best_score, _, best_move = completed[0]
                    ordered = [item[2] for item in completed]
                    if task.publish:
                        elapsed = max(0, int((time.monotonic() - start) * 1000))
                        if abs(best_score) >= MATE - 100:
                            plies = MATE - abs(best_score)
                            mate = max(1, (plies + 1) // 2) * (1 if best_score > 0 else -1)
                            score_text = 'mate ' + str(mate)
                        else:
                            score_text = 'cp ' + str(int(best_score))
                        send('info depth {} score {} nodes {} time {} pv {}'.format(
                            depth, score_text, task.nodes, elapsed, best_move.uci()))
                    if best_score <= -MATE + 2:
                        break
                if task.infinite:
                    task.cancel.wait()
        except Interrupted:
            pass
        except Exception as exc:
            # Keep diagnostics off stdout and retain the legal fallback.
            print('Search error: ' + str(exc), file=sys.stderr, flush=True)
        finally:
            if task.publish:
                send('bestmove ' + (best_move.uci() if best_move else '0000'))

    def position(self, tokens):
        self.stop(publish=False)
        if not tokens:
            raise ValueError('missing position')
        if tokens[0] == 'startpos':
            board = chess.Board()
            i = 1
        elif tokens[0] == 'fen':
            if len(tokens) < 7:
                raise ValueError('FEN requires six fields')
            board = chess.Board(' '.join(tokens[1:7]))
            if not board.is_valid():
                raise ValueError('invalid standard-chess FEN')
            i = 7
        else:
            raise ValueError('expected startpos or fen')
        if i < len(tokens):
            if tokens[i] != 'moves':
                raise ValueError('expected moves')
            for notation in tokens[i + 1:]:
                if notation == '0000':
                    raise ValueError('null moves are not game moves')
                board.push_uci(notation)
        self.board = board  # Transactional: malformed input never partly applies.

    def go(self, tokens):
        self.stop(publish=False)
        limits = {}
        flags = set()
        i = 0
        known = {'wtime', 'btime', 'winc', 'binc', 'movetime', 'depth', 'nodes', 'movestogo'}
        while i < len(tokens):
            if tokens[i] in known and i + 1 < len(tokens):
                limits[tokens[i]] = max(0, int(tokens[i + 1]))
                i += 2
            else:
                flags.add(tokens[i])
                i += 1
        infinite = 'infinite' in flags
        depth = min(32, max(1, limits.get('depth', self.max_depth)))
        seconds = None
        if not infinite:
            if 'movetime' in limits:
                ms = limits['movetime']
                reserve = min(self.overhead, ms * .2)
                seconds = max(0, (ms - reserve) / 1000)
            else:
                clock = limits.get('wtime' if self.board.turn else 'btime')
                if clock is not None:
                    increment = limits.get('winc' if self.board.turn else 'binc', 0)
                    reserve = min(self.overhead, clock * .2)
                    available = max(0, clock - reserve)
                    allocation = clock / max(1, limits.get('movestogo', 30)) + increment * .5
                    seconds = min(available, max(0, allocation), 3000) / 1000
                elif 'nodes' not in limits:
                    seconds = 5.0 if 'depth' in limits else 1.0
        task = Task(self.board.copy(stack=True),
                    None if seconds is None else time.monotonic() + seconds,
                    depth, limits.get('nodes'), infinite)
        task.thread = threading.Thread(target=self.search, args=(task,), daemon=True)
        self.task = task
        task.thread.start()

    def run(self):
        try:
            for line in sys.stdin:
                tokens = line.strip().split()
                if not tokens:
                    continue
                command, args = tokens[0], tokens[1:]
                try:
                    if command == 'uci':
                        send('id name ' + NAME)
                        send('id author Omer and Codex')
                        send('option name Move Overhead type spin default 150 min 0 max 1000')
                        send('option name Max Depth type spin default 4 min 1 max 12')
                        send('uciok')
                    elif command == 'isready':
                        send('readyok')
                    elif command == 'setoption':
                        self.stop(publish=False)
                        text = ' '.join(args)
                        if text.startswith('name ') and ' value ' in text:
                            name, value = text[5:].rsplit(' value ', 1)
                            if name == 'Move Overhead':
                                self.overhead = min(1000, max(0, int(value)))
                            elif name == 'Max Depth':
                                self.max_depth = min(12, max(1, int(value)))
                    elif command == 'ucinewgame':
                        self.stop(publish=False)
                        self.eval_cache.clear()
                        self.board = chess.Board()
                    elif command == 'position':
                        self.position(args)
                    elif command == 'go':
                        self.go(args)
                    elif command == 'stop':
                        self.stop()
                    elif command == 'quit':
                        break
                    # Unknown commands, debug and registration are ignored.
                except (ValueError, IndexError) as exc:
                    print('Ignored malformed {}: {}'.format(command, exc), file=sys.stderr, flush=True)
        finally:
            self.stop(publish=False)


if __name__ == '__main__':
    try:
        Engine().run()
    except (BrokenPipeError, KeyboardInterrupt):
        pass

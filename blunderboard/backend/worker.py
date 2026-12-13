#!/usr/bin/env python3
"""Blunderboard JSON-line worker. GPL-3.0-or-later. No network server."""
import concurrent.futures
import contextlib
import io
import json
import os
from pathlib import Path
import sys
import threading
import importlib.util
_library_spec=importlib.util.spec_from_file_location("blunderboard_library",Path(__file__).with_name("library.py"))
library=importlib.util.module_from_spec(_library_spec);_library_spec.loader.exec_module(library)

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'backend/vendor'))
os.environ['PYTHONPATH'] = str(ROOT / 'backend/vendor')
import chess
import chess.engine
import chess.pgn

OUTPUT = threading.Lock()
CANCEL = threading.Event()
POOL = concurrent.futures.ThreadPoolExecutor(max_workers=2)
ENGINES = set()
ENGINE_LOCK = threading.Lock()

def emit(message):
    with OUTPUT:
        print(json.dumps(message, ensure_ascii=False), flush=True)

def board_for(data):
    board = chess.Board(data.get('startFen') or chess.STARTING_FEN)
    if not board.is_valid(): raise ValueError('The starting position is not a legal standard-chess position.')
    for uci in data.get('moves', []):
        if len(board.move_stack) >= 3000:
            raise ValueError('Games are limited to 3,000 half-moves.')
        board.push_uci(uci)
    return board

def view(board):
    outcome = board.outcome(claim_draw=False)
    return dict(fen=board.fen(), turn='white' if board.turn else 'black',
        pieces=[dict(square=chess.square_name(sq), symbol=p.symbol()) for sq,p in board.piece_map().items()],
        legal=[m.uci() for m in board.legal_moves], check=board.is_check(),
        king=chess.square_name(board.king(board.turn)) if board.is_check() else None,
        result=outcome.result() if outcome else '*',
        termination=outcome.termination.name.replace('_',' ').title() if outcome else None,
        claimable=board.can_claim_draw())

def tree(game):
    if not game.board().is_valid(): raise ValueError('PGN starts from an invalid chess position.')
    nodes = [dict(**view(game.board()), san='Start', uci=None, comment=game.comment)]
    for node in game.mainline():
        nodes.append(dict(**view(node.board()), san=node.san(), uci=node.move.uci(), comment=node.comment))
        if len(nodes) > 3001:
            raise ValueError('This game exceeds 3,000 half-moves.')
    return dict(headers=dict(game.headers), startFen=game.board().fen(), nodes=nodes)

def command_for(path):
    if path == 'blunder':
        return [sys.executable, str(ROOT/'engines/god_of_blunder.py')]
    if path in ('stockfish', None, ''):
        return str(ROOT/'engines/stockfish')
    p = Path(path).expanduser().resolve()
    if not p.is_file() or not os.access(p, os.X_OK):
        raise ValueError('Choose an executable UCI engine, not a ZIP file or source file.')
    return str(p)

@contextlib.contextmanager
def engine_for(path='stockfish'):
    engine = chess.engine.SimpleEngine.popen_uci(command_for(path), timeout=12)
    with ENGINE_LOCK:
        ENGINES.add(engine)
    try:
        opts = {}
        if 'Threads' in engine.options: opts['Threads'] = 1
        if 'Hash' in engine.options: opts['Hash'] = 64
        engine.configure(opts)
        yield engine
    finally:
        with ENGINE_LOCK: ENGINES.discard(engine)
        try: engine.quit()
        except Exception: engine.close()

def score(info, color=chess.WHITE):
    s = info['score'].pov(color)
    return dict(cp=s.score(mate_score=100000), mate=s.mate())

def pv_san(board, moves):
    result=[]
    board=board.copy()
    for move in moves[:14]:
        if move not in board.legal_moves: break
        result.append(board.san(move)); board.push(move)
    return ' '.join(result)

def analyse_position(engine, board, seconds):
    if board.is_game_over():
        outcome=board.outcome()
        cp=0 if outcome.winner is None else 100000 if outcome.winner else -100000
        return dict(cp=cp, mate=0 if board.is_checkmate() else None, pv='', best=None, depth=0)
    info=engine.analyse(board, chess.engine.Limit(time=seconds))
    pv=info.get('pv',[])
    return dict(**score(info), pv=pv_san(board,pv), best=pv[0].uci() if pv else None, depth=info.get('depth',0))

def grade(before, after, move, side, legal_count):
    best=before.get('best')
    loss=max(0,(before['cp']-after['cp'])*(1 if side else -1))
    if legal_count == 1: label='Forced'
    elif best == move: label='Best'
    elif loss >= 250: label='Blunder'
    elif loss >= 120: label='Mistake'
    elif loss >= 50: label='Inaccuracy'
    elif loss >= 20: label='Good'
    else: label='Excellent'
    # A lost forced mate is a major change even when saturated scores obscure centipawns.
    explanation = f'Estimated loss: {loss/100:.2f} pawns compared with Stockfish’s pre-move evaluation.'
    mate = after.get('mate')
    if mate is not None and (after['cp'] * (1 if side else -1)) < 0:
        explanation = 'Allows checkmate.' if mate == 0 else f'Allows a forced mate in {abs(mate)}.'
    elif before.get('mate') is not None and before['cp'] * (1 if side else -1) > 0 and loss >= 250:
        explanation = 'Loses the forced mating sequence Stockfish found before this move.'
    if legal_count == 1: explanation = 'Only legal move.'
    elif label == 'Best': explanation = 'Matches Stockfish’s preferred move at this search limit.'
    return dict(label=label, loss=loss, best=best, explanation=explanation)

def handle(data, request_id, cancel):
    if cancel.is_set(): return dict(cancelled=True)
    action=data.get('action')
    if action=='libraryList': return {'games':library.listing()}
    if action=='libraryRemove': return library.remove(str(data.get('libraryId','')))
    if action=='librarySave':
        board=board_for(data)
        headers=data.get('headers',{})
        if not isinstance(headers,dict) or len(headers)>100:raise ValueError('Invalid game headers.')
        headers={str(k)[:100]:str(v)[:2000] for k,v in headers.items()}
        return library.save({**data,'startFen':board.root().fen(),'moves':[m.uci() for m in board.move_stack],'headers':headers})
    if action=='libraryGet':
        entry=library.get(str(data.get('libraryId','')))
        game=chess.pgn.Game.from_board(board_for(entry));game.headers.update(entry['headers'])
        return {'game':tree(game),'entry':library.metadata(entry),'annotations':entry.get('annotations',{})}
    if action == 'restore':
        game=chess.pgn.Game.from_board(board_for(data))
        headers=data.get('headers',{})
        if not isinstance(headers,dict): raise ValueError('Invalid recovered headers.')
        game.headers.update({str(k):str(v) for k,v in headers.items()})
        return tree(game)
    if action == 'new':
        return tree(chess.pgn.Game.from_board(board_for(data)))
    if action == 'move':
        board=board_for(data)
        move=chess.Move.from_uci(data['move'])
        if move not in board.legal_moves: raise ValueError('That move is not legal.')
        san=board.san(move); board.push(move)
        return dict(**view(board), san=san, uci=move.uci(), comment='')
    if action == 'import':
        text=data['text']
        if len(text.encode()) > 8_388_608: raise ValueError('PGN files are limited to 8 MB.')
        stream=io.StringIO(text); games=[]; total=0
        for i in range(100):
            game=chess.pgn.read_game(stream)
            if game is None: break
            if game.errors: raise ValueError(f'Game {i+1}: invalid PGN: {game.errors[0]}')
            parsed=tree(game); total+=len(parsed['nodes'])
            if total>10000: raise ValueError('Collection exceeds 10,000 main-line positions. Split it into smaller PGNs.')
            games.append(parsed)
        if not games: raise ValueError('No PGN games found.')
        return dict(games=games)
    if action == 'export':
        board=board_for(data); game=chess.pgn.Game.from_board(board)
        game.headers.update({str(k):str(v) for k,v in data.get('headers',{}).items()})
        annotations=data.get('annotations',{})
        for i,node in enumerate(game.mainline(),1):
            annotation=annotations.get(str(i))
            if annotation:
                label=annotation.get('label','')
                cp=annotation.get('cp',0)
                node.comment=f'{label}. Stockfish evaluation {cp/100:+.2f} pawns (White).'
                if label == 'Blunder': node.nags.add(chess.pgn.NAG_BLUNDER)
                elif label == 'Mistake': node.nags.add(chess.pgn.NAG_MISTAKE)
                elif label == 'Inaccuracy': node.nags.add(chess.pgn.NAG_DUBIOUS_MOVE)
        return dict(text=str(game)+'\n')
    if action == 'inspect':
        with engine_for(data['engine']) as engine:
            return dict(name=engine.id.get('name','UCI engine'))
    if action == 'bot':
        board=board_for(data)
        if board.is_game_over(): return dict(move=None)
        with engine_for(data.get('engine')) as engine:
            result=engine.play(board,chess.engine.Limit(time=max(.05,min(5,float(data.get('seconds',.6))))))
            if cancel.is_set(): return dict(cancelled=True)
            if result.move not in board.legal_moves: raise ValueError('Engine returned an illegal move.')
            return dict(move=result.move.uci())
    if action in ('analyse','review'):
        seconds=max(.05,min(3,float(data.get('seconds',.4))))
        with engine_for() as engine:
            if action=='analyse':
                board=board_for(data)
                if data.get('classifyLast') and board.move_stack:
                    previous=board.copy(); move=previous.pop(); before=analyse_position(engine,previous,seconds)
                    after=analyse_position(engine,board,seconds)
                    after['grade']=grade(before,after,move.uci(),previous.turn,previous.legal_moves.count())
                    after['previous']=before
                    return after
                return analyse_position(engine,board,seconds)
            board=chess.Board(data.get('startFen') or chess.STARTING_FEN)
            moves=data.get('moves',[])
            if len(moves)>3000: raise ValueError('Review is limited to 3,000 half-moves.')
            before=analyse_position(engine,board,seconds)
            emit(dict(id=request_id, event='review', index=0, analysis=before))
            for index,uci in enumerate(moves,1):
                if cancel.is_set(): return dict(cancelled=True)
                move=chess.Move.from_uci(uci)
                if move not in board.legal_moves: raise ValueError('Illegal move in review.')
                side=board.turn; count=board.legal_moves.count(); board.push(move)
                after=analyse_position(engine,board,seconds)
                result=grade(before,after,uci,side,count)
                emit(dict(id=request_id,event='review',index=index,analysis=after,grade=result,total=len(moves)))
                before=after
            return dict(reviewed=len(moves))
    raise ValueError('Unknown request.')

def dispatch(data,cancel):
    request_id=data.get('id')
    try: result=handle(data,request_id,cancel); emit(dict(id=request_id,result=result))
    except Exception as error: emit(dict(id=request_id,error=str(error)))

def main():
    tokens={}
    try:
        for line in sys.stdin:
            if len(line)>12_000_000: continue
            try:
                data=json.loads(line)
                if data.get('action')=='cancel':
                    token=tokens.get(data.get('target'))
                    if token: token.set()
                    continue
                if data.get('action')=='quit': break
                # Restrict in-flight requests so a hung third-party engine cannot grow an unbounded queue.
                tokens={k:v for k,v in tokens.items() if not v.is_set()}
                if len(tokens)>=4:
                    emit(dict(id=data.get('id'),error='Finish or stop the current engine job first.')); continue
                token=threading.Event(); tokens[data['id']]=token
                future=POOL.submit(dispatch,data,token)
                future.add_done_callback(lambda _,t=token:t.set())
            except Exception as error: emit(dict(id=None,error=str(error)))
    finally:
        for token in tokens.values(): token.set()
        with ENGINE_LOCK: engines=list(ENGINES)
        for engine in engines: engine.close()
        POOL.shutdown(wait=False,cancel_futures=True)

if __name__=='__main__': main()

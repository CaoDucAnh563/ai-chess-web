import atexit
import os
import random
import shutil
import threading
import time
import webbrowser
from datetime import datetime

import chess
import chess.engine
import chess.pgn
from flask import Flask, jsonify, render_template, request

app = Flask(__name__)

# ==============================================================================
# CẤU HÌNH MẶC ĐỊNH
# ==============================================================================
HOST = os.environ.get("HOST", "127.0.0.1")
PORT = int(os.environ.get("PORT", "5000"))
STOCKFISH_HASH_MB = 128
STOCKFISH_THREADS = max(1, min(4, os.cpu_count() or 1))

PIECE_VALUES = {
    chess.PAWN: 100,
    chess.KNIGHT: 320,
    chess.BISHOP: 330,
    chess.ROOK: 500,
    chess.QUEEN: 900,
    chess.KING: 20000,
}
CHECKMATE_SCORE = 100000

START_COUNTS = {
    chess.QUEEN: 1,
    chess.ROOK: 2,
    chess.BISHOP: 2,
    chess.KNIGHT: 2,
    chess.PAWN: 8,
}

PST_PAWN = [
    0,  0,  0,  0,  0,  0,  0,  0,
    50, 50, 50, 50, 50, 50, 50, 50,
    10, 10, 20, 30, 30, 20, 10, 10,
    5,  5, 10, 25, 25, 10,  5,  5,
    0,  0,  0, 20, 20,  0,  0,  0,
    5, -5,-10,  0,  0,-10, -5,  5,
    5, 10, 10,-20,-20, 10, 10,  5,
    0,  0,  0,  0,  0,  0,  0,  0,
]

PST_KNIGHT = [
    -50,-40,-30,-30,-30,-30,-40,-50,
    -40,-20,  0,  0,  0,  0,-20,-40,
    -30,  0, 10, 15, 15, 10,  0,-30,
    -30,  5, 15, 20, 20, 15,  5,-30,
    -30,  0, 15, 20, 20, 15,  0,-30,
    -30,  5, 10, 15, 15, 10,  5,-30,
    -40,-20,  0,  5,  5,  0,-20,-40,
    -50,-40,-30,-30,-30,-30,-40,-50,
]

PST_BISHOP = [
    -20,-10,-10,-10,-10,-10,-10,-20,
    -10,  0,  0,  0,  0,  0,  0,-10,
    -10,  0,  5, 10, 10,  5,  0,-10,
    -10,  5,  5, 10, 10,  5,  5,-10,
    -10,  0, 10, 10, 10, 10,  0,-10,
    -10, 10, 10, 10, 10, 10, 10,-10,
    -10,  5,  0,  0,  0,  0,  5,-10,
    -20,-10,-10,-10,-10,-10,-10,-20,
]

PST_ROOK = [
    0,  0,  0,  0,  0,  0,  0,  0,
    5, 10, 10, 10, 10, 10, 10,  5,
    -5,  0,  0,  0,  0,  0,  0, -5,
    -5,  0,  0,  0,  0,  0,  0, -5,
    -5,  0,  0,  0,  0,  0,  0, -5,
    -5,  0,  0,  0,  0,  0,  0, -5,
    -5,  0,  0,  0,  0,  0,  0, -5,
    0,  0,  0,  5,  5,  0,  0,  0,
]

PST_QUEEN = [
    -20,-10,-10, -5, -5,-10,-10,-20,
    -10,  0,  0,  0,  0,  0,  0,-10,
    -10,  0,  5,  5,  5,  5,  0,-10,
    -5,  0,  5,  5,  5,  5,  0, -5,
    0,  0,  5,  5,  5,  5,  0, -5,
    -10,  5,  5,  5,  5,  5,  0,-10,
    -10,  0,  5,  0,  0,  0,  0,-10,
    -20,-10,-10, -5, -5,-10,-10,-20,
]

PST_KING = [
    -30,-40,-40,-50,-50,-40,-40,-30,
    -30,-40,-40,-50,-50,-40,-40,-30,
    -30,-40,-40,-50,-50,-40,-40,-30,
    -30,-40,-40,-50,-50,-40,-40,-30,
    -20,-30,-30,-40,-40,-30,-30,-20,
    -10,-20,-20,-20,-20,-20,-20,-10,
    20, 20,  0,  0,  0,  0, 20, 20,
    20, 30, 10,  0,  0, 10, 30, 20,
]

PST_TABLES = {
    chess.PAWN: PST_PAWN,
    chess.KNIGHT: PST_KNIGHT,
    chess.BISHOP: PST_BISHOP,
    chess.ROOK: PST_ROOK,
    chess.QUEEN: PST_QUEEN,
    chess.KING: PST_KING,
}

AI_LABELS = {
    "stockfish": "Stockfish",
    "minimax3": "Minimax D3",
    "minimax2": "Minimax D2",
    "greedy": "Greedy",
    "random": "Random",
}

PROMO_MAP = {
    "q": chess.QUEEN,
    "r": chess.ROOK,
    "b": chess.BISHOP,
    "n": chess.KNIGHT,
}

# ==============================================================================
# KHỞI TẠO STOCKFISH (TỰ TÌM FILE .EXE HOẶC STOCKFISH TRÊN HỆ THỐNG LINUX/DOCKER)
# ==============================================================================
engine_lock = threading.Lock()
sf_engine: chess.engine.SimpleEngine | None = None
current_sf_skill: int | None = None


def find_stockfish_path() -> str | None:
    base_dir = os.path.dirname(os.path.abspath(__file__))
    exact = os.path.join(base_dir, "stockfish.exe")
    if os.path.isfile(exact):
        return exact

    for root, dirs, files in os.walk(base_dir):
        dirs.sort()
        rel = os.path.relpath(root, base_dir)
        if rel != "." and rel.count(os.sep) >= 2:
            dirs[:] = []
            continue
        for name in sorted(files):
            low = name.lower()
            if low.startswith("stockfish") and low.endswith(".exe"):
                return os.path.join(root, name)

    # Hỗ trợ khi chạy trên Linux / Docker (cài bằng apt-get install stockfish)
    return shutil.which("stockfish")


def init_stockfish() -> None:
    global sf_engine, current_sf_skill
    path = find_stockfish_path()
    if not path:
        print("[Stockfish] Không tìm thấy file stockfish. Web sẽ dùng AI thuần Python.")
        return
    try:
        eng = chess.engine.SimpleEngine.popen_uci(path)
        cfg = {}
        if "UCI_LimitStrength" in eng.options:
            cfg["UCI_LimitStrength"] = False
        if "Threads" in eng.options:
            cfg["Threads"] = STOCKFISH_THREADS
        if "Hash" in eng.options:
            cfg["Hash"] = STOCKFISH_HASH_MB
        if "Skill Level" in eng.options:
            cfg["Skill Level"] = 20
            current_sf_skill = 20
        if cfg:
            eng.configure(cfg)
        sf_engine = eng
        print(f"[Stockfish] Đã kết nối: {os.path.basename(path)} | Threads={STOCKFISH_THREADS} | Hash={STOCKFISH_HASH_MB}MB")
    except Exception as exc:
        print(f"[Stockfish] Không thể khởi động {path}: {exc}")
        sf_engine = None


def close_stockfish() -> None:
    global sf_engine
    with engine_lock:
        if sf_engine is not None:
            try:
                sf_engine.quit()
            except Exception:
                pass
            sf_engine = None


init_stockfish()
atexit.register(close_stockfish)


# ==============================================================================
# AI THUẦN PYTHON (DỰ PHÒNG & CHẾ ĐỘ CHƠI GIẢI TRÍ)
# ==============================================================================
def evaluate_board(board: chess.Board, ply: int = 0) -> int:
    if board.is_checkmate():
        return -CHECKMATE_SCORE + ply if board.turn == chess.WHITE else CHECKMATE_SCORE - ply
    if (
        board.is_stalemate()
        or board.is_insufficient_material()
        or board.is_seventyfive_moves()
        or board.is_fivefold_repetition()
        or board.is_repetition(3)
    ):
        return 0

    score = 0
    for sq, piece in board.piece_map().items():
        val = PIECE_VALUES[piece.piece_type]
        pst = PST_TABLES[piece.piece_type]
        if piece.color == chess.WHITE:
            score += val + pst[sq ^ 56]
        else:
            score -= val + pst[sq]
    return score


def score_move_order(board: chess.Board, move: chess.Move) -> int:
    priority = 0
    if board.is_capture(move):
        victim = PIECE_VALUES[chess.PAWN] if board.is_en_passant(move) else (
            PIECE_VALUES[board.piece_type_at(move.to_square)]
            if board.piece_type_at(move.to_square) else 0
        )
        attacker_pt = board.piece_type_at(move.from_square)
        attacker = PIECE_VALUES[attacker_pt] if attacker_pt else 0
        priority += 10 * victim - attacker
    if move.promotion:
        priority += PIECE_VALUES[move.promotion] * 2
    return priority


def minimax(board: chess.Board, depth: int, alpha: int, beta: int, maximizing: bool, ply: int) -> int:
    if depth == 0 or board.is_game_over() or board.is_repetition(3):
        return evaluate_board(board, ply)

    moves = list(board.legal_moves)
    moves.sort(key=lambda m: score_move_order(board, m), reverse=True)

    if maximizing:
        best = -CHECKMATE_SCORE * 2
        for move in moves:
            board.push(move)
            val = minimax(board, depth - 1, alpha, beta, False, ply + 1)
            board.pop()
            if val > best:
                best = val
            if val > alpha:
                alpha = val
            if beta <= alpha:
                break
        return best

    best = CHECKMATE_SCORE * 2
    for move in moves:
        board.push(move)
        val = minimax(board, depth - 1, alpha, beta, True, ply + 1)
        board.pop()
        if val < best:
            best = val
        if val < beta:
            beta = val
        if beta <= alpha:
            break
    return best


def compute_ai_move(
    board: chess.Board, ai_mode: str, skill_level: int, ai_time: float
) -> tuple[chess.Move | None, dict | None, str]:
    global current_sf_skill
    if board.is_game_over():
        return None, None, ""

    if ai_mode == "stockfish" and sf_engine is not None:
        with engine_lock:
            try:
                if "Skill Level" in sf_engine.options and current_sf_skill != skill_level:
                    cfg = {"Skill Level": skill_level}
                    if "UCI_LimitStrength" in sf_engine.options:
                        cfg["UCI_LimitStrength"] = False
                    sf_engine.configure(cfg)
                    current_sf_skill = skill_level

                result = sf_engine.play(
                    board,
                    chess.engine.Limit(time=ai_time),
                    info=chess.engine.INFO_BASIC | chess.engine.INFO_SCORE,
                )
                if result.move is not None:
                    depth = result.info.get("depth", "?")
                    sc = result.info.get("score")
                    eval_obj = None
                    eval_txt = "?"
                    if sc is not None:
                        sc_white = sc.white()
                        if sc_white.is_mate():
                            m = sc_white.mate()
                            eval_obj = {
                                "cp": CHECKMATE_SCORE if m > 0 else -CHECKMATE_SCORE,
                                "mate": m,
                                "text": f"M{m}" if m > 0 else f"-M{abs(m)}",
                            }
                        else:
                            cp = sc_white.score() or 0
                            eval_obj = {
                                "cp": cp,
                                "mate": None,
                                "text": f"{cp / 100.0:+.1f}",
                            }
                        eval_txt = eval_obj["text"]
                    info_txt = f"Stockfish (Skill {skill_level}) · Độ sâu: {depth} · Eval Trắng: {eval_txt}"
                    return result.move, eval_obj, info_txt
            except (chess.engine.EngineError, OSError) as exc:
                print(f"[Stockfish] Lỗi: {exc}")

    moves = list(board.legal_moves)
    if not moves:
        return None, None, ""

    if ai_mode == "random":
        mv = random.choice(moves)
        return mv, None, "Random"

    if ai_mode == "greedy":
        random.shuffle(moves)
        is_white = board.turn == chess.WHITE
        best_mv = moves[0]
        best_sc = -CHECKMATE_SCORE * 2 if is_white else CHECKMATE_SCORE * 2
        for mv in moves:
            board.push(mv)
            sc = evaluate_board(board, 1)
            board.pop()
            if (is_white and sc > best_sc) or (not is_white and sc < best_sc):
                best_sc = sc
                best_mv = mv
        return best_mv, None, "Greedy"

    depth = 3 if ai_mode in ("minimax3", "stockfish") else 2
    random.shuffle(moves)
    moves.sort(key=lambda m: score_move_order(board, m), reverse=True)
    is_white = board.turn == chess.WHITE
    best_mv = moves[0]
    best_sc = -CHECKMATE_SCORE * 2 if is_white else CHECKMATE_SCORE * 2
    alpha = -CHECKMATE_SCORE * 2
    beta = CHECKMATE_SCORE * 2

    for mv in moves:
        board.push(mv)
        sc = minimax(board, depth - 1, alpha, beta, not is_white, 1)
        board.pop()
        if is_white:
            if sc > best_sc:
                best_sc = sc
                best_mv = mv
            if sc > alpha:
                alpha = sc
        else:
            if sc < best_sc:
                best_sc = sc
                best_mv = mv
            if sc < beta:
                beta = sc

    return best_mv, None, f"Minimax D{depth}"


# ==============================================================================
# QUẢN LÝ TRẠNG THÁI VÁN ĐẤU THEO TỪNG TAB TRÌNH DUYỆT (SESSION/GAME_ID)
# ==============================================================================
state_lock = threading.Lock()
GAMES: dict[str, dict] = {}


def make_new_game() -> dict:
    return {
        "board": chess.Board(),
        "human_color": chess.WHITE,
        "ai_mode": "stockfish" if sf_engine is not None else "minimax3",
        "skill_level": 20,
        "ai_time": 1.0,
        "last_eval": None,
        "last_ai_info": "",
        "version": 0,
        "updated_at": time.monotonic(),
    }


def get_game(game_id: str) -> dict:
    gid = (game_id or "default")[:64]
    if gid not in GAMES:
        # Giữ tối đa 100 phiên để tránh tốn RAM nếu mở public
        if len(GAMES) >= 100:
            oldest_key = min(GAMES, key=lambda k: GAMES[k]["updated_at"])
            del GAMES[oldest_key]
        GAMES[gid] = make_new_game()
    GAMES[gid]["updated_at"] = time.monotonic()
    return GAMES[gid]


def eval_to_ratio(eval_obj: dict) -> float:
    import math
    if eval_obj["mate"] is not None:
        return 1.0 if eval_obj["mate"] > 0 else 0.0
    cp = eval_obj["cp"]
    if cp >= CHECKMATE_SCORE - 500:
        return 1.0
    if cp <= -(CHECKMATE_SCORE - 500):
        return 0.0
    return 0.5 + 0.5 * math.tanh(cp / 450.0)


def build_eval(game: dict) -> dict:
    board = game["board"]
    if board.is_checkmate():
        if board.turn == chess.WHITE:
            return {"cp": -CHECKMATE_SCORE, "mate": -1, "text": "0-1", "white_ratio": 0.0}
        return {"cp": CHECKMATE_SCORE, "mate": 1, "text": "1-0", "white_ratio": 1.0}
    if game["last_eval"] is not None:
        ev = dict(game["last_eval"])
        ev["white_ratio"] = eval_to_ratio(ev)
        return ev
    cp = evaluate_board(board)
    ev = {"cp": cp, "mate": None, "text": f"{cp / 100.0:+.1f}"}
    ev["white_ratio"] = eval_to_ratio(ev)
    return ev


def get_game_status(board: chess.Board, human_color: chess.Color) -> tuple[bool, str, str]:
    ai_color = chess.BLACK if human_color == chess.WHITE else chess.WHITE
    turn_label = "Trắng" if board.turn == chess.WHITE else "Đen"
    if board.is_checkmate():
        if board.turn == human_color:
            res = "0-1" if board.turn == chess.WHITE else "1-0"
            ai_side = "Trắng" if ai_color == chess.WHITE else "Đen"
            return True, res, f"Chiếu hết! AI ({ai_side}) thắng"
        res = "1-0" if human_color == chess.WHITE else "0-1"
        return True, res, "Chiếu hết! Bạn thắng!"
    if board.is_stalemate():
        return True, "1/2-1/2", "Hòa cờ (Hết nước đi)"
    if board.is_insufficient_material():
        return True, "1/2-1/2", "Hòa cờ (Thiếu lực lượng)"
    if board.is_fivefold_repetition() or board.is_repetition(3):
        return True, "1/2-1/2", "Hòa cờ (Lặp thế cờ 3 lần)"
    if board.is_seventyfive_moves() or board.halfmove_clock >= 100:
        return True, "1/2-1/2", "Hòa cờ (Luật 50 nước)"
    if board.turn == human_color:
        return False, "*", "Bạn đang bị chiếu!" if board.is_check() else f"Lượt bạn ({turn_label})"
    return False, "*", "AI đang bị chiếu!" if board.is_check() else f"Lượt AI ({turn_label})"


def build_san_history(board: chess.Board) -> list[str]:
    replay = chess.Board()
    sans = []
    for m in board.move_stack:
        sans.append(replay.san(m))
        replay.push(m)
    return sans


def serialize_state(game: dict) -> dict:
    board = game["board"]
    human_color = game["human_color"]
    ai_color = chess.BLACK if human_color == chess.WHITE else chess.WHITE
    game_over, result, status_text = get_game_status(board, human_color)

    pieces = {chess.square_name(sq): p.symbol() for sq, p in board.piece_map().items()}

    legal_map: dict[str, list[dict]] = {}
    if not game_over and board.turn == human_color:
        for m in board.legal_moves:
            f_name = chess.square_name(m.from_square)
            t_name = chess.square_name(m.to_square)
            arr = legal_map.setdefault(f_name, [])
            existing = next((item for item in arr if item["to"] == t_name), None)
            if existing is None:
                arr.append({
                    "to": t_name,
                    "capture": board.is_capture(m),
                    "promo": m.promotion is not None,
                })
            elif m.promotion is not None:
                existing["promo"] = True

    last_move = None
    if board.move_stack:
        lm = board.peek()
        last_move = {
            "from": chess.square_name(lm.from_square),
            "to": chess.square_name(lm.to_square),
        }

    checked_sq = None
    if board.is_check():
        ksq = board.king(board.turn)
        if ksq is not None:
            checked_sq = chess.square_name(ksq)

    def missing_list(color: chess.Color) -> list[dict]:
        order = (
            (chess.QUEEN, "q"),
            (chess.ROOK, "r"),
            (chess.BISHOP, "b"),
            (chess.KNIGHT, "n"),
            (chess.PAWN, "p"),
        )
        items = []
        for pt, sym in order:
            missing = max(0, START_COUNTS[pt] - len(board.pieces(pt, color)))
            if missing > 0:
                items.append({"type": sym, "count": missing})
        return items

    mat_human = sum(len(board.pieces(pt, human_color)) * (PIECE_VALUES[pt] // 100) for pt in START_COUNTS)
    mat_ai = sum(len(board.pieces(pt, ai_color)) * (PIECE_VALUES[pt] // 100) for pt in START_COUNTS)
    diff = mat_human - mat_ai

    return {
        "pieces": pieces,
        "legal_moves": legal_map,
        "last_move": last_move,
        "checked_square": checked_sq,
        "turn": "w" if board.turn == chess.WHITE else "b",
        "human_color": "w" if human_color == chess.WHITE else "b",
        "ai_color": "w" if ai_color == chess.WHITE else "b",
        "ai_mode": game["ai_mode"],
        "skill_level": game["skill_level"],
        "ai_time": game["ai_time"],
        "stockfish_available": sf_engine is not None,
        "history_san": build_san_history(board),
        "captured": {
            "human": {"items": missing_list(ai_color), "adv": max(0, diff)},
            "ai": {"items": missing_list(human_color), "adv": max(0, -diff)},
        },
        "game_over": game_over,
        "result": result,
        "status_text": status_text,
        "eval": build_eval(game),
        "last_ai_info": game["last_ai_info"],
        "move_count": len(board.move_stack),
        "version": game["version"],
    }


# ==============================================================================
# CÁC API WEB
# ==============================================================================
@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/state", methods=["POST"])
def api_state():
    data = request.get_json(silent=True) or {}
    with state_lock:
        game = get_game(str(data.get("game_id", "default")))
        return jsonify(serialize_state(game))


@app.route("/api/move", methods=["POST"])
def api_move():
    data = request.get_json(silent=True) or {}
    gid = str(data.get("game_id", "default"))
    from_sq = data.get("from", "")
    to_sq = data.get("to", "")
    promo = data.get("promotion")

    with state_lock:
        game = get_game(gid)
        board = game["board"]
        if board.is_game_over() or board.turn != game["human_color"]:
            return jsonify(serialize_state(game))

        try:
            f_idx = chess.parse_square(from_sq)
            t_idx = chess.parse_square(to_sq)
            p_type = PROMO_MAP.get(promo) if promo else None
            move = chess.Move(f_idx, t_idx, promotion=p_type)
        except ValueError:
            return jsonify({"error": "Nước đi không hợp lệ"}), 400

        if move not in board.legal_moves:
            return jsonify({"error": "Nước đi sai luật"}), 400

        board.push(move)
        game["version"] += 1
        if game["ai_mode"] != "stockfish" or sf_engine is None:
            game["last_eval"] = None
        return jsonify(serialize_state(game))


@app.route("/api/ai-move", methods=["POST"])
def api_ai_move():
    data = request.get_json(silent=True) or {}
    gid = str(data.get("game_id", "default"))
    req_version = data.get("version")

    with state_lock:
        game = get_game(gid)
        if req_version is not None and req_version != game["version"]:
            return jsonify({"stale": True})
        board = game["board"]
        ai_color = chess.BLACK if game["human_color"] == chess.WHITE else chess.WHITE
        if board.is_game_over() or board.turn != ai_color:
            return jsonify(serialize_state(game))

        board_copy = board.copy(stack=True)
        ai_mode = game["ai_mode"]
        skill_level = game["skill_level"]
        ai_time = game["ai_time"]
        snap_version = game["version"]

    move, eval_obj, info_txt = compute_ai_move(board_copy, ai_mode, skill_level, ai_time)

    with state_lock:
        game = get_game(gid)
        if game["version"] != snap_version or move is None or move not in game["board"].legal_moves:
            return jsonify({"stale": True})
        game["board"].push(move)
        game["last_ai_info"] = info_txt
        game["last_eval"] = eval_obj
        game["version"] += 1
        return jsonify(serialize_state(game))


@app.route("/api/settings", methods=["POST"])
def api_settings():
    data = request.get_json(silent=True) or {}
    gid = str(data.get("game_id", "default"))
    restarted = False

    with state_lock:
        game = get_game(gid)
        if "ai_mode" in data and data["ai_mode"] in AI_LABELS:
            game["ai_mode"] = data["ai_mode"]
            if game["ai_mode"] != "stockfish":
                game["last_eval"] = None
        if "skill_level" in data:
            try:
                game["skill_level"] = max(0, min(20, int(data["skill_level"])))
            except (TypeError, ValueError):
                pass
        if "ai_time" in data:
            try:
                game["ai_time"] = max(0.1, min(5.0, float(data["ai_time"])))
            except (TypeError, ValueError):
                pass
        if "human_color" in data and data["human_color"] in ("w", "b"):
            new_color = chess.WHITE if data["human_color"] == "w" else chess.BLACK
            if new_color != game["human_color"]:
                game["human_color"] = new_color
                game["version"] += 1
                if game["board"].is_game_over() or not game["board"].move_stack:
                    game["board"] = chess.Board()
                    game["last_eval"] = None
                    game["last_ai_info"] = ""
                    restarted = True

        resp = serialize_state(game)
        resp["restarted"] = restarted
        return jsonify(resp)


@app.route("/api/undo", methods=["POST"])
def api_undo():
    data = request.get_json(silent=True) or {}
    gid = str(data.get("game_id", "default"))

    with state_lock:
        game = get_game(gid)
        board = game["board"]
        if board.move_stack:
            steps = 2 if (board.turn == game["human_color"] and len(board.move_stack) >= 2) else 1
            for _ in range(steps):
                board.pop()
            game["last_eval"] = None
            game["last_ai_info"] = ""
            game["version"] += 1
        return jsonify(serialize_state(game))


@app.route("/api/reset", methods=["POST"])
def api_reset():
    data = request.get_json(silent=True) or {}
    gid = str(data.get("game_id", "default"))

    with state_lock:
        game = get_game(gid)
        game["board"] = chess.Board()
        game["last_eval"] = None
        game["last_ai_info"] = ""
        game["version"] += 1
        return jsonify(serialize_state(game))


@app.route("/api/pgn", methods=["POST"])
def api_pgn():
    data = request.get_json(silent=True) or {}
    gid = str(data.get("game_id", "default"))

    with state_lock:
        game = get_game(gid)
        board = game["board"]
        if not board.move_stack:
            return jsonify({"error": "Chưa có nước đi nào để lưu!"}), 400

        pgn_game = chess.pgn.Game.from_board(board)
        now = datetime.now()
        _, result, _ = get_game_status(board, game["human_color"])
        ai_label = AI_LABELS.get(game["ai_mode"], "AI")
        if game["ai_mode"] == "stockfish":
            ai_label = f"Stockfish (Skill {game['skill_level']})" if sf_engine is not None else "Minimax D3"

        pgn_game.headers["Event"] = "Chess Human vs AI Web"
        pgn_game.headers["Date"] = now.strftime("%Y.%m.%d")
        if game["human_color"] == chess.WHITE:
            pgn_game.headers["White"] = "Human"
            pgn_game.headers["Black"] = f"AI ({ai_label})"
        else:
            pgn_game.headers["White"] = f"AI ({ai_label})"
            pgn_game.headers["Black"] = "Human"
        pgn_game.headers["Result"] = result

        filename = f"chess_vs_ai_{now.strftime('%Y%m%d_%H%M%S')}.pgn"
        return jsonify({"pgn": str(pgn_game) + "\n", "filename": filename})


if __name__ == "__main__":
    if os.environ.get("NO_BROWSER") != "1" and HOST in ("127.0.0.1", "localhost"):
        threading.Timer(1.0, lambda: webbrowser.open(f"http://127.0.0.1:{PORT}")).start()
    print(f"Đang chạy Chess Web tại: http://{HOST}:{PORT}  (đóng cửa sổ này để tắt server)")
    app.run(host=HOST, port=PORT, debug=False, use_reloader=False, threaded=True)

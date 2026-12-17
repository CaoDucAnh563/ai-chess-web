import math
import os
import random
import threading
import time
from datetime import datetime

import chess
import chess.engine
import chess.pgn
import chess.polyglot
import pygame

# ==============================================================================
# CẤU HÌNH GIAO DIỆN & MÀU SẮC
# ==============================================================================
WINDOW_W = 1040
WINDOW_H = 710
FPS = 60

BOARD_X = 32
BOARD_Y = 30
SQUARE_SIZE = 78
BOARD_SIZE = SQUARE_SIZE * 8  # 624x624

EVAL_X = 670
EVAL_W = 18

PANEL_X = 706
PANEL_W = 310

# Bảng màu giao diện (Dark Slate + bàn cờ xanh cổ điển)
BG_COLOR = (30, 34, 40)
PANEL_CARD = (40, 45, 54)
PANEL_BORDER = (60, 67, 80)
TEXT_MAIN = (238, 241, 245)
TEXT_MUTED = (160, 170, 184)
ACCENT = (115, 168, 92)
ACCENT_HOVER = (135, 190, 110)
BTN_BG = (52, 58, 70)
BTN_HOVER = (68, 76, 92)
BTN_WARN = (168, 92, 72)
BTN_WARN_HOVER = (192, 108, 86)

LIGHT_SQ = (235, 236, 208)
DARK_SQ = (115, 149, 82)
LAST_MOVE_LIGHT = (245, 246, 130)
LAST_MOVE_DARK = (185, 202, 67)
SELECTED_SQ_LIGHT = (130, 195, 235)
SELECTED_SQ_DARK = (85, 148, 188)
LEGAL_DOT_COLOR = (20, 24, 28, 95)
LEGAL_RING_COLOR = (20, 24, 28, 120)
CHECK_COLOR = (224, 72, 72)

WHITE_PIECE_FILL = (250, 249, 244)
WHITE_PIECE_OUTLINE = (28, 30, 34)
BLACK_PIECE_FILL = (32, 35, 40)
BLACK_PIECE_OUTLINE = (232, 234, 236)

# Độ trễ tối thiểu trước khi AI đi (giây) để người chơi kịp nhìn nước vừa đi
SPEED_OPTIONS = [
    ("Chậm", 0.9),
    ("Vừa", 0.4),
    ("Nhanh", 0.12),
    ("Tức thì", 0.0),
]

AI_TYPES = [
    "Random",
    "Greedy",
    "Minimax D2",
    "Minimax D3",
    "Minimax Pro v3 (8s)",
    "Stockfish (Max)",
]

PROMO_CHOICES = [chess.QUEEN, chess.ROOK, chess.BISHOP, chess.KNIGHT]

STOCKFISH_SKILL_LEVEL = 20   # 0 (dễ) -> 20 (tối đa, mạnh nhất)
STOCKFISH_TIME_LIMIT = 1.5   # giây suy nghĩ mỗi nước (0.5s đã cực mạnh; 1.5s là áp đảo hoàn toàn)
STOCKFISH_HASH_MB = 128      # dung lượng bộ nhớ băm (MB)
STOCKFISH_THREADS = max(1, min(4, os.cpu_count() or 1))

# ==============================================================================
# ĐIỂM QUÂN CỜ & BẢNG VỊ TRÍ (PIECE-SQUARE TABLES) CHO AI
# ==============================================================================
PIECE_VALUES = {
    chess.PAWN: 100,
    chess.KNIGHT: 320,
    chess.BISHOP: 330,
    chess.ROOK: 500,
    chess.QUEEN: 900,
    chess.KING: 20000,
}

CHECKMATE_SCORE = 100000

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

PST_KING_ENDGAME = [
    -50,-40,-30,-20,-20,-30,-40,-50,
    -30,-20,-10,  0,  0,-10,-20,-30,
    -30,-10, 20, 30, 30, 20,-10,-30,
    -30,-10, 30, 40, 40, 30,-10,-30,
    -30,-10, 30, 40, 40, 30,-10,-30,
    -30,-10, 20, 30, 30, 20,-10,-30,
    -30,-30,  0,  0,  0,  0,-30,-30,
    -50,-30,-30,-30,-30,-30,-30,-50,
]

PIECE_GLYPHS = {
    chess.KING: "\u265A",
    chess.QUEEN: "\u265B",
    chess.ROOK: "\u265C",
    chess.BISHOP: "\u265D",
    chess.KNIGHT: "\u265E",
    chess.PAWN: "\u265F",
}

PIECE_LETTERS = {
    chess.KING: "K",
    chess.QUEEN: "Q",
    chess.ROOK: "R",
    chess.BISHOP: "B",
    chess.KNIGHT: "N",
    chess.PAWN: "P",
}

START_COUNTS = {
    chess.QUEEN: 1,
    chess.ROOK: 2,
    chess.BISHOP: 2,
    chess.KNIGHT: 2,
    chess.PAWN: 8,
}

# ==============================================================================
# CÁC HÀM AI (DÙNG ĐƯỢC CHO CẢ TRẮNG LẪN ĐEN)
# ==============================================================================
ADJ_FILE_MASKS = [
    (chess.BB_FILES[f - 1] if f > 0 else 0) | (chess.BB_FILES[f + 1] if f < 7 else 0)
    for f in range(8)
]

PASSED_WHITE: list[int] = []
PASSED_BLACK: list[int] = []
KING_ZONES: list[int] = []

for _sq in range(64):
    _f, _r = _sq & 7, _sq >> 3
    _corridor = chess.BB_FILES[_f] | ADJ_FILE_MASKS[_f]
    _ahead_w = ((~0) << ((_r + 1) * 8)) & 0xFFFFFFFFFFFFFFFF if _r < 7 else 0
    _ahead_b = (1 << (_r * 8)) - 1
    PASSED_WHITE.append(_corridor & _ahead_w)
    PASSED_BLACK.append(_corridor & _ahead_b)

    _kz = 0
    for _df in (-1, 0, 1):
        for _dr in (-1, 0, 1):
            if _df == 0 and _dr == 0:
                continue
            _nf, _nr = _f + _df, _r + _dr
            if 0 <= _nf < 8 and 0 <= _nr < 8:
                _kz |= 1 << (_nr * 8 + _nf)
    KING_ZONES.append(_kz)

PASSED_BONUS = (0, 12, 22, 38, 65, 115, 185, 0)

OPENING_BOOK: dict[tuple[str, ...], list[str]] = {
    # Khai cuộc khi AI cầm Trắng
    (): ["e2e4", "d2d4", "c2c4", "g1f3"],
    ("e2e4", "e7e5"): ["g1f3"],
    ("e2e4", "c7c5"): ["g1f3"],
    ("e2e4", "c7c6"): ["d2d4"],
    ("d2d4", "d7d5"): ["c2c4"],
    ("d2d4", "g8f6"): ["c2c4"],
    # Khai cuộc khi AI cầm Đen
    ("e2e4",): ["c7c5", "e7e5", "c7c6"],
    ("d2d4",): ["d7d5", "g8f6"],
    ("c2c4",): ["e7e5", "g8f6", "c7c5"],
    ("g1f3",): ["d7d5", "g8f6"],
    # Đối phó e4 e5 & các đòn tấn công sớm
    ("e2e4", "e7e5", "g1f3"): ["b8c6"],
    ("e2e4", "e7e5", "f1c4"): ["g8f6", "f8c5"],
    ("e2e4", "e7e5", "d1h5"): ["b8c6"],
    ("e2e4", "e7e5", "d1h5", "b8c6", "f1c4"): ["g7g6"],
    ("e2e4", "e7e5", "d1h5", "b8c6", "f1c4", "g7g6", "h5f3"): ["g8f6"],
    ("e2e4", "e7e5", "g1f3", "b8c6", "f1b5"): ["a7a6", "g8f6"],
    ("e2e4", "e7e5", "g1f3", "b8c6", "f1c4"): ["f8c5", "g8f6"],
    ("e2e4", "e7e5", "g1f3", "b8c6", "f1c4", "g8f6", "f3g5"): ["d7d5"],
    ("e2e4", "e7e5", "g1f3", "b8c6", "f1c4", "g8f6", "f3g5", "d7d5", "e4d5"): ["c6a5"],
    ("e2e4", "e7e5", "g1f3", "b8c6", "d2d4"): ["e5d4"],
    # Sicilian & Caro-Kann
    ("e2e4", "c7c5", "g1f3"): ["d7d6", "b8c6", "e7e6"],
    ("e2e4", "c7c5", "g1f3", "d7d6", "d2d4"): ["c5d4"],
    ("e2e4", "c7c5", "g1f3", "b8c6", "d2d4"): ["c5d4"],
    ("e2e4", "c7c5", "g1f3", "e7e6", "d2d4"): ["c5d4"],
    ("e2e4", "c7c6", "d2d4"): ["d7d5"],
    ("e2e4", "c7c6", "d2d4", "d7d5", "b1c3"): ["d5e4"],
    ("e2e4", "c7c6", "d2d4", "d7d5", "e4e5"): ["c8f5"],
    # d4 & London System
    ("d2d4", "d7d5", "c2c4"): ["e7e6", "c7c6"],
    ("d2d4", "d7d5", "g1f3"): ["g8f6"],
    ("d2d4", "d7d5", "c1f4"): ["g8f6", "c7c5"],
    ("d2d4", "g8f6", "c2c4"): ["e7e6", "g7g6"],
    ("d2d4", "g8f6", "c2c4", "g7g6", "b1c3"): ["f8g7"],
    ("d2d4", "g8f6", "c2c4", "e7e6", "b1c3"): ["f8b4"],
    ("d2d4", "g8f6", "c2c4", "e7e6", "g1f3"): ["d7d5"],
}

TT_EXACT, TT_LOWER, TT_UPPER = 0, 1, 2


class _SearchTimeout(Exception):
    pass


class _SearchContext:
    def __init__(
        self,
        cancel_event: threading.Event,
        stop_time: float,
        tt: dict[int, tuple[int, int, int, chess.Move | None]],
        history: dict[tuple[bool, int, int], int],
        path_counts: dict[int, int],
        eval_cache: dict[int, int],
    ) -> None:
        self.cancel_event = cancel_event
        self.stop_time = stop_time
        self.nodes = 0
        self.tt = tt
        self.history = history
        self.killers: dict[int, list[chess.Move]] = {}
        self.path_counts = path_counts
        self.eval_cache = eval_cache
        self.max_depth_reached = 0

    def check_stop(self) -> None:
        self.nodes += 1
        if (self.nodes & 511) == 0:
            if self.cancel_event.is_set() or time.monotonic() >= self.stop_time:
                raise _SearchTimeout()


def find_stockfish_path() -> str | None:
    """Tìm stockfish*.exe trong thư mục code hoặc thư mục con giải nén kèm."""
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
    return None


def has_non_pawn_material(board: chess.Board, color: chess.Color) -> bool:
    return bool(
        board.pieces_mask(chess.KNIGHT, color)
        | board.pieces_mask(chess.BISHOP, color)
        | board.pieces_mask(chess.ROOK, color)
        | board.pieces_mask(chess.QUEEN, color)
    )


def score_move_order(board: chess.Board, move: chess.Move) -> int:
    priority = 0
    if board.is_capture(move):
        if board.is_en_passant(move):
            victim_val = PIECE_VALUES[chess.PAWN]
        else:
            v_pt = board.piece_type_at(move.to_square)
            victim_val = PIECE_VALUES[v_pt] if v_pt else 0
        a_pt = board.piece_type_at(move.from_square)
        attacker_val = PIECE_VALUES[a_pt] if a_pt else 0
        priority += 10 * victim_val - attacker_val
    if move.promotion:
        priority += PIECE_VALUES[move.promotion] * 2
    return priority


def evaluate_static(board: chess.Board) -> int:
    """Chấm điểm nhanh bằng bitboard + mobility + an toàn Vua + cấu trúc Tốt."""
    wp = board.pieces_mask(chess.PAWN, chess.WHITE)
    bp = board.pieces_mask(chess.PAWN, chess.BLACK)
    wn = board.pieces_mask(chess.KNIGHT, chess.WHITE)
    bn = board.pieces_mask(chess.KNIGHT, chess.BLACK)
    wb = board.pieces_mask(chess.BISHOP, chess.WHITE)
    bb = board.pieces_mask(chess.BISHOP, chess.BLACK)
    wr = board.pieces_mask(chess.ROOK, chess.WHITE)
    br = board.pieces_mask(chess.ROOK, chess.BLACK)
    wq = board.pieces_mask(chess.QUEEN, chess.WHITE)
    bq = board.pieces_mask(chess.QUEEN, chess.BLACK)

    w_occ = board.occupied_co[chess.WHITE]
    b_occ = board.occupied_co[chess.BLACK]

    phase = (
        chess.popcount(wn | bn | wb | bb)
        + 2 * chess.popcount(wr | br)
        + 4 * chess.popcount(wq | bq)
    )
    endgame = phase <= 6

    wk = board.king(chess.WHITE)
    bk = board.king(chess.BLACK)
    w_kzone = KING_ZONES[wk] if wk is not None else 0
    b_kzone = KING_ZONES[bk] if bk is not None else 0

    score = 0
    w_mob = 0
    b_mob = 0
    w_danger = 0  # mức nguy hiểm cho Vua Trắng
    b_danger = 0  # mức nguy hiểm cho Vua Đen

    # 1. Tốt: vật chất, vị trí, tốt thông
    for sq in chess.scan_forward(wp):
        score += 100 + PST_PAWN[sq ^ 56]
        if (PASSED_WHITE[sq] & bp) == 0:
            score += PASSED_BONUS[sq >> 3]
    for sq in chess.scan_forward(bp):
        score -= 100 + PST_PAWN[sq]
        if (PASSED_BLACK[sq] & wp) == 0:
            score -= PASSED_BONUS[7 - (sq >> 3)]

    # Tốt chồng & Tốt cô lập
    for f in range(8):
        fmask = chess.BB_FILES[f]
        wc = chess.popcount(wp & fmask)
        if wc > 0:
            if wc > 1:
                score -= 15 * (wc - 1)
            if (wp & ADJ_FILE_MASKS[f]) == 0:
                score -= 12 * wc
        bc = chess.popcount(bp & fmask)
        if bc > 0:
            if bc > 1:
                score += 15 * (bc - 1)
            if (bp & ADJ_FILE_MASKS[f]) == 0:
                score += 12 * bc

    # 2. Mã
    for sq in chess.scan_forward(wn):
        score += 320 + PST_KNIGHT[sq ^ 56]
        att = board.attacks_mask(sq)
        w_mob += chess.popcount(att & ~w_occ) * 3
        if not endgame and b_kzone:
            b_danger += chess.popcount(att & b_kzone) * 7
    for sq in chess.scan_forward(bn):
        score -= 320 + PST_KNIGHT[sq]
        att = board.attacks_mask(sq)
        b_mob += chess.popcount(att & ~b_occ) * 3
        if not endgame and w_kzone:
            w_danger += chess.popcount(att & w_kzone) * 7

    # 3. Tượng + thưởng cặp Tượng
    for sq in chess.scan_forward(wb):
        score += 330 + PST_BISHOP[sq ^ 56]
        att = board.attacks_mask(sq)
        w_mob += chess.popcount(att & ~w_occ) * 3
        if not endgame and b_kzone:
            b_danger += chess.popcount(att & b_kzone) * 7
    for sq in chess.scan_forward(bb):
        score -= 330 + PST_BISHOP[sq]
        att = board.attacks_mask(sq)
        b_mob += chess.popcount(att & ~b_occ) * 3
        if not endgame and w_kzone:
            w_danger += chess.popcount(att & w_kzone) * 7
    if chess.popcount(wb) >= 2:
        score += 30
    if chess.popcount(bb) >= 2:
        score -= 30

    # 4. Xe: cột mở, nửa mở, hàng 7
    for sq in chess.scan_forward(wr):
        score += 500 + PST_ROOK[sq ^ 56]
        fmask = chess.BB_FILES[sq & 7]
        if (wp & fmask) == 0:
            score += 22 if (bp & fmask) == 0 else 12
        if (sq >> 3) == 6:
            score += 18
        att = board.attacks_mask(sq)
        w_mob += chess.popcount(att & ~w_occ) * 2
        if not endgame and b_kzone:
            b_danger += chess.popcount(att & b_kzone) * 10
    for sq in chess.scan_forward(br):
        score -= 500 + PST_ROOK[sq]
        fmask = chess.BB_FILES[sq & 7]
        if (bp & fmask) == 0:
            score -= 22 if (wp & fmask) == 0 else 12
        if (sq >> 3) == 1:
            score -= 18
        att = board.attacks_mask(sq)
        b_mob += chess.popcount(att & ~b_occ) * 2
        if not endgame and w_kzone:
            w_danger += chess.popcount(att & w_kzone) * 10

    # 5. Hậu
    for sq in chess.scan_forward(wq):
        score += 900 + PST_QUEEN[sq ^ 56]
        att = board.attacks_mask(sq)
        w_mob += chess.popcount(att & ~w_occ)
        if not endgame and b_kzone:
            b_danger += chess.popcount(att & b_kzone) * 18
    for sq in chess.scan_forward(bq):
        score -= 900 + PST_QUEEN[sq]
        att = board.attacks_mask(sq)
        b_mob += chess.popcount(att & ~b_occ)
        if not endgame and w_kzone:
            w_danger += chess.popcount(att & w_kzone) * 18

    # 6. Vua & lá chắn Tốt
    king_pst = PST_KING_ENDGAME if endgame else PST_KING
    if wk is not None:
        score += king_pst[wk ^ 56]
        if not endgame:
            kf, kr = wk & 7, wk >> 3
            if kr == 0 and kf in (0, 1, 2, 5, 6, 7):
                for sf in range(max(0, kf - 1), min(7, kf + 1) + 1):
                    if wp & (1 << (sf + 8)):
                        score += 14
                    elif wp & (1 << (sf + 16)):
                        score += 7
                    else:
                        score -= 12
                    if (wp & chess.BB_FILES[sf]) == 0:
                        score -= 12
            elif kr == 0 and kf in (3, 4):
                score -= 25
                if (wp & chess.BB_FILES[kf]) == 0:
                    score -= 30
            elif kr == 1:
                score -= 35
            elif kr >= 2:
                score -= 65

    if bk is not None:
        score -= king_pst[bk]
        if not endgame:
            kf, kr = bk & 7, bk >> 3
            if kr == 7 and kf in (0, 1, 2, 5, 6, 7):
                for sf in range(max(0, kf - 1), min(7, kf + 1) + 1):
                    if bp & (1 << (sf + 48)):
                        score -= 14
                    elif bp & (1 << (sf + 40)):
                        score -= 7
                    else:
                        score += 12
                    if (bp & chess.BB_FILES[sf]) == 0:
                        score += 12
            elif kr == 7 and kf in (3, 4):
                score += 25
                if (bp & chess.BB_FILES[kf]) == 0:
                    score += 30
            elif kr == 6:
                score += 35
            elif kr <= 5:
                score += 65

    # Quy tắc hình vuông: phát hiện Tốt thông không thể đuổi kịp ở cờ tàn Vua + Tốt
    if endgame:
        if not has_non_pawn_material(board, chess.BLACK) and bk is not None:
            for sq in chess.scan_forward(wp):
                if (PASSED_WHITE[sq] & bp) == 0:
                    r, f = sq >> 3, sq & 7
                    dist_pawn = 7 - r - (1 if r == 1 else 0)
                    king_dist = chess.square_distance(bk, 56 + f) - (1 if board.turn == chess.BLACK else 0)
                    if king_dist > dist_pawn:
                        score += 450 + r * 20
        if not has_non_pawn_material(board, chess.WHITE) and wk is not None:
            for sq in chess.scan_forward(bp):
                if (PASSED_BLACK[sq] & wp) == 0:
                    r, f = sq >> 3, sq & 7
                    dist_pawn = r - (1 if r == 6 else 0)
                    king_dist = chess.square_distance(wk, f) - (1 if board.turn == chess.WHITE else 0)
                    if king_dist > dist_pawn:
                        score -= 450 + (7 - r) * 20

    score += w_mob - b_mob
    if not endgame:
        w_danger = min(w_danger, 80)
        b_danger = min(b_danger, 80)
        score += (b_danger * b_danger) // 16 - (w_danger * w_danger) // 16

    # Phạt nhẹ khi quân hoặc tốt đang bị ghim vào Vua
    if br or bb or bq:
        for sq in chess.scan_forward(wn | wb | wr):
            if board.is_pinned(chess.WHITE, sq):
                score -= 30
        for sq in chess.scan_forward(wp):
            if board.is_pinned(chess.WHITE, sq):
                score -= 15
    if wr or wb or wq:
        for sq in chess.scan_forward(bn | bb | br):
            if board.is_pinned(chess.BLACK, sq):
                score += 30
        for sq in chess.scan_forward(bp):
            if board.is_pinned(chess.BLACK, sq):
                score += 15
    return score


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
    return evaluate_static(board)


def eval_side_to_move(board: chess.Board, ctx: _SearchContext | None = None) -> int:
    if ctx is not None:
        key = chess.polyglot.zobrist_hash(board)
        s = ctx.eval_cache.get(key)
        if s is None:
            s = evaluate_static(board)
            if len(ctx.eval_cache) < 200_000:
                ctx.eval_cache[key] = s
    else:
        s = evaluate_static(board)
    return (s if board.turn == chess.WHITE else -s) + 10


# --- Các AI cổ điển (Random, Greedy, Minimax D2 / D3) ---
def minimax(
    board: chess.Board,
    depth: int,
    alpha: int,
    beta: int,
    maximizing: bool,
    ply: int,
    cancel_event: threading.Event,
) -> int:
    if cancel_event.is_set():
        return 0

    if depth == 0 or board.is_game_over() or board.is_repetition(3):
        return evaluate_board(board, ply)

    moves = list(board.legal_moves)
    moves.sort(key=lambda m: score_move_order(board, m), reverse=True)

    if maximizing:
        max_eval = -CHECKMATE_SCORE * 2
        for move in moves:
            board.push(move)
            val = minimax(board, depth - 1, alpha, beta, False, ply + 1, cancel_event)
            board.pop()
            if val > max_eval:
                max_eval = val
            if val > alpha:
                alpha = val
            if beta <= alpha:
                break
        return max_eval
    else:
        min_eval = CHECKMATE_SCORE * 2
        for move in moves:
            board.push(move)
            val = minimax(board, depth - 1, alpha, beta, True, ply + 1, cancel_event)
            board.pop()
            if val < min_eval:
                min_eval = val
            if val < beta:
                beta = val
            if beta <= alpha:
                break
        return min_eval


def ai_random(board: chess.Board) -> chess.Move:
    return random.choice(list(board.legal_moves))


def ai_greedy(board: chess.Board) -> chess.Move:
    moves = list(board.legal_moves)
    random.shuffle(moves)
    is_white = board.turn == chess.WHITE
    best_move = moves[0]
    best_score = -CHECKMATE_SCORE * 2 if is_white else CHECKMATE_SCORE * 2

    for move in moves:
        board.push(move)
        score = evaluate_board(board, 1)
        board.pop()
        if (is_white and score > best_score) or (not is_white and score < best_score):
            best_score = score
            best_move = move
    return best_move


def ai_minimax(board: chess.Board, depth: int, cancel_event: threading.Event) -> chess.Move:
    moves = list(board.legal_moves)
    random.shuffle(moves)
    moves.sort(key=lambda m: score_move_order(board, m), reverse=True)

    is_white = board.turn == chess.WHITE
    best_move = moves[0]
    best_score = -CHECKMATE_SCORE * 2 if is_white else CHECKMATE_SCORE * 2
    alpha = -CHECKMATE_SCORE * 2
    beta = CHECKMATE_SCORE * 2

    for move in moves:
        if cancel_event.is_set():
            break
        board.push(move)
        score = minimax(board, depth - 1, alpha, beta, not is_white, 1, cancel_event)
        board.pop()

        if is_white:
            if score > best_score:
                best_score = score
                best_move = move
            if score > alpha:
                alpha = score
        else:
            if score < best_score:
                best_score = score
                best_move = move
            if score < beta:
                beta = score

    return best_move


# --- Minimax Pro v3 (Bitboard eval + TT + History + Null Move + PVS/LMR + Quiescence) ---
def score_move_smart(
    board: chess.Board,
    move: chess.Move,
    tt_move: chess.Move | None,
    ply: int,
    killers: dict[int, list[chess.Move]],
    history: dict[tuple[bool, int, int], int],
) -> tuple[int, bool]:
    is_cap = board.is_capture(move)
    if move == tt_move:
        return 1_000_000, is_cap
    if is_cap:
        return 100_000 + score_move_order(board, move), True
    if move.promotion:
        return 90_000 + PIECE_VALUES[move.promotion], False
    if move in killers.get(ply, ()):
        return 50_000, False
    h_score = history.get((board.turn, move.from_square, move.to_square), 0)
    return min(40_000, h_score), False


def gen_q_moves(board: chess.Board) -> list[chess.Move]:
    moves = [m for m in board.generate_legal_captures() if m.promotion in (None, chess.QUEEN)]
    if board.turn == chess.WHITE:
        from_mask = board.pieces_mask(chess.PAWN, chess.WHITE) & chess.BB_RANK_7
        to_mask = chess.BB_RANK_8 & ~board.occupied
    else:
        from_mask = board.pieces_mask(chess.PAWN, chess.BLACK) & chess.BB_RANK_2
        to_mask = chess.BB_RANK_1 & ~board.occupied
    if from_mask and to_mask:
        for m in board.generate_legal_moves(from_mask, to_mask):
            if m.promotion == chess.QUEEN:
                moves.append(m)
    return moves


def quiescence(
    board: chess.Board,
    alpha: int,
    beta: int,
    ply: int,
    q_depth: int,
    ctx: _SearchContext,
) -> int:
    ctx.check_stop()
    in_check = board.is_check()

    if in_check:
        moves = list(board.legal_moves)
        if not moves:
            return -CHECKMATE_SCORE + ply
        if q_depth <= -2:
            return eval_side_to_move(board, ctx)
        stand_pat = -CHECKMATE_SCORE
    else:
        stand_pat = eval_side_to_move(board, ctx)
        if stand_pat >= beta:
            return beta
        if stand_pat > alpha:
            alpha = stand_pat
        if q_depth <= 0:
            return alpha
        moves = gen_q_moves(board)

    scored = [(score_move_order(board, m), m) for m in moves]
    scored.sort(key=lambda x: x[0], reverse=True)

    for _, move in scored:
        if not in_check and not move.promotion:
            if board.is_en_passant(move):
                gain = PIECE_VALUES[chess.PAWN]
            else:
                v_pt = board.piece_type_at(move.to_square)
                gain = PIECE_VALUES[v_pt] if v_pt else 0
            if stand_pat + gain + 200 < alpha:
                continue

        board.push(move)
        try:
            score = -quiescence(board, -beta, -alpha, ply + 1, q_depth - 1, ctx)
        finally:
            board.pop()

        if score >= beta:
            return beta
        if score > alpha:
            alpha = score
    return alpha


def negamax(
    board: chess.Board,
    depth: int,
    alpha: int,
    beta: int,
    ply: int,
    ctx: _SearchContext,
    allow_null: bool = True,
    ext_left: int = 3,
) -> int:
    ctx.check_stop()
    key = chess.polyglot.zobrist_hash(board)

    if ply > 0:
        if (
            board.halfmove_clock >= 100
            or ctx.path_counts.get(key, 0) >= 1
            or (chess.popcount(board.occupied) <= 4 and board.is_insufficient_material())
        ):
            return 0

    in_check = board.is_check()
    orig_depth = depth
    if in_check and ext_left > 0:
        depth += 1
        ext_left -= 1

    orig_alpha = alpha
    entry = ctx.tt.get(key)
    tt_move = None
    if entry is not None:
        tt_depth, tt_flag, tt_score, tt_move = entry
        if tt_depth >= orig_depth and ply > 0:
            if tt_flag == TT_EXACT:
                return tt_score
            if tt_flag == TT_LOWER and tt_score > alpha:
                alpha = tt_score
            elif tt_flag == TT_UPPER and tt_score < beta:
                beta = tt_score
            if alpha >= beta:
                return tt_score

    if depth <= 0:
        return quiescence(board, alpha, beta, ply, 6, ctx)

    ctx.path_counts[key] = ctx.path_counts.get(key, 0) + 1
    try:
        if (
            allow_null
            and not in_check
            and depth >= 3
            and ply > 0
            and has_non_pawn_material(board, board.turn)
            and eval_side_to_move(board, ctx) >= beta
        ):
            r = 2 if depth < 6 else 3
            board.push(chess.Move.null())
            try:
                null_score = -negamax(
                    board, depth - 1 - r, -beta, -beta + 1, ply + 1, ctx, False, ext_left
                )
            finally:
                board.pop()
            if null_score >= beta and null_score < CHECKMATE_SCORE - 1000:
                return beta

        moves = list(board.legal_moves)
        if not moves:
            return -CHECKMATE_SCORE + ply if in_check else 0

        scored_moves = []
        for m in moves:
            sc, is_cap = score_move_smart(board, m, tt_move, ply, ctx.killers, ctx.history)
            scored_moves.append((sc, is_cap, m))
        scored_moves.sort(key=lambda x: x[0], reverse=True)

        best_score = -CHECKMATE_SCORE * 2
        best_move = scored_moves[0][2]

        for move_idx, (_, is_cap, move) in enumerate(scored_moves):
            board.push(move)
            try:
                gives_chk = board.is_check()
                if move_idx == 0:
                    score = -negamax(
                        board, depth - 1, -beta, -alpha, ply + 1, ctx, True, ext_left
                    )
                else:
                    use_lmr = (
                        depth >= 3
                        and move_idx >= 4
                        and not in_check
                        and not is_cap
                        and not move.promotion
                        and not gives_chk
                    )
                    if use_lmr:
                        red = 1 if (depth < 6 or move_idx < 10) else 2
                        score = -negamax(
                            board,
                            depth - 1 - red,
                            -alpha - 1,
                            -alpha,
                            ply + 1,
                            ctx,
                            True,
                            ext_left,
                        )
                    else:
                        score = alpha + 1

                    if score > alpha:
                        score = -negamax(
                            board,
                            depth - 1,
                            -alpha - 1,
                            -alpha,
                            ply + 1,
                            ctx,
                            True,
                            ext_left,
                        )
                        if alpha < score < beta:
                            score = -negamax(
                                board,
                                depth - 1,
                                -beta,
                                -alpha,
                                ply + 1,
                                ctx,
                                True,
                                ext_left,
                            )
            finally:
                board.pop()

            if score > best_score:
                best_score = score
                best_move = move
            if score > alpha:
                alpha = score
            if alpha >= beta:
                if not is_cap and not move.promotion:
                    klist = ctx.killers.setdefault(ply, [])
                    if move not in klist:
                        klist.insert(0, move)
                        if len(klist) > 2:
                            klist.pop()
                    hk = (board.turn, move.from_square, move.to_square)
                    ctx.history[hk] = min(40_000, ctx.history.get(hk, 0) + depth * depth)
                break

        if abs(best_score) < CHECKMATE_SCORE - 1000:
            if best_score <= orig_alpha:
                flag = TT_UPPER
            elif best_score >= beta:
                flag = TT_LOWER
            else:
                flag = TT_EXACT
            ctx.tt[key] = (orig_depth, flag, best_score, best_move)

        return best_score
    finally:
        cnt = ctx.path_counts[key] - 1
        if cnt <= 0:
            del ctx.path_counts[key]
        else:
            ctx.path_counts[key] = cnt


def build_path_counts(board: chess.Board) -> dict[int, int]:
    counts: dict[int, int] = {}
    tmp = board.copy(stack=True)
    counts[chess.polyglot.zobrist_hash(tmp)] = 1
    while tmp.move_stack:
        tmp.pop()
        h = chess.polyglot.zobrist_hash(tmp)
        counts[h] = counts.get(h, 0) + 1
    return counts


def ai_strong(
    board: chess.Board,
    cancel_event: threading.Event,
    tt: dict[int, tuple[int, int, int, chess.Move | None]] | None = None,
    history: dict[tuple[bool, int, int], int] | None = None,
    eval_cache: dict[int, int] | None = None,
    time_limit: float = 8.0,
    max_depth: int = 16,
) -> chess.Move:
    seq = tuple(m.uci() for m in board.move_stack)
    if seq in OPENING_BOOK:
        candidates = [chess.Move.from_uci(u) for u in OPENING_BOOK[seq]]
        legal_book = [m for m in candidates if m in board.legal_moves]
        if legal_book:
            return random.choice(legal_book)

    moves = list(board.legal_moves)
    if len(moves) == 1:
        return moves[0]

    tt_ref = tt if tt is not None else {}
    hist_ref = history if history is not None else {}
    ec_ref = eval_cache if eval_cache is not None else {}
    if len(tt_ref) > 300_000:
        tt_ref.clear()

    for k in list(hist_ref.keys()):
        nv = hist_ref[k] >> 1
        if nv:
            hist_ref[k] = nv
        else:
            del hist_ref[k]

    random.shuffle(moves)
    best_move = moves[0]
    prev_score = 0
    ctx = _SearchContext(
        cancel_event,
        time.monotonic() + time_limit,
        tt_ref,
        hist_ref,
        build_path_counts(board),
        ec_ref,
    )

    for depth in range(1, max_depth + 1):
        try:
            scored = [
                (
                    score_move_smart(board, m, best_move, 0, ctx.killers, ctx.history)[0],
                    m,
                )
                for m in moves
            ]
            scored.sort(key=lambda x: x[0], reverse=True)
            moves = [m for _, m in scored]

            if depth >= 4 and abs(prev_score) < CHECKMATE_SCORE - 1000:
                window = 60
                asp_alpha = prev_score - window
                asp_beta = prev_score + window
            else:
                asp_alpha = -CHECKMATE_SCORE * 2
                asp_beta = CHECKMATE_SCORE * 2

            while True:
                is_full = asp_alpha <= -CHECKMATE_SCORE and asp_beta >= CHECKMATE_SCORE
                alpha = asp_alpha
                beta = asp_beta
                iter_best_move = best_move
                iter_best_score = -CHECKMATE_SCORE * 2

                for idx, move in enumerate(moves):
                    board.push(move)
                    try:
                        if idx == 0:
                            score = -negamax(board, depth - 1, -beta, -alpha, 1, ctx, True, 3)
                        else:
                            score = -negamax(board, depth - 1, -alpha - 1, -alpha, 1, ctx, True, 3)
                            if alpha < score < beta:
                                score = -negamax(board, depth - 1, -beta, -alpha, 1, ctx, True, 3)
                    finally:
                        board.pop()

                    if score > iter_best_score:
                        iter_best_score = score
                        iter_best_move = move
                    if score > alpha:
                        alpha = score
                        if is_full and idx >= 1:
                            best_move = move
                    if alpha >= beta and not is_full:
                        break

                if not is_full and (iter_best_score <= asp_alpha or iter_best_score >= asp_beta):
                    asp_alpha = -CHECKMATE_SCORE * 2
                    asp_beta = CHECKMATE_SCORE * 2
                    continue
                break

            best_move = iter_best_move
            prev_score = iter_best_score
            ctx.max_depth_reached = depth
            if abs(iter_best_score) >= CHECKMATE_SCORE - 100:
                break
        except _SearchTimeout:
            break

    side_label = "Trắng" if board.turn == chess.WHITE else "Đen"
    print(
        f"[Minimax Pro v3 - {side_label}] Độ sâu: {ctx.max_depth_reached} | "
        f"Số nút: {ctx.nodes:,} | Điểm {side_label}: {prev_score:+d} cp"
    )
    return best_move


def choose_ai_move(
    board: chess.Board,
    ai_name: str,
    cancel_event: threading.Event,
    tt: dict[int, tuple[int, int, int, chess.Move | None]] | None = None,
    history: dict[tuple[bool, int, int], int] | None = None,
    eval_cache: dict[int, int] | None = None,
    sf_engine: chess.engine.SimpleEngine | None = None,
) -> chess.Move | None:
    if board.is_game_over():
        return None
    if ai_name == "Random":
        return ai_random(board)
    if ai_name == "Greedy":
        return ai_greedy(board)
    if ai_name == "Minimax D2":
        return ai_minimax(board, 2, cancel_event)
    if ai_name == "Minimax D3":
        return ai_minimax(board, 3, cancel_event)
    if ai_name == "Minimax Pro v3 (8s)":
        return ai_strong(
            board,
            cancel_event,
            tt=tt,
            history=history,
            eval_cache=eval_cache,
            time_limit=8.0,
        )
    if ai_name == "Stockfish (Max)":
        if sf_engine is not None:
            try:
                result = sf_engine.play(
                    board,
                    chess.engine.Limit(time=STOCKFISH_TIME_LIMIT),
                    info=chess.engine.INFO_BASIC | chess.engine.INFO_SCORE,
                )
                if result.move is not None:
                    depth = result.info.get("depth", "?")
                    sc = result.info.get("score")
                    side_label = "Trắng" if board.turn == chess.WHITE else "Đen"
                    sc_txt = str(sc.pov(board.turn)) if sc is not None else "?"
                    print(
                        f"[Stockfish - {side_label}] Độ sâu: {depth} | Điểm {side_label}: {sc_txt} | "
                        f"Nước đi: {result.move.uci()}"
                    )
                    return result.move
            except (chess.engine.EngineError, OSError) as exc:
                print(f"[Stockfish] Lỗi khi tính nước đi: {exc}")
        return ai_strong(
            board,
            cancel_event,
            tt=tt,
            history=history,
            eval_cache=eval_cache,
            time_limit=8.0,
        )
    return ai_random(board)


# ==============================================================================
# HỖ TRỢ FONT & VẼ QUÂN CỜ DỰ PHÒNG (VECTOR)
# ==============================================================================
def load_ui_font(size: int, bold: bool = False) -> pygame.font.Font:
    candidates = ["segoeui", "arial", "tahoma", "dejavusans", "notosans", "liberationsans"]
    for name in candidates:
        path = pygame.font.match_font(name, bold=bold)
        if path:
            try:
                return pygame.font.Font(path, size)
            except OSError:
                continue
    return pygame.font.SysFont(None, size, bold=bold)


def load_chess_font(size: int) -> pygame.font.Font | None:
    candidates = [
        "segoeuisymbol",
        "dejavusans",
        "notosanssymbols2",
        "notosanssymbols",
        "applesymbols",
        "symbola",
        "freesans",
    ]
    required = "".join(PIECE_GLYPHS.values())
    for name in candidates:
        path = pygame.font.match_font(name)
        if not path:
            continue
        try:
            font = pygame.font.Font(path, size)
            metrics = font.metrics(required)
            if all(m is not None for m in metrics):
                return font
        except Exception:
            continue
    return None


def draw_vector_piece(
    surface: pygame.Surface,
    piece_type: int,
    color: chess.Color,
    cx: int,
    cy: int,
    radius: int,
    font: pygame.font.Font,
) -> None:
    fill = WHITE_PIECE_FILL if color == chess.WHITE else BLACK_PIECE_FILL
    outline = WHITE_PIECE_OUTLINE if color == chess.WHITE else BLACK_PIECE_OUTLINE
    pygame.draw.circle(surface, fill, (cx, cy), radius)
    pygame.draw.circle(surface, outline, (cx, cy), radius, 3)
    label = font.render(PIECE_LETTERS[piece_type], True, outline)
    surface.blit(label, label.get_rect(center=(cx, cy)))


# ==============================================================================
# ỨNG DỤNG CHÍNH: NGƯỜI CHƠI VS AI (ĐỔI PHE TRẮNG / ĐEN TÙY Ý)
# ==============================================================================
class ChessHumanVsAI:
    def __init__(self) -> None:
        pygame.init()
        pygame.display.set_caption("Chess: Người chơi vs AI")
        self.screen = pygame.display.set_mode((WINDOW_W, WINDOW_H))
        self.clock = pygame.time.Clock()

        self.font_title = load_ui_font(24, bold=True)
        self.font_ui = load_ui_font(16, bold=False)
        self.font_ui_bold = load_ui_font(16, bold=True)
        self.font_small = load_ui_font(13, bold=False)
        self.font_tiny = load_ui_font(12, bold=False)
        self.font_mono = load_ui_font(14, bold=False)
        self.font_badge = load_ui_font(26, bold=True)

        self.chess_font = load_chess_font(56)
        self.chess_font_small = load_chess_font(16)
        self.piece_cache: dict[tuple[int, bool], pygame.Surface] = {}
        if self.chess_font:
            self._build_piece_cache()

        # Tự khởi động Stockfish nếu có file stockfish*.exe cạnh mã nguồn
        self.sf_engine: chess.engine.SimpleEngine | None = None
        sf_path = find_stockfish_path()
        if sf_path is None:
            print("[Stockfish] Chưa tìm thấy file stockfish*.exe trong thư mục dự án.")
        else:
            try:
                self.sf_engine = chess.engine.SimpleEngine.popen_uci(sf_path)
                cfg = {}
                if "UCI_LimitStrength" in self.sf_engine.options:
                    cfg["UCI_LimitStrength"] = False
                if "Skill Level" in self.sf_engine.options:
                    cfg["Skill Level"] = STOCKFISH_SKILL_LEVEL
                if "Threads" in self.sf_engine.options:
                    cfg["Threads"] = STOCKFISH_THREADS
                if "Hash" in self.sf_engine.options:
                    cfg["Hash"] = STOCKFISH_HASH_MB
                if cfg:
                    self.sf_engine.configure(cfg)
                print(
                    f"[Stockfish] Đã kết nối: {os.path.basename(sf_path)} | "
                    f"Skill={STOCKFISH_SKILL_LEVEL} | Threads={STOCKFISH_THREADS} | "
                    f"Hash={STOCKFISH_HASH_MB}MB | Time={STOCKFISH_TIME_LIMIT}s"
                )
            except Exception as exc:
                print(f"[Stockfish] Không thể khởi động {sf_path}: {exc}")
                if self.sf_engine is not None:
                    try:
                        self.sf_engine.quit()
                    except Exception:
                        pass
                self.sf_engine = None

        # Phe của người chơi & thiết lập AI
        # Mặc định: Bạn cầm Trắng, AI cầm Đen (dùng Stockfish nếu có .exe, ngược lại Minimax Pro v3)
        self.human_color: chess.Color = chess.WHITE
        self.ai_idx = 5 if self.sf_engine is not None else 4
        self.speed_idx = 1  # Mặc định: Vừa (0.4s)
        self.flipped = False

        # Trạng thái đa luồng cho AI
        self.result_lock = threading.Lock()
        self.engine_lock = threading.Lock()
        self.worker_id = 0
        self.cancel_event = threading.Event()
        self.ai_thinking = False
        self.pending_move: chess.Move | None = None
        self.pending_worker_id = -1

        # Trạng thái hộp chọn phong cấp
        self.promo_rects: list[tuple[int, pygame.Rect]] = []

        # Thông báo phụ (toast)
        self.toast_text = ""
        self.toast_until = 0.0

        self._init_buttons()
        self.reset_game()

    @property
    def ai_color(self) -> chess.Color:
        return chess.BLACK if self.human_color == chess.WHITE else chess.WHITE

    def _init_buttons(self) -> None:
        half_w = (PANEL_W - 10) // 2
        col1 = PANEL_X
        col2 = PANEL_X + half_w + 10

        self.btn_play_white = pygame.Rect(col1, 128, half_w, 36)
        self.btn_play_black = pygame.Rect(col2, 128, half_w, 36)
        self.btn_ai_type = pygame.Rect(PANEL_X, 172, PANEL_W, 36)

        self.btn_undo = pygame.Rect(col1, 280, half_w, 36)
        self.btn_reset = pygame.Rect(col2, 280, half_w, 36)
        self.btn_speed = pygame.Rect(col1, 324, half_w, 36)
        self.btn_flip = pygame.Rect(col2, 324, half_w, 36)
        self.btn_pgn = pygame.Rect(PANEL_X, 368, PANEL_W, 32)

        self.history_rect = pygame.Rect(PANEL_X, 412, PANEL_W, 242)

    def _build_piece_cache(self) -> None:
        offsets = [(-2, 0), (2, 0), (0, -2), (0, 2), (-1, -1), (1, -1), (-1, 1), (1, 1)]
        for piece_type, glyph in PIECE_GLYPHS.items():
            for is_white in (True, False):
                fill = WHITE_PIECE_FILL if is_white else BLACK_PIECE_FILL
                outline = WHITE_PIECE_OUTLINE if is_white else BLACK_PIECE_OUTLINE

                base_surf = self.chess_font.render(glyph, True, fill)
                out_surf = self.chess_font.render(glyph, True, outline)

                canvas = pygame.Surface((SQUARE_SIZE, SQUARE_SIZE), pygame.SRCALPHA)
                cx = (SQUARE_SIZE - base_surf.get_width()) // 2
                cy = (SQUARE_SIZE - base_surf.get_height()) // 2

                out_pts = offsets if is_white else [(-1, 0), (1, 0), (0, -1), (0, 1)]
                for dx, dy in out_pts:
                    canvas.blit(out_surf, (cx + dx, cy + dy))
                canvas.blit(base_surf, (cx, cy))
                self.piece_cache[(piece_type, is_white)] = canvas

    def _cancel_active_worker(self) -> None:
        with self.result_lock:
            self.worker_id += 1
            self.cancel_event.set()
            self.cancel_event = threading.Event()
            self.ai_thinking = False
            self.pending_move = None
            self.pending_worker_id = -1

    def clear_selection(self) -> None:
        self.selected_sq: int | None = None
        self.legal_target_squares: set[int] = set()
        self.capture_target_squares: set[int] = set()

    def select_square(self, sq: int) -> None:
        self.selected_sq = sq
        moves = [m for m in self.board.legal_moves if m.from_square == sq]
        self.legal_target_squares = {m.to_square for m in moves}
        self.capture_target_squares = {m.to_square for m in moves if self.board.is_capture(m)}

    def reset_game(self) -> None:
        self._cancel_active_worker()
        self.board = chess.Board()
        self.tt: dict[int, tuple[int, int, int, chess.Move | None]] = {}
        self.history_table: dict[tuple[bool, int, int], int] = {}
        self.eval_cache: dict[int, int] = {}
        self.last_move: chess.Move | None = None
        self.move_history_san: list[str] = []
        self.history_scroll = 0
        self.game_over = False
        self.game_result = "*"
        self.eval_cp = 0
        self.last_move_time = time.monotonic()
        self.promotion_pending: tuple[int, int] | None = None
        self.promo_rects = []
        self.clear_selection()
        self.check_game_end()

    def set_human_color(self, color: chess.Color) -> None:
        if color == self.human_color:
            return
        self._cancel_active_worker()
        self.human_color = color
        self.flipped = (color == chess.BLACK)
        self.clear_selection()
        self.promotion_pending = None
        self.promo_rects = []

        if self.game_over or not self.board.move_stack:
            self.reset_game()
            side_txt = "Trắng (đi trước)" if color == chess.WHITE else "Đen (AI Trắng đi trước)"
            self.show_toast(f"Ván mới: Bạn cầm {side_txt}", duration=2.8)
        else:
            self.last_move_time = time.monotonic()
            self.check_game_end()
            side_txt = "Trắng" if color == chess.WHITE else "Đen"
            self.show_toast(
                f"Đã đổi phe: Bạn cầm {side_txt} (bấm R nếu muốn ván mới)",
                duration=3.0,
            )

    def show_toast(self, text: str, duration: float = 2.5) -> None:
        self.toast_text = text
        self.toast_until = time.monotonic() + duration

    def start_ai_search(self) -> None:
        if self.game_over or self.board.turn != self.ai_color or self.ai_thinking:
            return
        with self.result_lock:
            self.worker_id += 1
            wid = self.worker_id
            cancel_ev = self.cancel_event
            self.ai_thinking = True
            self.pending_move = None
            self.pending_worker_id = -1

        board_copy = self.board.copy(stack=True)
        ai_name = AI_TYPES[self.ai_idx]
        tt_ref = self.tt
        hist_ref = self.history_table
        ec_ref = self.eval_cache
        sf_ref = self.sf_engine

        def worker() -> None:
            with self.engine_lock:
                with self.result_lock:
                    if wid != self.worker_id or cancel_ev.is_set():
                        return
                move = choose_ai_move(
                    board_copy,
                    ai_name,
                    cancel_ev,
                    tt=tt_ref,
                    history=hist_ref,
                    eval_cache=ec_ref,
                    sf_engine=sf_ref,
                )
            with self.result_lock:
                if wid == self.worker_id and not cancel_ev.is_set():
                    self.pending_move = move
                    self.pending_worker_id = wid
                    self.ai_thinking = False

        threading.Thread(target=worker, daemon=True).start()

    def check_game_end(self) -> None:
        turn_label = "Trắng" if self.board.turn == chess.WHITE else "Đen"
        if self.board.is_checkmate():
            self.game_over = True
            if self.board.turn == self.human_color:
                self.game_result = "0-1" if self.board.turn == chess.WHITE else "1-0"
                ai_side = "Trắng" if self.ai_color == chess.WHITE else "Đen"
                self.status_message = f"Chiếu hết! AI ({ai_side}) thắng"
            else:
                self.game_result = "1-0" if self.human_color == chess.WHITE else "0-1"
                self.status_message = "Chiếu hết! Bạn thắng!"
        elif self.board.is_stalemate():
            self.game_over = True
            self.game_result = "1/2-1/2"
            self.status_message = "Hòa cờ (Hết nước đi)"
        elif self.board.is_insufficient_material():
            self.game_over = True
            self.game_result = "1/2-1/2"
            self.status_message = "Hòa cờ (Thiếu lực lượng)"
        elif self.board.is_fivefold_repetition() or self.board.is_repetition(3):
            self.game_over = True
            self.game_result = "1/2-1/2"
            self.status_message = "Hòa cờ (Lặp thế cờ 3 lần)"
        elif self.board.is_seventyfive_moves() or self.board.halfmove_clock >= 100:
            self.game_over = True
            self.game_result = "1/2-1/2"
            self.status_message = "Hòa cờ (Luật 50 nước)"
        elif self.board.turn == self.human_color:
            self.status_message = (
                "Bạn đang bị chiếu!" if self.board.is_check() else f"Lượt bạn ({turn_label})"
            )
        else:
            self.status_message = (
                "AI đang bị chiếu!" if self.board.is_check() else f"Lượt AI ({turn_label})"
            )

    def apply_move(self, move: chess.Move) -> None:
        if move not in self.board.legal_moves:
            return
        san = self.board.san(move)
        self.board.push(move)
        self.move_history_san.append(san)
        self.last_move = move
        self.last_move_time = time.monotonic()
        self.history_scroll = 0
        self.eval_cp = evaluate_board(self.board)
        self.check_game_end()

        if self.game_over:
            print("\n=== PGN VÁN ĐẤU ===\n" + self.format_pgn_text() + "\n")

    def undo_move(self) -> None:
        if self.promotion_pending is not None:
            self.promotion_pending = None
            self.promo_rects = []
            return
        if not self.board.move_stack:
            self.show_toast("Chưa có nước đi nào để đi lại!")
            return

        self._cancel_active_worker()

        # Lùi 2 nửa nước nếu đang lượt người chơi (undo cả AI + bạn), ngược lại lùi 1 nửa nước
        steps = 2 if (self.board.turn == self.human_color and len(self.board.move_stack) >= 2) else 1
        for _ in range(steps):
            self.board.pop()
            if self.move_history_san:
                self.move_history_san.pop()

        self.last_move = self.board.peek() if self.board.move_stack else None
        self.clear_selection()
        self.promotion_pending = None
        self.promo_rects = []
        self.game_over = False
        self.game_result = "*"
        self.history_scroll = 0
        self.eval_cp = evaluate_board(self.board)
        self.check_game_end()
        self.show_toast(f"Đã đi lại {steps} nửa nước")

    def format_pgn_text(self) -> str:
        game = chess.pgn.Game.from_board(self.board)
        now = datetime.now()
        ai_label = AI_TYPES[self.ai_idx]
        if ai_label == "Stockfish (Max)" and self.sf_engine is None:
            ai_label = "Minimax Pro v3 (8s)"
        game.headers["Event"] = "Chess Human vs AI"
        game.headers["Date"] = now.strftime("%Y.%m.%d")
        if self.human_color == chess.WHITE:
            game.headers["White"] = "Human"
            game.headers["Black"] = f"AI ({ai_label})"
        else:
            game.headers["White"] = f"AI ({ai_label})"
            game.headers["Black"] = "Human"
        game.headers["Result"] = self.game_result
        return str(game)

    def save_pgn(self) -> None:
        if not self.board.move_stack:
            self.show_toast("Chưa có nước đi nào để lưu!")
            return
        now = datetime.now()
        filename = f"chess_vs_ai_{now.strftime('%Y%m%d_%H%M%S')}.pgn"
        with open(filename, "w", encoding="utf-8") as f:
            f.write(self.format_pgn_text() + "\n\n")
        self.show_toast(f"Đã lưu: {filename}", duration=3.0)

    def square_to_screen(self, sq: int) -> tuple[int, int]:
        rank = chess.square_rank(sq)
        file = chess.square_file(sq)
        if not self.flipped:
            row = 7 - rank
            col = file
        else:
            row = rank
            col = 7 - file
        return BOARD_X + col * SQUARE_SIZE, BOARD_Y + row * SQUARE_SIZE

    def screen_to_square(self, pos: tuple[int, int]) -> int | None:
        mx, my = pos
        if not (BOARD_X <= mx < BOARD_X + BOARD_SIZE and BOARD_Y <= my < BOARD_Y + BOARD_SIZE):
            return None
        col = (mx - BOARD_X) // SQUARE_SIZE
        row = (my - BOARD_Y) // SQUARE_SIZE
        if not self.flipped:
            file, rank = col, 7 - row
        else:
            file, rank = 7 - col, row
        return chess.square(file, rank)

    def handle_board_click(self, sq: int) -> None:
        piece = self.board.piece_at(sq)

        if self.selected_sq is None:
            if piece and piece.color == self.human_color:
                self.select_square(sq)
            return

        if sq == self.selected_sq:
            self.clear_selection()
            return

        if piece and piece.color == self.human_color:
            self.select_square(sq)
            return

        if sq in self.legal_target_squares:
            promo_test = chess.Move(self.selected_sq, sq, promotion=chess.QUEEN)
            if promo_test in self.board.legal_moves:
                self.promotion_pending = (self.selected_sq, sq)
                self.clear_selection()
                return

            move = chess.Move(self.selected_sq, sq)
            if move in self.board.legal_moves:
                self.clear_selection()
                self.apply_move(move)
                return

        self.clear_selection()

    def handle_promotion_click(self, pos: tuple[int, int]) -> None:
        if self.promotion_pending is None:
            return
        from_sq, to_sq = self.promotion_pending
        for ptype, rect in self.promo_rects:
            if rect.collidepoint(pos):
                move = chess.Move(from_sq, to_sq, promotion=ptype)
                self.promotion_pending = None
                self.promo_rects = []
                if move in self.board.legal_moves:
                    self.apply_move(move)
                return
        self.promotion_pending = None
        self.promo_rects = []

    def handle_click(self, pos: tuple[int, int]) -> None:
        if self.promotion_pending is not None:
            if self.btn_reset.collidepoint(pos):
                self.reset_game()
                return
            self.handle_promotion_click(pos)
            return

        if self.btn_play_white.collidepoint(pos):
            self.set_human_color(chess.WHITE)
        elif self.btn_play_black.collidepoint(pos):
            self.set_human_color(chess.BLACK)
        elif self.btn_ai_type.collidepoint(pos):
            self.ai_idx = (self.ai_idx + 1) % len(AI_TYPES)
            if AI_TYPES[self.ai_idx] == "Stockfish (Max)" and self.sf_engine is None:
                self.show_toast("Chưa có stockfish.exe → dùng tạm Minimax Pro v3 (8s)", duration=3.5)
            if self.board.turn == self.ai_color and not self.game_over:
                self._cancel_active_worker()
        elif self.btn_undo.collidepoint(pos):
            self.undo_move()
        elif self.btn_reset.collidepoint(pos):
            self.reset_game()
        elif self.btn_speed.collidepoint(pos):
            self.speed_idx = (self.speed_idx + 1) % len(SPEED_OPTIONS)
        elif self.btn_flip.collidepoint(pos):
            self.flipped = not self.flipped
        elif self.btn_pgn.collidepoint(pos):
            self.save_pgn()
        elif not self.game_over and self.board.turn == self.human_color:
            sq = self.screen_to_square(pos)
            if sq is not None:
                self.handle_board_click(sq)

    def handle_keydown(self, key: int) -> None:
        if key == pygame.K_ESCAPE:
            self.promotion_pending = None
            self.promo_rects = []
            self.clear_selection()
        elif key == pygame.K_s:
            self.set_human_color(self.ai_color)
        elif key == pygame.K_z:
            self.undo_move()
        elif key == pygame.K_r:
            self.reset_game()
        elif key == pygame.K_f:
            self.flipped = not self.flipped
        elif key == pygame.K_p:
            self.save_pgn()

    def update(self) -> None:
        if self.game_over or self.board.turn == self.human_color:
            return

        move_to_apply = None
        with self.result_lock:
            if self.pending_move is not None and self.pending_worker_id == self.worker_id:
                move_to_apply = self.pending_move
                self.pending_move = None
                self.pending_worker_id = -1

        _, delay = SPEED_OPTIONS[self.speed_idx]
        elapsed = time.monotonic() - self.last_move_time

        if move_to_apply is not None:
            if elapsed >= delay:
                self.apply_move(move_to_apply)
            else:
                with self.result_lock:
                    self.pending_move = move_to_apply
                    self.pending_worker_id = self.worker_id
            return

        if not self.ai_thinking:
            self.start_ai_search()

    def draw_board(self) -> None:
        frame = pygame.Rect(BOARD_X - 4, BOARD_Y - 4, BOARD_SIZE + 8, BOARD_SIZE + 8)
        pygame.draw.rect(self.screen, (20, 23, 28), frame, border_radius=4)

        checked_king_sq = self.board.king(self.board.turn) if self.board.is_check() else None

        for row in range(8):
            for col in range(8):
                sq = chess.square(7 - col, row) if self.flipped else chess.square(col, 7 - row)
                x = BOARD_X + col * SQUARE_SIZE
                y = BOARD_Y + row * SQUARE_SIZE
                is_light = (chess.square_rank(sq) + chess.square_file(sq)) % 2 == 1

                color = LIGHT_SQ if is_light else DARK_SQ
                if self.last_move and sq in (self.last_move.from_square, self.last_move.to_square):
                    color = LAST_MOVE_LIGHT if is_light else LAST_MOVE_DARK
                if sq == self.selected_sq:
                    color = SELECTED_SQ_LIGHT if is_light else SELECTED_SQ_DARK

                pygame.draw.rect(self.screen, color, (x, y, SQUARE_SIZE, SQUARE_SIZE))

                if sq == checked_king_sq:
                    overlay = pygame.Surface((SQUARE_SIZE, SQUARE_SIZE), pygame.SRCALPHA)
                    overlay.fill((*CHECK_COLOR, 165))
                    self.screen.blit(overlay, (x, y))

        for i in range(8):
            rank_label = str(i + 1) if self.flipped else str(8 - i)
            file_label = "hgfedcba"[i] if self.flipped else "abcdefgh"[i]

            r_surf = self.font_small.render(rank_label, True, TEXT_MUTED)
            self.screen.blit(
                r_surf,
                r_surf.get_rect(center=(BOARD_X - 16, BOARD_Y + i * SQUARE_SIZE + SQUARE_SIZE // 2)),
            )

            f_surf = self.font_small.render(file_label, True, TEXT_MUTED)
            self.screen.blit(
                f_surf,
                f_surf.get_rect(center=(BOARD_X + i * SQUARE_SIZE + SQUARE_SIZE // 2, BOARD_Y + BOARD_SIZE + 14)),
            )

        for sq, piece in self.board.piece_map().items():
            x, y = self.square_to_screen(sq)
            if self.chess_font:
                self.screen.blit(self.piece_cache[(piece.piece_type, piece.color)], (x, y))
            else:
                draw_vector_piece(
                    self.screen,
                    piece.piece_type,
                    piece.color,
                    x + SQUARE_SIZE // 2,
                    y + SQUARE_SIZE // 2,
                    SQUARE_SIZE // 2 - 10,
                    self.font_badge,
                )

        if self.selected_sq is not None and not self.game_over and self.board.turn == self.human_color:
            hint_layer = pygame.Surface((SQUARE_SIZE, SQUARE_SIZE), pygame.SRCALPHA)
            center = (SQUARE_SIZE // 2, SQUARE_SIZE // 2)
            for sq in self.legal_target_squares:
                x, y = self.square_to_screen(sq)
                hint_layer.fill((0, 0, 0, 0))
                if sq in self.capture_target_squares:
                    pygame.draw.circle(hint_layer, LEGAL_RING_COLOR, center, SQUARE_SIZE // 2 - 4, width=6)
                else:
                    pygame.draw.circle(hint_layer, LEGAL_DOT_COLOR, center, SQUARE_SIZE // 6)
                self.screen.blit(hint_layer, (x, y))

    def draw_promotion_popup(self, mouse_pos: tuple[int, int]) -> None:
        overlay = pygame.Surface((BOARD_SIZE, BOARD_SIZE), pygame.SRCALPHA)
        overlay.fill((15, 18, 22, 160))
        self.screen.blit(overlay, (BOARD_X, BOARD_Y))

        box_w = SQUARE_SIZE * 4 + 40
        box_h = SQUARE_SIZE + 58
        box_x = BOARD_X + (BOARD_SIZE - box_w) // 2
        box_y = BOARD_Y + (BOARD_SIZE - box_h) // 2
        box_rect = pygame.Rect(box_x, box_y, box_w, box_h)

        pygame.draw.rect(self.screen, PANEL_CARD, box_rect, border_radius=10)
        pygame.draw.rect(self.screen, PANEL_BORDER, box_rect, width=2, border_radius=10)

        title = self.font_ui_bold.render("Chọn quân phong cấp", True, TEXT_MAIN)
        self.screen.blit(title, title.get_rect(center=(box_rect.centerx, box_y + 22)))

        self.promo_rects = []
        start_x = box_x + 14
        item_y = box_y + 42
        is_human_white = (self.human_color == chess.WHITE)
        for i, ptype in enumerate(PROMO_CHOICES):
            rect = pygame.Rect(start_x + i * (SQUARE_SIZE + 4), item_y, SQUARE_SIZE, SQUARE_SIZE)
            bg = ACCENT if rect.collidepoint(mouse_pos) else BTN_BG
            pygame.draw.rect(self.screen, bg, rect, border_radius=8)
            pygame.draw.rect(self.screen, PANEL_BORDER, rect, width=1, border_radius=8)

            if self.chess_font:
                self.screen.blit(self.piece_cache[(ptype, is_human_white)], rect.topleft)
            else:
                draw_vector_piece(
                    self.screen,
                    ptype,
                    self.human_color,
                    rect.centerx,
                    rect.centery,
                    SQUARE_SIZE // 2 - 10,
                    self.font_badge,
                )
            self.promo_rects.append((ptype, rect))

    def draw_eval_bar(self) -> None:
        bar_rect = pygame.Rect(EVAL_X, BOARD_Y, EVAL_W, BOARD_SIZE)
        pygame.draw.rect(self.screen, (42, 44, 48), bar_rect, border_radius=4)

        if self.eval_cp >= CHECKMATE_SCORE - 500:
            white_ratio = 1.0
        elif self.eval_cp <= -(CHECKMATE_SCORE - 500):
            white_ratio = 0.0
        else:
            white_ratio = 0.5 + 0.5 * math.tanh(self.eval_cp / 450.0)

        white_h = int(BOARD_SIZE * white_ratio)
        if not self.flipped:
            white_rect = pygame.Rect(EVAL_X, BOARD_Y + BOARD_SIZE - white_h, EVAL_W, white_h)
        else:
            white_rect = pygame.Rect(EVAL_X, BOARD_Y, EVAL_W, white_h)

        pygame.draw.rect(self.screen, WHITE_PIECE_FILL, white_rect, border_radius=3)
        pygame.draw.rect(self.screen, PANEL_BORDER, bar_rect, width=1, border_radius=4)

    def draw_button(
        self,
        rect: pygame.Rect,
        text: str,
        mouse_pos: tuple[int, int],
        accent: bool = False,
        warn: bool = False,
    ) -> None:
        hovered = rect.collidepoint(mouse_pos)
        if accent:
            bg = ACCENT_HOVER if hovered else ACCENT
        elif warn:
            bg = BTN_WARN_HOVER if hovered else BTN_WARN
        else:
            bg = BTN_HOVER if hovered else BTN_BG

        pygame.draw.rect(self.screen, bg, rect, border_radius=6)
        pygame.draw.rect(self.screen, PANEL_BORDER, rect, width=1, border_radius=6)
        label = self.font_ui.render(text, True, TEXT_MAIN)
        self.screen.blit(label, label.get_rect(center=rect.center))

    def get_captured_summary(self) -> tuple[list[tuple[int, int]], list[tuple[int, int]], int]:
        def missing_items(color: chess.Color) -> list[tuple[int, int]]:
            items = []
            for ptype in (chess.QUEEN, chess.ROOK, chess.BISHOP, chess.KNIGHT, chess.PAWN):
                cur = len(self.board.pieces(ptype, color))
                missing = max(0, START_COUNTS[ptype] - cur)
                if missing > 0:
                    items.append((ptype, missing))
            return items

        mat_human = sum(
            len(self.board.pieces(pt, self.human_color)) * (PIECE_VALUES[pt] // 100)
            for pt in START_COUNTS
        )
        mat_ai = sum(
            len(self.board.pieces(pt, self.ai_color)) * (PIECE_VALUES[pt] // 100)
            for pt in START_COUNTS
        )
        return missing_items(self.ai_color), missing_items(self.human_color), mat_human - mat_ai

    def draw_captured_row(self, label: str, items: list[tuple[int, int]], advantage: int, y: int) -> None:
        adv_txt = f" (+{advantage})" if advantage > 0 else ""
        lbl = self.font_small.render(f"{label}:{adv_txt}", True, TEXT_MUTED)
        self.screen.blit(lbl, (PANEL_X + 10, y))

        cur_x = PANEL_X + 104
        if not items:
            dash = self.font_small.render("-", True, TEXT_MUTED)
            self.screen.blit(dash, (cur_x, y))
            return

        for ptype, count in items:
            if self.chess_font_small:
                icon = self.chess_font_small.render(PIECE_GLYPHS[ptype], True, TEXT_MAIN)
                self.screen.blit(icon, (cur_x, y - 3))
            else:
                icon = self.font_small.render(PIECE_LETTERS[ptype], True, TEXT_MAIN)
                self.screen.blit(icon, (cur_x, y))
            cur_x += icon.get_width()

            if count > 1:
                cnt_surf = self.font_tiny.render(f"×{count}", True, TEXT_MUTED)
                self.screen.blit(cnt_surf, (cur_x + 1, y + 1))
                cur_x += cnt_surf.get_width() + 1
            cur_x += 5

    def draw_side_panel(self, mouse_pos: tuple[int, int]) -> None:
        title = self.font_title.render("Chess vs AI", True, TEXT_MAIN)
        self.screen.blit(title, (PANEL_X, 24))
        eval_text = (
            "M"
            if abs(self.eval_cp) >= CHECKMATE_SCORE - 500
            else f"{self.eval_cp / 100.0:+.1f}"
        )
        eval_surf = self.font_ui_bold.render(f"Eval: {eval_text}", True, ACCENT)
        self.screen.blit(eval_surf, eval_surf.get_rect(topright=(PANEL_X + PANEL_W, 30)))

        # Thẻ trạng thái ván đấu
        status_rect = pygame.Rect(PANEL_X, 68, PANEL_W, 48)
        pygame.draw.rect(self.screen, PANEL_CARD, status_rect, border_radius=8)
        pygame.draw.rect(self.screen, PANEL_BORDER, status_rect, width=1, border_radius=8)

        display_status = self.status_message
        if self.game_over:
            status_color = (245, 208, 102)
        elif self.promotion_pending is not None:
            display_status = "Chọn quân phong cấp..."
            status_color = (245, 208, 102)
        elif self.ai_thinking:
            ai_name = AI_TYPES[self.ai_idx]
            display_status = f"{ai_name} đang tính..."
            status_color = (145, 205, 245)
        elif self.board.is_check():
            status_color = (245, 110, 110)
        else:
            status_color = TEXT_MAIN

        st_surf = self.font_ui_bold.render(display_status, True, status_color)
        self.screen.blit(st_surf, st_surf.get_rect(center=status_rect.center))

        # 2 nút chọn phe cho người chơi (AI tự động nhận phe còn lại)
        self.draw_button(
            self.btn_play_white,
            "Bạn cầm Trắng",
            mouse_pos,
            accent=(self.human_color == chess.WHITE),
        )
        self.draw_button(
            self.btn_play_black,
            "Bạn cầm Đen",
            mouse_pos,
            accent=(self.human_color == chess.BLACK),
        )

        # Nút chọn độ khó cho AI (hiển thị đúng phe AI đang cầm)
        ai_side_label = "Trắng" if self.ai_color == chess.WHITE else "Đen"
        ai_btn_label = AI_TYPES[self.ai_idx]
        if ai_btn_label == "Stockfish (Max)" and self.sf_engine is None:
            ai_btn_label = "Stockfish (Thiếu .exe)"
        self.draw_button(
            self.btn_ai_type,
            f"AI ({ai_side_label}):  {ai_btn_label}",
            mouse_pos,
            accent=(not self.game_over and self.board.turn == self.ai_color),
        )

        # Thẻ quân đã ăn
        cap_rect = pygame.Rect(PANEL_X, 220, PANEL_W, 48)
        pygame.draw.rect(self.screen, PANEL_CARD, cap_rect, border_radius=8)
        pygame.draw.rect(self.screen, PANEL_BORDER, cap_rect, width=1, border_radius=8)
        human_captured, ai_captured, diff = self.get_captured_summary()
        self.draw_captured_row("Bạn ăn", human_captured, diff, 226)
        self.draw_captured_row("AI ăn", ai_captured, -diff, 247)

        # Các nút điều khiển
        self.draw_button(self.btn_undo, "Đi lại (Z)", mouse_pos)
        self.draw_button(self.btn_reset, "Ván mới (R)", mouse_pos, warn=True)
        self.draw_button(self.btn_speed, f"Tốc độ AI: {SPEED_OPTIONS[self.speed_idx][0]}", mouse_pos)
        self.draw_button(self.btn_flip, "Lật bàn cờ (F)", mouse_pos)
        self.draw_button(self.btn_pgn, "Lưu PGN (P)", mouse_pos)

        # Khung lịch sử nước đi
        pygame.draw.rect(self.screen, PANEL_CARD, self.history_rect, border_radius=8)
        pygame.draw.rect(self.screen, PANEL_BORDER, self.history_rect, width=1, border_radius=8)

        hdr = self.font_ui_bold.render(
            f"Lịch sử nước đi ({len(self.move_history_san)} nửa nước)", True, TEXT_MAIN
        )
        self.screen.blit(hdr, (PANEL_X + 12, self.history_rect.y + 8))
        pygame.draw.line(
            self.screen,
            PANEL_BORDER,
            (PANEL_X + 10, self.history_rect.y + 32),
            (PANEL_X + PANEL_W - 10, self.history_rect.y + 32),
        )

        pairs = []
        for i in range(0, len(self.move_history_san), 2):
            move_num = i // 2 + 1
            w_san = self.move_history_san[i]
            b_san = self.move_history_san[i + 1] if i + 1 < len(self.move_history_san) else ""
            pairs.append((move_num, w_san, b_san))

        max_rows = 10
        max_scroll = max(0, len(pairs) - max_rows)
        self.history_scroll = max(0, min(self.history_scroll, max_scroll))
        end_idx = len(pairs) - self.history_scroll
        start_idx = max(0, end_idx - max_rows)

        y_row = self.history_rect.y + 40
        for move_num, w_san, b_san in pairs[start_idx:end_idx]:
            is_last = (move_num == len(pairs))
            row_color = (245, 208, 102) if is_last else TEXT_MAIN
            num_surf = self.font_mono.render(f"{move_num:>2}.", True, TEXT_MUTED)
            w_surf = self.font_mono.render(f"{w_san:<8}", True, row_color)
            b_surf = self.font_mono.render(b_san, True, row_color)
            self.screen.blit(num_surf, (PANEL_X + 14, y_row))
            self.screen.blit(w_surf, (PANEL_X + 54, y_row))
            self.screen.blit(b_surf, (PANEL_X + 160, y_row))
            y_row += 19

        # Thanh hướng dẫn phím tắt dưới cùng
        my_color_txt = "Trắng" if self.human_color == chess.WHITE else "Đen"
        hint_text = (
            self.toast_text
            if time.monotonic() < self.toast_until
            else f"Click quân {my_color_txt} để đi  |  S: Đổi phe  |  Z: Đi lại  |  R: Ván mới  |  F: Lật bàn  |  P: Lưu PGN  |  Esc: Bỏ chọn"
        )
        hint_color = ACCENT_HOVER if time.monotonic() < self.toast_until else TEXT_MUTED
        hint_surf = self.font_small.render(hint_text, True, hint_color)
        self.screen.blit(hint_surf, hint_surf.get_rect(center=(WINDOW_W // 2, WINDOW_H - 18)))

    def run(self) -> None:
        running = True
        while running:
            self.clock.tick(FPS)
            mouse_pos = pygame.mouse.get_pos()

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    self.handle_click(event.pos)
                elif event.type == pygame.MOUSEWHEEL:
                    if self.history_rect.collidepoint(mouse_pos):
                        self.history_scroll += event.y
                elif event.type == pygame.KEYDOWN:
                    self.handle_keydown(event.key)

            self.update()

            self.screen.fill(BG_COLOR)
            self.draw_board()
            self.draw_eval_bar()
            self.draw_side_panel(mouse_pos)
            if self.promotion_pending is not None:
                self.draw_promotion_popup(mouse_pos)
            pygame.display.flip()

        self._cancel_active_worker()
        with self.engine_lock:
            if self.sf_engine is not None:
                try:
                    self.sf_engine.quit()
                except Exception:
                    pass
                self.sf_engine = None
        pygame.quit()


if __name__ == "__main__":
    ChessHumanVsAI().run()

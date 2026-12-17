import math
import random
import threading
import time
from datetime import datetime

import chess
import chess.pgn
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
CHECK_COLOR = (224, 72, 72)

WHITE_PIECE_FILL = (250, 249, 244)
WHITE_PIECE_OUTLINE = (28, 30, 34)
BLACK_PIECE_FILL = (32, 35, 40)
BLACK_PIECE_OUTLINE = (232, 234, 236)

# Các tốc độ chờ giữa 2 nước đi (giây)
SPEED_OPTIONS = [
    ("Chậm", 1.0),
    ("Vừa", 0.45),
    ("Nhanh", 0.12),
    ("Tức thì", 0.0),
]

AI_TYPES = [
    "Random",
    "Greedy",
    "Minimax D2",
    "Minimax D3",
]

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

# Các bảng viết theo góc nhìn Trắng (từ hàng 8 xuống hàng 1)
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

PST_MAP = {
    chess.PAWN: PST_PAWN,
    chess.KNIGHT: PST_KNIGHT,
    chess.BISHOP: PST_BISHOP,
    chess.ROOK: PST_ROOK,
    chess.QUEEN: PST_QUEEN,
    chess.KING: PST_KING,
}

# Dùng glyph đặc (\u265A-\u265F) rồi tự tô màu + viền cho cả hai bên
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
# CÁC HÀM AI
# ==============================================================================
def evaluate_board(board: chess.Board, ply: int = 0) -> int:
    """Chấm điểm thế cờ từ góc nhìn Trắng (+ lợi cho Trắng, - lợi cho Đen)."""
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
        pst = PST_MAP[piece.piece_type]
        if piece.color == chess.WHITE:
            score += val + pst[sq ^ 56]
        else:
            score -= val + pst[sq]
    return score


def score_move_order(board: chess.Board, move: chess.Move) -> int:
    """Ưu tiên duyệt nước ăn quân giá trị cao (MVV-LVA) và phong cấp trước."""
    priority = 0
    if board.is_capture(move):
        if board.is_en_passant(move):
            victim_val = PIECE_VALUES[chess.PAWN]
        else:
            victim = board.piece_at(move.to_square)
            victim_val = PIECE_VALUES[victim.piece_type] if victim else 0
        attacker = board.piece_at(move.from_square)
        attacker_val = PIECE_VALUES[attacker.piece_type] if attacker else 0
        priority += 10 * victim_val - attacker_val
    if move.promotion:
        priority += PIECE_VALUES[move.promotion] * 2
    return priority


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
    random.shuffle(moves)  # Tránh 2 ván giống hệt nhau khi điểm hòa nhau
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


def choose_ai_move(
    board: chess.Board,
    ai_name: str,
    cancel_event: threading.Event,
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
    """Vẽ huy hiệu quân cờ vector nếu máy không có font Unicode cờ vua."""
    fill = WHITE_PIECE_FILL if color == chess.WHITE else BLACK_PIECE_FILL
    outline = WHITE_PIECE_OUTLINE if color == chess.WHITE else BLACK_PIECE_OUTLINE
    pygame.draw.circle(surface, fill, (cx, cy), radius)
    pygame.draw.circle(surface, outline, (cx, cy), radius, 3)
    label = font.render(PIECE_LETTERS[piece_type], True, outline)
    surface.blit(label, label.get_rect(center=(cx, cy)))


# ==============================================================================
# ỨNG DỤNG CHÍNH
# ==============================================================================
class ChessArenaApp:
    def __init__(self) -> None:
        pygame.init()
        pygame.display.set_caption("AI Chess Arena - 2 AI Tự Đấu")
        self.screen = pygame.display.set_mode((WINDOW_W, WINDOW_H))
        self.clock = pygame.time.Clock()

        # Font chữ & font quân cờ
        self.font_title = load_ui_font(24, bold=True)
        self.font_ui = load_ui_font(16, bold=False)
        self.font_ui_bold = load_ui_font(16, bold=True)
        self.font_small = load_ui_font(13, bold=False)
        self.font_mono = load_ui_font(14, bold=False)
        self.font_badge = load_ui_font(26, bold=True)

        self.chess_font = load_chess_font(56)
        self.chess_font_small = load_chess_font(20)
        self.piece_cache: dict[tuple[int, bool], pygame.Surface] = {}
        if self.chess_font:
            self._build_piece_cache()

        # Thiết lập bàn cờ & AI
        self.white_ai_idx = 2  # Minimax D2
        self.black_ai_idx = 3  # Minimax D3
        self.speed_idx = 1     # Vừa (0.45s)
        self.flipped = False
        self.paused = False
        self.step_requested = False

        # Trạng thái đa luồng
        self.result_lock = threading.Lock()
        self.worker_id = 0
        self.cancel_event = threading.Event()
        self.ai_thinking = False
        self.pending_move: chess.Move | None = None
        self.pending_worker_id = -1

        # Thông báo phụ (vd: khi lưu PGN)
        self.toast_text = ""
        self.toast_until = 0.0

        # Hình chữ nhật các nút bấm ở thanh bên
        self._init_buttons()

        # Khởi tạo ván đấu đầu tiên
        self.reset_game()

    def _init_buttons(self) -> None:
        half_w = (PANEL_W - 10) // 2
        col1 = PANEL_X
        col2 = PANEL_X + half_w + 10

        self.btn_white_ai = pygame.Rect(PANEL_X, 128, PANEL_W, 36)
        self.btn_black_ai = pygame.Rect(PANEL_X, 172, PANEL_W, 36)

        self.btn_pause = pygame.Rect(col1, 280, half_w, 36)
        self.btn_step = pygame.Rect(col2, 280, half_w, 36)
        self.btn_reset = pygame.Rect(col1, 324, half_w, 36)
        self.btn_speed = pygame.Rect(col2, 324, half_w, 36)
        self.btn_flip = pygame.Rect(col1, 368, half_w, 32)
        self.btn_pgn = pygame.Rect(col2, 368, half_w, 32)

        self.history_rect = pygame.Rect(PANEL_X, 412, PANEL_W, 242)

    def _build_piece_cache(self) -> None:
        """Render sẵn ảnh quân cờ kèm viền tương phản để vẽ cực nhanh và sắc nét."""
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

                # Vẽ viền mềm hơn cho quân Đen để giữ nét thanh thoát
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

    def reset_game(self) -> None:
        self._cancel_active_worker()
        self.board = chess.Board()
        self.last_move: chess.Move | None = None
        self.move_history_san: list[str] = []
        self.history_scroll = 0
        self.game_over = False
        self.game_result = "*"
        self.status_message = "Trắng đến lượt"
        self.eval_cp = 0
        self.step_requested = False
        self.last_move_time = time.monotonic()

    def show_toast(self, text: str, duration: float = 2.5) -> None:
        self.toast_text = text
        self.toast_until = time.monotonic() + duration

    def get_current_ai_name(self) -> str:
        return AI_TYPES[self.white_ai_idx] if self.board.turn == chess.WHITE else AI_TYPES[self.black_ai_idx]

    def start_ai_search(self) -> None:
        if self.game_over or self.ai_thinking:
            return
        with self.result_lock:
            self.worker_id += 1
            wid = self.worker_id
            cancel_ev = self.cancel_event
            self.ai_thinking = True
            self.pending_move = None
            self.pending_worker_id = -1

        board_copy = self.board.copy(stack=True)
        ai_name = self.get_current_ai_name()

        def worker() -> None:
            move = choose_ai_move(board_copy, ai_name, cancel_ev)
            with self.result_lock:
                if wid == self.worker_id and not cancel_ev.is_set():
                    self.pending_move = move
                    self.pending_worker_id = wid
                    self.ai_thinking = False

        threading.Thread(target=worker, daemon=True).start()

    def check_game_end(self) -> None:
        if self.board.is_checkmate():
            self.game_over = True
            if self.board.turn == chess.WHITE:
                self.game_result = "0-1"
                self.status_message = "Chiếu hết! Đen thắng"
            else:
                self.game_result = "1-0"
                self.status_message = "Chiếu hết! Trắng thắng"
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
        else:
            side = "Trắng" if self.board.turn == chess.WHITE else "Đen"
            self.status_message = f"Chiếu tướng! {side} đi" if self.board.is_check() else f"{side} đến lượt"

    def apply_move(self, move: chess.Move) -> None:
        if move not in self.board.legal_moves:
            return
        san = self.board.san(move)  # Phải gọi TRƯỚC board.push(move)
        self.board.push(move)
        self.move_history_san.append(san)
        self.last_move = move
        self.last_move_time = time.monotonic()
        self.history_scroll = 0  # Tự cuộn về nước mới nhất
        self.eval_cp = evaluate_board(self.board)
        self.check_game_end()
        if self.step_requested:
            self.step_requested = False

    def save_pgn(self) -> None:
        if not self.board.move_stack:
            self.show_toast("Chưa có nước đi nào để lưu!")
            return
        game = chess.pgn.Game.from_board(self.board)
        now = datetime.now()
        game.headers["Event"] = "AI Chess Arena"
        game.headers["Date"] = now.strftime("%Y.%m.%d")
        game.headers["White"] = f"AI ({AI_TYPES[self.white_ai_idx]})"
        game.headers["Black"] = f"AI ({AI_TYPES[self.black_ai_idx]})"
        game.headers["Result"] = self.game_result

        filename = f"chess_ai_{now.strftime('%Y%m%d_%H%M%S')}.pgn"
        with open(filename, "w", encoding="utf-8") as f:
            print(game, file=f, end="\n\n")
        self.show_toast(f"Đã lưu: {filename}", duration=3.0)

    def handle_click(self, pos: tuple[int, int]) -> None:
        if self.btn_white_ai.collidepoint(pos):
            self.white_ai_idx = (self.white_ai_idx + 1) % len(AI_TYPES)
            if self.board.turn == chess.WHITE and self.ai_thinking:
                self._cancel_active_worker()
        elif self.btn_black_ai.collidepoint(pos):
            self.black_ai_idx = (self.black_ai_idx + 1) % len(AI_TYPES)
            if self.board.turn == chess.BLACK and self.ai_thinking:
                self._cancel_active_worker()
        elif self.btn_pause.collidepoint(pos):
            self.paused = not self.paused
            self.step_requested = False
        elif self.btn_step.collidepoint(pos):
            if not self.game_over:
                self.paused = True
                self.step_requested = True
        elif self.btn_reset.collidepoint(pos):
            self.reset_game()
        elif self.btn_speed.collidepoint(pos):
            self.speed_idx = (self.speed_idx + 1) % len(SPEED_OPTIONS)
        elif self.btn_flip.collidepoint(pos):
            self.flipped = not self.flipped
        elif self.btn_pgn.collidepoint(pos):
            self.save_pgn()

    def handle_keydown(self, key: int) -> None:
        if key == pygame.K_SPACE:
            self.paused = not self.paused
            self.step_requested = False
        elif key == pygame.K_r:
            self.reset_game()
        elif key == pygame.K_s:
            if not self.game_over:
                self.paused = True
                self.step_requested = True
        elif key == pygame.K_f:
            self.flipped = not self.flipped
        elif key == pygame.K_p:
            self.save_pgn()

    def update(self) -> None:
        if self.game_over:
            return

        # Nhận kết quả từ luồng AI khi hoàn tất
        move_to_apply = None
        with self.result_lock:
            if self.pending_move is not None and self.pending_worker_id == self.worker_id:
                move_to_apply = self.pending_move
                self.pending_move = None
                self.pending_worker_id = -1

        _, delay = SPEED_OPTIONS[self.speed_idx]
        elapsed = time.monotonic() - self.last_move_time

        if move_to_apply is not None:
            if self.step_requested:
                self.apply_move(move_to_apply)
            elif not self.paused and elapsed >= delay:
                self.apply_move(move_to_apply)
            else:
                # Chưa đủ thời gian trễ hoặc đang tạm dừng -> giữ lại nước đi đã tính
                with self.result_lock:
                    self.pending_move = move_to_apply
                    self.pending_worker_id = self.worker_id
            return

        # Khởi động AI suy nghĩ trước để đúng nhịp delay là đi ngay
        if (not self.paused or self.step_requested) and not self.ai_thinking:
            self.start_ai_search()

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

    def draw_board(self) -> None:
        # Khung viền ngoài bàn cờ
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

                pygame.draw.rect(self.screen, color, (x, y, SQUARE_SIZE, SQUARE_SIZE))

                if sq == checked_king_sq:
                    overlay = pygame.Surface((SQUARE_SIZE, SQUARE_SIZE), pygame.SRCALPHA)
                    overlay.fill((*CHECK_COLOR, 165))
                    self.screen.blit(overlay, (x, y))

        # Vẽ tọa độ hàng (1-8) và cột (a-h)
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

        # Vẽ toàn bộ quân cờ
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

    def draw_eval_bar(self) -> None:
        bar_rect = pygame.Rect(EVAL_X, BOARD_Y, EVAL_W, BOARD_SIZE)
        pygame.draw.rect(self.screen, (42, 44, 48), bar_rect, border_radius=4)

        # Ánh xạ điểm thế cờ sang tỷ lệ phần trăm Trắng (0 -> 1)
        if self.eval_cp >= CHECKMATE_SCORE - 500:
            white_ratio = 1.0
        elif self.eval_cp <= -(CHECKMATE_SCORE - 500):
            white_ratio = 0.0
        else:
            white_ratio = 0.5 + 0.5 * math.tanh(self.eval_cp / 450.0)

        white_h = int(BOARD_SIZE * white_ratio)
        if not self.flipped:
            # Trắng ở dưới, Đen ở trên
            white_rect = pygame.Rect(EVAL_X, BOARD_Y + BOARD_SIZE - white_h, EVAL_W, white_h)
        else:
            # Đảo ngược cùng bàn cờ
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

    def get_captured_summary(self) -> tuple[str, str, int]:
        def missing_str(color: chess.Color) -> str:
            parts = []
            for ptype in (chess.QUEEN, chess.ROOK, chess.BISHOP, chess.KNIGHT, chess.PAWN):
                cur = len(self.board.pieces(ptype, color))
                missing = max(0, START_COUNTS[ptype] - cur)
                if missing > 0:
                    sym = PIECE_GLYPHS[ptype] if self.chess_font_small else PIECE_LETTERS[ptype]
                    parts.append(sym * missing)
            return "".join(parts)

        mat_w = sum(len(self.board.pieces(pt, chess.WHITE)) * (PIECE_VALUES[pt] // 100) for pt in START_COUNTS)
        mat_b = sum(len(self.board.pieces(pt, chess.BLACK)) * (PIECE_VALUES[pt] // 100) for pt in START_COUNTS)
        return missing_str(chess.BLACK), missing_str(chess.WHITE), mat_w - mat_b

    def draw_side_panel(self, mouse_pos: tuple[int, int]) -> None:
        # Tiêu đề
        title = self.font_title.render("AI Chess Arena", True, TEXT_MAIN)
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
        elif self.paused and not self.step_requested:
            display_status = f"Tạm dừng · {self.status_message}"
            status_color = TEXT_MUTED
        elif self.ai_thinking:
            display_status = f"{self.get_current_ai_name()} đang tính..."
            status_color = (145, 205, 245)
        elif self.board.is_check():
            status_color = (245, 110, 110)
        else:
            status_color = TEXT_MAIN

        st_surf = self.font_ui_bold.render(display_status, True, status_color)
        self.screen.blit(st_surf, st_surf.get_rect(center=status_rect.center))

        # Chọn AI cho từng bên (click để đổi)
        self.draw_button(
            self.btn_white_ai,
            f"Trắng (AI 1):  {AI_TYPES[self.white_ai_idx]}",
            mouse_pos,
            accent=(not self.game_over and self.board.turn == chess.WHITE),
        )
        self.draw_button(
            self.btn_black_ai,
            f"Đen (AI 2):  {AI_TYPES[self.black_ai_idx]}",
            mouse_pos,
            accent=(not self.game_over and self.board.turn == chess.BLACK),
        )

        # Thẻ quân đã ăn & chênh lệch điểm vật chất
        cap_rect = pygame.Rect(PANEL_X, 220, PANEL_W, 48)
        pygame.draw.rect(self.screen, PANEL_CARD, cap_rect, border_radius=8)
        pygame.draw.rect(self.screen, PANEL_BORDER, cap_rect, width=1, border_radius=8)
        w_captured, b_captured, diff = self.get_captured_summary()
        cap_font = self.chess_font_small if self.chess_font_small else self.font_small

        w_adv = f" (+{diff})" if diff > 0 else ""
        b_adv = f" (+{-diff})" if diff < 0 else ""

        w_lbl = self.font_small.render(f"Trắng ăn:{w_adv}", True, TEXT_MUTED)
        b_lbl = self.font_small.render(f"Đen ăn:{b_adv}", True, TEXT_MUTED)
        self.screen.blit(w_lbl, (PANEL_X + 10, 225))
        self.screen.blit(b_lbl, (PANEL_X + 10, 246))

        w_icons = cap_font.render(w_captured or "-", True, TEXT_MAIN)
        b_icons = cap_font.render(b_captured or "-", True, TEXT_MAIN)
        self.screen.blit(w_icons, (PANEL_X + 108, 222 if self.chess_font_small else 225))
        self.screen.blit(b_icons, (PANEL_X + 108, 243 if self.chess_font_small else 246))

        # Các nút điều khiển
        pause_text = "Tiếp tục" if self.paused else "Tạm dừng"
        self.draw_button(self.btn_pause, pause_text, mouse_pos)
        self.draw_button(self.btn_step, "Đi 1 bước", mouse_pos)
        self.draw_button(self.btn_reset, "Ván mới", mouse_pos, warn=True)
        self.draw_button(self.btn_speed, f"Tốc độ: {SPEED_OPTIONS[self.speed_idx][0]}", mouse_pos)
        self.draw_button(self.btn_flip, "Lật bàn cờ", mouse_pos)
        self.draw_button(self.btn_pgn, "Lưu PGN", mouse_pos)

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
        hint_text = (
            self.toast_text
            if time.monotonic() < self.toast_until
            else "Space: Chạy/Dừng  |  S: 1 bước  |  R: Ván mới  |  F: Lật bàn  |  P: Lưu PGN  |  Click ô AI để đổi cấp độ"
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
            pygame.display.flip()

        self._cancel_active_worker()
        pygame.quit()


if __name__ == "__main__":
    ChessArenaApp().run()

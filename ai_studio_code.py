import tkinter as tk
from tkinter import messagebox
import random
import json
import re
import threading
import urllib.request
import urllib.parse
from dataclasses import dataclass
from typing import List, Tuple, Dict, Optional, Set


# ==========================================
# 1. DATA MODELS & UNLIMITED QUESTION ENGINE
# ==========================================

@dataclass(frozen=True)
class Question:
    field: str
    prompt: str
    answer: str       # Uppercase A-Z, 3..10 letters
    difficulty: int   # 1 = Easy, 2 = Medium, 3 = Hard


FIELD_SEEDS: Dict[str, List[str]] = {
    "Computer Science": ["programming", "computer", "algorithm", "software", "cybersecurity", "database", "networking"],
    "Space": ["astronomy", "planet", "galaxy", "spacecraft", "telescope", "cosmos", "astrophysics"],
    "Geography": ["geography", "ocean", "mountain", "continent", "climate", "river", "island"],
    "Biology": ["biology", "genetics", "anatomy", "ecology", "evolution", "microbiology", "botany"],
    "Physics": ["physics", "quantum", "thermodynamics", "electromagnetism", "optics", "mechanics", "nuclear"],
    "History": ["history", "ancient", "civilization", "medieval", "archaeology", "empire", "mythology"],
}

OFFLINE_BACKUP: List[Question] = [
    Question("Computer Science", "Programming language named after a comedy group", "PYTHON", 1),
    Question("Computer Science", "Step-by-step procedure to solve a problem", "ALGORITHM", 2),
    Question("Computer Science", "Data structure following LIFO order", "STACK", 1),
    Question("Computer Science", "Data structure following FIFO order", "QUEUE", 1),
    Question("Computer Science", "Set of possible values for a CSP variable", "DOMAIN", 2),
    Question("Computer Science", "Connected graph with no cycles", "TREE", 1),
    Question("Space", "The Red Planet", "MARS", 1),
    Question("Space", "Planet famous for its prominent rings", "SATURN", 1),
    Question("Space", "Largest planet in our solar system", "JUPITER", 2),
    Question("Space", "Icy body with a glowing tail", "COMET", 2),
    Question("Space", "Giant cloud of dust and gas in space", "NEBULA", 2),
    Question("Space", "Explosion of a massive star", "SUPERNOVA", 3),
    Question("Geography", "Longest river in Africa", "NILE", 1),
    Question("Geography", "Largest ocean on Earth", "PACIFIC", 1),
    Question("Geography", "Largest hot desert in the world", "SAHARA", 2),
    Question("Geography", "Highest mountain peak on Earth", "EVEREST", 1),
    Question("Geography", "Imaginary line at 0 degrees latitude", "EQUATOR", 2),
    Question("Geography", "Continent with no permanent residents", "ANTARCTICA", 3),
    Question("Biology", "Molecule carrying genetic instructions", "DNA", 1),
    Question("Biology", "Basic structural unit of life", "CELL", 1),
    Question("Biology", "Protein that speeds up biochemical reactions", "ENZYME", 2),
    Question("Biology", "Electrically excitable nerve cell", "NEURON", 2),
    Question("Biology", "Movement of water across a membrane", "OSMOSIS", 3),
    Question("Biology", "Preserved remains of ancient life", "FOSSIL", 2),
    Question("Physics", "Center of an atom", "NUCLEUS", 2),
    Question("Physics", "Negatively charged subatomic particle", "ELECTRON", 2),
    Question("Physics", "Elementary particle of light", "PHOTON", 2),
    Question("Physics", "SI unit of force", "NEWTON", 1),
    Question("Physics", "Resistance of an object to motion change", "INERTIA", 2),
    Question("Physics", "State of matter with ionized gas", "PLASMA", 2),
    Question("History", "Ancient city fought over with a wooden horse", "TROY", 1),
    Question("History", "Ruler of ancient Egypt", "PHARAOH", 1),
    Question("History", "Warrior sailors of Scandinavia", "VIKING", 1),
    Question("History", "Noble Japanese sword warrior", "SAMURAI", 1),
    Question("History", "Roman dictator assassinated in 44 BC", "CAESAR", 2),
    Question("History", "Greek city-state famed for fierce warriors", "SPARTA", 2),
]


class UnlimitedQuestionEngine:
    """Fetches unlimited 1-word topic questions from Datamuse API with offline fallback."""

    def __init__(self):
        self.live_bank: List[Question] = list(OFFLINE_BACKUP)
        self.seen_words: Set[str] = {q.answer for q in OFFLINE_BACKUP}
        self.seed_cursor: Dict[str, int] = {}
        self.is_online: bool = True

    def _clean_definition(self, raw_def: str, word: str) -> Optional[str]:
        text = re.sub(r"^[a-z]+\t", "", raw_def, flags=re.IGNORECASE).strip()
        lower = text.lower()
        bad_markers = (
            "plural of",
            "past tense of",
            "present participle",
            "alternative spelling",
            "archaic form",
        )
        if any(m in lower for m in bad_markers) or len(text) < 12:
            return None

        text = re.sub(rf"\b{re.escape(word)}\b", "____", text, flags=re.IGNORECASE)
        text = text[0].upper() + text[1:]
        if len(text) > 105:
            text = text[:102].rsplit(" ", 1)[0] + "..."
        return text

    def fetch_batch(self, field: str) -> int:
        seeds = FIELD_SEEDS.get(field, [field.lower()])
        idx = self.seed_cursor.get(field, 0)
        seed = seeds[idx % len(seeds)]
        use_ml = idx >= len(seeds)
        self.seed_cursor[field] = idx + 1

        param = f"ml={urllib.parse.quote(seed)}" if use_ml else f"topics={urllib.parse.quote(seed)}"
        url = f"https://api.datamuse.com/words?{param}&md=d&max=100"

        try:
            req = urllib.request.Request(url, headers={"User-Agent": "CSPWordConnect/1.0"})
            with urllib.request.urlopen(req, timeout=3.5) as resp:
                data = json.loads(resp.read().decode("utf-8"))

            added = 0
            for item in data:
                w = (item.get("word") or "").lower()
                if not re.fullmatch(r"[a-z]{3,10}", w):
                    continue
                upper = w.upper()
                if upper in self.seen_words:
                    continue
                defs = item.get("defs") or []
                if not defs:
                    continue

                clue = self._clean_definition(defs[0], w)
                if not clue:
                    continue

                diff = 1 if len(upper) <= 4 else (2 if len(upper) <= 6 else 3)
                self.live_bank.append(Question(field=field, prompt=clue, answer=upper, difficulty=diff))
                self.seen_words.add(upper)
                added += 1

            self.is_online = True
            return added
        except Exception:
            self.is_online = False
            return 0

    def ensure_questions(self, fields: List[str], needed_per_field: int, max_len: int, used_prompts: Set[str]):
        for field in fields:
            unused = [
                q for q in self.live_bank
                if q.field == field and len(q.answer) <= max_len and q.prompt not in used_prompts
            ]
            if len(unused) < needed_per_field:
                self.fetch_batch(field)


# ==========================================
# 2. CSP AI AGENT (MRV + FORWARD CHECKING)
# ==========================================

@dataclass
class WordPlacement:
    word: str
    cells: List[Tuple[int, int]]
    direction: Tuple[int, int]


class CSPAgent:
    def __init__(self, grid_size: int, allowed_dirs: List[Tuple[int, int]]):
        self.grid_size = grid_size
        self.allowed_dirs = allowed_dirs
        self.backtracks = 0
        self.intersections = 0

    def get_domain(self, word: str) -> List[Tuple[int, int, int, int]]:
        domain = []
        length = len(word)
        for r in range(self.grid_size):
            for c in range(self.grid_size):
                for dr, dc in self.allowed_dirs:
                    end_r = r + (length - 1) * dr
                    end_c = c + (length - 1) * dc
                    if 0 <= end_r < self.grid_size and 0 <= end_c < self.grid_size:
                        domain.append((r, c, dr, dc))
        random.shuffle(domain)
        return domain

    def is_consistent(
        self,
        word: str,
        placement: Tuple[int, int, int, int],
        board: Dict[Tuple[int, int], str],
    ) -> Tuple[bool, int]:
        r, c, dr, dc = placement
        overlap_count = 0
        for i, ch in enumerate(word):
            cell = (r + i * dr, c + i * dc)
            if cell in board:
                if board[cell] != ch:
                    return False, 0
                overlap_count += 1
        return True, overlap_count

    def forward_check(
        self,
        remaining_words: List[str],
        domains: Dict[str, List[Tuple[int, int, int, int]]],
        board: Dict[Tuple[int, int], str],
    ) -> bool:
        for w in remaining_words:
            if not any(self.is_consistent(w, val, board)[0] for val in domains[w]):
                return False
        return True

    def solve(self, words: List[str]) -> Optional[Dict[str, WordPlacement]]:
        ordered_words = sorted(words, key=len, reverse=True)
        domains = {w: self.get_domain(w) for w in ordered_words}
        board: Dict[Tuple[int, int], str] = {}
        assignment: Dict[str, WordPlacement] = {}
        self.backtracks = 0
        self.intersections = 0
        return assignment if self._backtrack(0, ordered_words, domains, board, assignment) else None

    def _backtrack(
        self,
        idx: int,
        words: List[str],
        domains: Dict[str, List[Tuple[int, int, int, int]]],
        board: Dict[Tuple[int, int], str],
        assignment: Dict[str, WordPlacement],
    ) -> bool:
        if idx == len(words):
            return True

        word = words[idx]
        candidates = []
        for val in domains[word]:
            ok, overlaps = self.is_consistent(word, val, board)
            if ok:
                candidates.append((overlaps, val))
        candidates.sort(key=lambda x: x[0], reverse=True)

        for overlaps, (r, c, dr, dc) in candidates:
            cells = [(r + i * dr, c + i * dc) for i in range(len(word))]
            added_cells = []
            for i, cell in enumerate(cells):
                if cell not in board:
                    board[cell] = word[i]
                    added_cells.append(cell)

            assignment[word] = WordPlacement(word=word, cells=cells, direction=(dr, dc))
            self.intersections += overlaps

            if self.forward_check(words[idx + 1:], domains, board):
                if self._backtrack(idx + 1, words, domains, board, assignment):
                    return True

            self.intersections -= overlaps
            del assignment[word]
            for cell in added_cells:
                del board[cell]
            self.backtracks += 1

        return False

    def build_full_grid(self, assignment: Dict[str, WordPlacement]) -> List[List[str]]:
        grid = [["" for _ in range(self.grid_size)] for _ in range(self.grid_size)]
        for placement in assignment.values():
            for i, (r, c) in enumerate(placement.cells):
                grid[r][c] = placement.word[i]

        alphabet = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
        for r in range(self.grid_size):
            for c in range(self.grid_size):
                if not grid[r][c]:
                    grid[r][c] = random.choice(alphabet)
        return grid


# ==========================================
# 3. GAME APPLICATION (TKINTER UI)
# ==========================================

class WordConnectGame:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("CSP AI Word-Connect Quest (Unlimited)")
        self.root.geometry("1000x700")
        self.root.configure(bg="#121826")
        self.root.resizable(False, False)

        self.engine = UnlimitedQuestionEngine()
        self.available_fields = list(FIELD_SEEDS.keys())

        # Player State
        self.selected_fields: List[str] = []
        self.level = 1
        self.diamonds = 15
        self.free_hints = 2
        self.hits_left = 5
        self.max_hits = 5
        self.streak = 0
        self.is_loading = False

        # Level State
        self.grid_size = 6
        self.grid_letters: List[List[str]] = []
        self.level_questions: List[Question] = []
        self.placements: Dict[str, WordPlacement] = {}
        self.solved_words: Set[str] = set()
        self.locked_cells: Dict[Tuple[int, int], str] = {}
        self.hinted_cells: Set[Tuple[int, int]] = set()
        self.used_prompts: Set[str] = set()
        self.csp_stats_text = ""

        # Grid Interaction State
        self.selected_path: List[Tuple[int, int]] = []
        self.is_dragging = False
        self.cell_size = 60
        self.cell_items: Dict[Tuple[int, int], Tuple[int, int]] = {}

        self.show_field_selection()

    def clear_root(self):
        for widget in self.root.winfo_children():
            widget.destroy()

    # ------------------------------------------
    # SCREEN 1: FIELD SELECTION + CUSTOM TOPIC
    # ------------------------------------------
    def show_field_selection(self):
        self.clear_root()
        container = tk.Frame(self.root, bg="#121826")
        container.pack(expand=True, fill="both", padx=40, pady=25)

        tk.Label(
            container,
            text="CSP AI Word-Connect Quest ∞",
            font=("Segoe UI", 26, "bold"),
            fg="#38BDF8",
            bg="#121826",
        ).pack(pady=(5, 5))

        tk.Label(
            container,
            text="Pick fields or add ANY custom topic! Powered by an Unlimited Question Engine\n"
                 "and a Constraint Satisfaction (CSP) AI Agent.",
            font=("Segoe UI", 12),
            fg="#CBD5E1",
            bg="#121826",
            justify="center",
        ).pack(pady=(0, 18))

        self.fields_card = tk.Frame(container, bg="#1E293B", padx=28, pady=20)
        self.fields_card.pack(pady=8)

        tk.Label(
            self.fields_card,
            text="Choose Knowledge Fields (∞ Unlimited):",
            font=("Segoe UI", 13, "bold"),
            fg="#F8FAFC",
            bg="#1E293B",
        ).pack(anchor="w", pady=(0, 10))

        self.checkbox_container = tk.Frame(self.fields_card, bg="#1E293B")
        self.checkbox_container.pack(fill="x")

        self.field_vars: Dict[str, tk.BooleanVar] = {}
        self.render_field_checkboxes({"Computer Science", "Space"})

        # Custom Topic Row
        custom_row = tk.Frame(self.fields_card, bg="#1E293B")
        custom_row.pack(fill="x", pady=(14, 2))

        self.custom_entry = tk.Entry(
            custom_row,
            font=("Segoe UI", 11),
            bg="#0F172A",
            fg="#F8FAFC",
            insertbackground="#38BDF8",
            relief="flat",
            width=26,
        )
        self.custom_entry.pack(side="left", ipady=6, padx=(0, 8))
        self.custom_entry.insert(0, "e.g., Music, Sports, Medicine")
        self.custom_entry.bind("<FocusIn>", lambda e: self._clear_placeholder())

        tk.Button(
            custom_row,
            text="+ Add Topic",
            command=self.add_custom_field,
            font=("Segoe UI", 10, "bold"),
            bg="#475569",
            fg="#FFFFFF",
            relief="flat",
            padx=12,
            pady=6,
            cursor="hand2",
        ).pack(side="left")

        tk.Label(
            container,
            text="🌐 Unlimited Questions: Fetches fresh words & clues per topic online (with offline backup).\n"
                 "💎 Rewards & Hints: Earn Diamonds, unlock AI Hints, and guard your 5 Hits.",
            font=("Segoe UI", 11),
            fg="#94A3B8",
            bg="#121826",
            justify="center",
        ).pack(pady=16)

        tk.Button(
            container,
            text="Start Adventure  ▶",
            command=self.start_game,
            font=("Segoe UI", 14, "bold"),
            bg="#0EA5E9",
            fg="#FFFFFF",
            activebackground="#0284C7",
            relief="flat",
            padx=30,
            pady=12,
            cursor="hand2",
        ).pack(pady=6)

    def _clear_placeholder(self):
        if self.custom_entry.get().startswith("e.g.,"):
            self.custom_entry.delete(0, tk.END)

    def render_field_checkboxes(self, checked_names: Set[str]):
        for w in self.checkbox_container.winfo_children():
            w.destroy()

        self.field_vars.clear()
        for idx, field in enumerate(self.available_fields):
            var = tk.BooleanVar(value=(field in checked_names))
            self.field_vars[field] = var
            cb = tk.Checkbutton(
                self.checkbox_container,
                text=f" {field} (∞)",
                variable=var,
                font=("Segoe UI", 11),
                fg="#E2E8F0",
                bg="#1E293B",
                selectcolor="#0F172A",
                activebackground="#1E293B",
                activeforeground="#38BDF8",
                cursor="hand2",
            )
            cb.grid(row=idx // 2, column=idx % 2, sticky="w", padx=10, pady=4)

    def add_custom_field(self):
        raw = self.custom_entry.get().strip()
        if not raw or raw.startswith("e.g.,"):
            return
        formatted = raw.title()
        checked = {f for f, v in self.field_vars.items() if v.get()}
        if formatted not in self.available_fields:
            self.available_fields.append(formatted)
            FIELD_SEEDS[formatted] = [raw.lower()]
        checked.add(formatted)
        self.render_field_checkboxes(checked)
        self.custom_entry.delete(0, tk.END)

    def start_game(self):
        chosen = [f for f, v in self.field_vars.items() if v.get()]
        if not chosen:
            messagebox.showwarning("Select Fields", "Please select at least one field!")
            return
        self.selected_fields = chosen
        self.level = 1
        self.diamonds = 15
        self.free_hints = 2
        self.streak = 0
        self.used_prompts.clear()
        self.load_level()

    # ------------------------------------------
    # ASYNC LEVEL LOADING + CSP GENERATION
    # ------------------------------------------
    def get_level_config(self, level: int):
        grid_size = min(10, 5 + level)
        num_words = min(7, 2 + level)
        max_diff = 1 if level == 1 else (2 if level <= 3 else 3)

        if level == 1:
            dirs, dir_desc = [(0, 1), (1, 0)], "Right, Down"
        elif level == 2:
            dirs, dir_desc = [(0, 1), (1, 0), (1, 1)], "Right, Down, Diagonal"
        elif level == 3:
            dirs, dir_desc = [(0, 1), (1, 0), (1, 1), (0, -1), (-1, 0)], "4-Way + Diagonal"
        else:
            dirs = [(0, 1), (1, 0), (0, -1), (-1, 0), (1, 1), (1, -1), (-1, 1), (-1, -1)]
            dir_desc = "All 8 Directions"

        return grid_size, num_words, max_diff, dirs, dir_desc

    def pick_questions(self, num_words: int, max_diff: int, max_len: int) -> List[Question]:
        pool = [
            q for q in self.engine.live_bank
            if q.field in self.selected_fields
            and q.difficulty <= max_diff
            and len(q.answer) <= max_len
            and q.prompt not in self.used_prompts
        ]
        if len(pool) < num_words:
            pool = [
                q for q in self.engine.live_bank
                if q.field in self.selected_fields
                and len(q.answer) <= max_len
                and q.prompt not in self.used_prompts
            ]
        if len(pool) < num_words:
            pool = [q for q in self.engine.live_bank if len(q.answer) <= max_len]

        random.shuffle(pool)
        chosen = []
        seen_answers = set()
        for q in pool:
            if q.answer not in seen_answers:
                chosen.append(q)
                seen_answers.add(q.answer)
                self.used_prompts.add(q.prompt)
            if len(chosen) == num_words:
                break
        return chosen

    def load_level(self):
        if self.is_loading:
            return
        self.is_loading = True
        self.show_loading_overlay()

        grid_size, num_words, max_diff, dirs, dir_desc = self.get_level_config(self.level)

        def worker():
            self.engine.ensure_questions(self.selected_fields, num_words + 3, grid_size, self.used_prompts)
            self.root.after(0, lambda: self._finish_load_level(grid_size, num_words, max_diff, dirs, dir_desc))

        threading.Thread(target=worker, daemon=True).start()

    def show_loading_overlay(self):
        self.clear_root()
        frame = tk.Frame(self.root, bg="#121826")
        frame.pack(expand=True, fill="both")
        tk.Label(
            frame,
            text=f"🤖 Level {self.level}\n\nFetching unlimited questions & solving CSP grid...",
            font=("Segoe UI", 16, "bold"),
            fg="#38BDF8",
            bg="#121826",
            justify="center",
        ).pack(expand=True)

    def _finish_load_level(self, grid_size, num_words, max_diff, dirs, dir_desc):
        self.is_loading = False
        questions = self.pick_questions(num_words, max_diff, grid_size)
        words = [q.answer for q in questions]

        assignment = None
        agent = None
        while assignment is None:
            agent = CSPAgent(grid_size, dirs)
            assignment = agent.solve(words)
            if assignment is None:
                grid_size += 1

        self.grid_size = grid_size
        self.level_questions = questions
        self.placements = assignment
        self.grid_letters = agent.build_full_grid(assignment)

        self.solved_words.clear()
        self.locked_cells.clear()
        self.hinted_cells.clear()
        self.selected_path.clear()
        self.hits_left = self.max_hits

        mode = "🌐 Live Unlimited" if self.engine.is_online else "📦 Offline Backup"
        self.csp_stats_text = (
            f"{mode} | CSP Vars: {len(words)} | Grid: {grid_size}x{grid_size} | "
            f"Intersections: {agent.intersections} | Backtracks: {agent.backtracks} | {dir_desc}"
        )
        self.build_game_screen()

    # ------------------------------------------
    # SCREEN 2: MAIN GAMEPLAY UI
    # ------------------------------------------
    def build_game_screen(self):
        self.clear_root()

        top_bar = tk.Frame(self.root, bg="#1E293B", height=64)
        top_bar.pack(fill="x", padx=15, pady=(12, 8))
        top_bar.pack_propagate(False)

        tk.Label(
            top_bar,
            text=f"LEVEL {self.level}",
            font=("Segoe UI", 15, "bold"),
            fg="#38BDF8",
            bg="#1E293B",
        ).pack(side="left", padx=18)

        self.diamonds_lbl = tk.Label(
            top_bar,
            text=f"💎 {self.diamonds}",
            font=("Segoe UI", 14, "bold"),
            fg="#FACC15",
            bg="#1E293B",
        )
        self.diamonds_lbl.pack(side="left", padx=18)

        self.hits_lbl = tk.Label(
            top_bar,
            text=self.format_hits(),
            font=("Segoe UI", 13, "bold"),
            fg="#F87171",
            bg="#1E293B",
        )
        self.hits_lbl.pack(side="left", padx=18)

        self.streak_lbl = tk.Label(
            top_bar,
            text=f"🔥 Streak: {self.streak}",
            font=("Segoe UI", 12, "bold"),
            fg="#FB923C",
            bg="#1E293B",
        )
        self.streak_lbl.pack(side="left", padx=15)

        tk.Button(
            top_bar,
            text="Change Fields",
            command=self.show_field_selection,
            font=("Segoe UI", 10, "bold"),
            bg="#334155",
            fg="#E2E8F0",
            relief="flat",
            padx=12,
            pady=6,
            cursor="hand2",
        ).pack(side="right", padx=15)

        tk.Label(
            self.root,
            text=self.csp_stats_text,
            font=("Consolas", 10),
            fg="#94A3B8",
            bg="#121826",
        ).pack(anchor="w", padx=20)

        body = tk.Frame(self.root, bg="#121826")
        body.pack(fill="both", expand=True, padx=15, pady=8)

        left_panel = tk.Frame(body, bg="#121826")
        left_panel.pack(side="left", padx=(5, 15), pady=5)

        canvas_px = 460
        self.cell_size = canvas_px // self.grid_size
        actual_px = self.cell_size * self.grid_size

        self.canvas = tk.Canvas(
            left_panel,
            width=actual_px,
            height=actual_px,
            bg="#0F172A",
            highlightthickness=2,
            highlightbackground="#334155",
        )
        self.canvas.pack()

        self.canvas.bind("<ButtonPress-1>", self.on_press)
        self.canvas.bind("<B1-Motion>", self.on_drag)
        self.canvas.bind("<ButtonRelease-1>", self.on_release)

        word_bar = tk.Frame(left_panel, bg="#121826")
        word_bar.pack(fill="x", pady=10)

        self.formed_word_lbl = tk.Label(
            word_bar,
            text="Connect letters...",
            font=("Segoe UI", 14, "bold"),
            fg="#E2E8F0",
            bg="#1E293B",
            width=22,
            pady=6,
        )
        self.formed_word_lbl.pack(side="left", padx=(0, 8))

        tk.Button(
            word_bar,
            text="Check",
            command=self.submit_selection,
            font=("Segoe UI", 11, "bold"),
            bg="#22C55E",
            fg="#FFFFFF",
            relief="flat",
            padx=12,
            pady=6,
            cursor="hand2",
        ).pack(side="left", padx=4)

        tk.Button(
            word_bar,
            text="Clear",
            command=self.clear_selection,
            font=("Segoe UI", 11, "bold"),
            bg="#475569",
            fg="#FFFFFF",
            relief="flat",
            padx=10,
            pady=6,
            cursor="hand2",
        ).pack(side="left", padx=4)

        right_panel = tk.Frame(body, bg="#1E293B", padx=18, pady=15)
        right_panel.pack(side="right", fill="both", expand=True, pady=5)

        tk.Label(
            right_panel,
            text=f"Questions ({', '.join(self.selected_fields)})",
            font=("Segoe UI", 13, "bold"),
            fg="#38BDF8",
            bg="#1E293B",
            wraplength=430,
            justify="left",
        ).pack(anchor="w", pady=(0, 10))

        self.questions_frame = tk.Frame(right_panel, bg="#1E293B")
        self.questions_frame.pack(fill="both", expand=True)
        self.render_questions()

        self.feedback_lbl = tk.Label(
            right_panel,
            text="Drag across adjacent letters (or click cells + Check).",
            font=("Segoe UI", 10, "italic"),
            fg="#CBD5E1",
            bg="#1E293B",
            wraplength=430,
            justify="left",
        )
        self.feedback_lbl.pack(anchor="w", pady=(8, 10))

        self.hint_btn = tk.Button(
            right_panel,
            text=self.get_hint_btn_text(),
            command=self.use_csp_hint,
            font=("Segoe UI", 12, "bold"),
            bg="#8B5CF6",
            fg="#FFFFFF",
            activebackground="#7C3AED",
            relief="flat",
            pady=10,
            cursor="hand2",
        )
        self.hint_btn.pack(fill="x")

        self.draw_grid()

    def format_hits(self) -> str:
        return "Hits: " + "❤️" * self.hits_left + "🖤" * (self.max_hits - self.hits_left)

    def get_hint_btn_text(self) -> str:
        if self.free_hints > 0:
            return f"🤖 CSP AI Hint (Free: {self.free_hints} left)"
        return "🤖 CSP AI Hint (-5 💎)"

    def render_questions(self):
        for w in self.questions_frame.winfo_children():
            w.destroy()

        for idx, q in enumerate(self.level_questions, start=1):
            solved = q.answer in self.solved_words
            color = "#4ADE80" if solved else "#F1F5F9"
            tag = f"  [{q.answer}]" if solved else f"  ({len(q.answer)} letters)"
            prefix = "✔" if solved else f"{idx}."

            tk.Label(
                self.questions_frame,
                text=f"{prefix} [{q.field}] {q.prompt}{tag}",
                font=("Segoe UI", 10, "bold" if solved else "normal"),
                fg=color,
                bg="#0F172A" if solved else "#1E293B",
                wraplength=420,
                justify="left",
                anchor="w",
                padx=8,
                pady=5,
            ).pack(fill="x", pady=3)

    # ------------------------------------------
    # CANVAS DRAWING & GRID INTERACTION
    # ------------------------------------------
    def draw_grid(self):
        self.canvas.delete("all")
        self.cell_items.clear()
        cs = self.cell_size

        for r in range(self.grid_size):
            for c in range(self.grid_size):
                x1, y1 = c * cs + 3, r * cs + 3
                x2, y2 = (c + 1) * cs - 3, (r + 1) * cs - 3
                cell = (r, c)

                fill_color = "#1E293B"
                outline_color = "#334155"

                if cell in self.locked_cells:
                    fill_color = self.locked_cells[cell]
                    outline_color = "#22C55E"
                if cell in self.hinted_cells and cell not in self.locked_cells:
                    fill_color = "#78350F"
                    outline_color = "#F59E0B"
                if cell in self.selected_path:
                    fill_color = "#0284C7"
                    outline_color = "#38BDF8"

                rect = self.canvas.create_rectangle(x1, y1, x2, y2, fill=fill_color, outline=outline_color, width=2)
                txt = self.canvas.create_text(
                    (x1 + x2) / 2,
                    (y1 + y2) / 2,
                    text=self.grid_letters[r][c],
                    font=("Segoe UI", max(12, cs // 3), "bold"),
                    fill="#F8FAFC",
                )
                self.cell_items[cell] = (rect, txt)

        if len(self.selected_path) >= 2:
            points = []
            for r, c in self.selected_path:
                points.extend([c * cs + cs / 2, r * cs + cs / 2])
            self.canvas.create_line(*points, fill="#38BDF8", width=4, capstyle="round", joinstyle="round")
            for cell in self.selected_path:
                self.canvas.tag_raise(self.cell_items[cell][1])

    def event_to_cell(self, event) -> Optional[Tuple[int, int]]:
        c = event.x // self.cell_size
        r = event.y // self.cell_size
        if 0 <= r < self.grid_size and 0 <= c < self.grid_size:
            return (r, c)
        return None

    def is_adjacent(self, a: Tuple[int, int], b: Tuple[int, int]) -> bool:
        return abs(a[0] - b[0]) <= 1 and abs(a[1] - b[1]) <= 1 and a != b

    def add_cell_to_path(self, cell: Tuple[int, int]):
        if cell in self.selected_path:
            if len(self.selected_path) >= 2 and cell == self.selected_path[-2]:
                self.selected_path.pop()
            return
        if not self.selected_path or self.is_adjacent(self.selected_path[-1], cell):
            self.selected_path.append(cell)

    def update_formed_word_label(self):
        word = "".join(self.grid_letters[r][c] for r, c in self.selected_path)
        self.formed_word_lbl.config(text=word if word else "Connect letters...")

    def on_press(self, event):
        cell = self.event_to_cell(event)
        if not cell:
            return
        self.is_dragging = True
        if not self.selected_path:
            self.selected_path = [cell]
        else:
            if self.is_adjacent(self.selected_path[-1], cell) and cell not in self.selected_path:
                self.selected_path.append(cell)
            elif cell != self.selected_path[-1]:
                self.selected_path = [cell]
        self.update_formed_word_label()
        self.draw_grid()

    def on_drag(self, event):
        if not self.is_dragging:
            return
        cell = self.event_to_cell(event)
        if cell:
            self.add_cell_to_path(cell)
            self.update_formed_word_label()
            self.draw_grid()

    def on_release(self, event):
        self.is_dragging = False
        if len(self.selected_path) >= 2:
            word = "".join(self.grid_letters[r][c] for r, c in self.selected_path)
            unsolved = {q.answer for q in self.level_questions if q.answer not in self.solved_words}
            if word in unsolved:
                self.submit_selection()

    def clear_selection(self):
        self.selected_path.clear()
        self.update_formed_word_label()
        self.draw_grid()

    # ------------------------------------------
    # ANSWER CHECKING, REWARDS & HINTS
    # ------------------------------------------
    def submit_selection(self):
        if len(self.selected_path) < 2:
            return

        word = "".join(self.grid_letters[r][c] for r, c in self.selected_path)
        unsolved = {q.answer for q in self.level_questions if q.answer not in self.solved_words}

        if word in unsolved:
            self.solved_words.add(word)
            self.streak += 1
            reward = 5 + self.level * 2 + (2 if self.streak >= 3 else 0)
            self.diamonds += reward

            for cell in self.selected_path:
                self.locked_cells[cell] = "#14532D"

            self.selected_path.clear()
            self.update_formed_word_label()
            self.diamonds_lbl.config(text=f"💎 {self.diamonds}")
            self.streak_lbl.config(text=f"🔥 Streak: {self.streak}")
            self.feedback_lbl.config(text=f"Great! '{word}' solved! +{reward} 💎", fg="#4ADE80")
            self.render_questions()
            self.draw_grid()

            if len(self.solved_words) == len(self.level_questions):
                self.on_level_complete()
        else:
            self.hits_left -= 1
            self.streak = 0
            self.hits_lbl.config(text=self.format_hits())
            self.streak_lbl.config(text=f"🔥 Streak: {self.streak}")
            self.feedback_lbl.config(text=f"'{word}' is not an unsolved answer! -1 Hit ❤️", fg="#F87171")
            self.selected_path.clear()
            self.update_formed_word_label()
            self.draw_grid()

            if self.hits_left <= 0:
                self.on_out_of_hits()

    def use_csp_hint(self):
        unsolved = [q for q in self.level_questions if q.answer not in self.solved_words]
        if not unsolved:
            return

        if self.free_hints > 0:
            self.free_hints -= 1
        elif self.diamonds >= 5:
            self.diamonds -= 5
        else:
            messagebox.showinfo("Not Enough Diamonds", "You need 5 💎 to use an AI Hint!")
            return

        self.diamonds_lbl.config(text=f"💎 {self.diamonds}")
        self.hint_btn.config(text=self.get_hint_btn_text())

        target_q = max(unsolved, key=lambda q: len(q.answer))
        placement = self.placements[target_q.answer]

        revealed = 0
        for cell in placement.cells:
            if cell not in self.hinted_cells:
                self.hinted_cells.add(cell)
                revealed += 1
                if revealed == 2:
                    break

        start_r, start_c = placement.cells[0]
        self.feedback_lbl.config(
            text=f"🤖 CSP Hint: '{target_q.prompt}' starts at Row {start_r + 1}, Col {start_c + 1} (gold)!",
            fg="#FACC15",
        )
        self.draw_grid()

    def on_level_complete(self):
        bonus = 10 * self.level
        self.diamonds += bonus
        self.diamonds_lbl.config(text=f"💎 {self.diamonds}")
        messagebox.showinfo(
            "Level Complete!",
            f"🎉 Level {self.level} Cleared!\n\n"
            f"Level Clear Bonus: +{bonus} 💎\n"
            f"Total Diamonds: {self.diamonds} 💎",
        )
        self.level += 1
        self.load_level()

    def on_out_of_hits(self):
        if self.diamonds >= 5:
            revive = messagebox.askyesno(
                "Out of Hits!",
                "You ran out of Hits ❤️!\n\nSpend 5 💎 to restore 3 Hits and continue this level?",
            )
            if revive:
                self.diamonds -= 5
                self.hits_left = 3
                self.diamonds_lbl.config(text=f"💎 {self.diamonds}")
                self.hits_lbl.config(text=self.format_hits())
                self.feedback_lbl.config(text="Restored 3 Hits for 5 💎!", fg="#38BDF8")
                return

        messagebox.showinfo("Level Restart", "Restarting current level with fresh Hits!")
        self.load_level()


if __name__ == "__main__":
    root = tk.Tk()
    app = WordConnectGame(root)
    root.mainloop()
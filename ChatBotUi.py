"""Jaadu: a clean Tkinter chat UI for a local Ollama model."""

from pathlib import Path
import re
import threading
import tkinter as tk
from tkinter import font as tkfont


# -------------------- CONFIGURATION --------------------

BASE_DIR = Path(__file__).resolve().parent
INSTRUCTION_FILE = BASE_DIR / "Instruction.txt"
HISTORY_FILE = BASE_DIR / "History.txt"
OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL_NAME = "deepseek-r1:7b"

BG = "#F5F7FB"
PANEL = "#FFFFFF"
NAVY = "#172338"
TEXT = "#182230"
MUTED = "#718096"
ACCENT = "#3867E8"
ACCENT_HOVER = "#2D56C7"
USER_BUBBLE = "#E5EDFF"
AI_BUBBLE = "#FFFFFF"
BORDER = "#E5EAF2"
GREEN = "#20A36B"

DEFAULT_INSTRUCTIONS = """You are a helpful AI.
Your name is Jaadu.
If someone asks who you are, say: Hi, I am Jaadu. How can I help you?
When explaining a process, use numbered steps.
Keep answers short and clear.
Always check conversation history carefully.
"""


# -------------------- FILE HANDLING --------------------

def read_text_file(path: Path, default: str = "") -> str:
    try:
        return path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return default
    except OSError as exc:
        raise OSError(f"Could not read {path.name}: {exc}") from exc


def append_exchange(user_text: str, assistant_text: str) -> None:
    try:
        with HISTORY_FILE.open("a", encoding="utf-8") as file:
            file.write(f"You :{user_text}\n")
            file.write(f"Me :{assistant_text}\n\n")
    except OSError as exc:
        raise OSError(f"Could not update {HISTORY_FILE.name}: {exc}") from exc


def parse_history(history_text: str):
    """Parse the existing You:/Me: history format, including multi-line replies."""
    messages = []
    current_role = None
    current_lines = []

    for line in history_text.splitlines():
        match = re.match(r"^(You|Me)\s*:\s?(.*)$", line)
        if match:
            if current_role is not None:
                content = "\n".join(current_lines).strip()
                if content:
                    messages.append((current_role, content))
            current_role = match.group(1)
            current_lines = [match.group(2)]
        elif current_role is not None:
            current_lines.append(line)

    if current_role is not None:
        content = "\n".join(current_lines).strip()
        if content:
            messages.append((current_role, content))

    return messages


# -------------------- CHAT APPLICATION --------------------

class JaaduChatApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Jaadu | Local AI Chatbot")
        self.root.geometry("980x740")
        self.root.minsize(650, 520)
        self.root.configure(bg=BG)
        self.root.protocol("WM_DELETE_WINDOW", self.close_app)

        self.is_busy = False
        self.message_widgets = []
        self._wheel_bound = False

        self.setup_fonts()
        self.setup_styles()
        self.build_ui()
        self.load_saved_history()
        self.set_status(f"Connected to local model · {MODEL_NAME}", ready=True)
        self.root.after(150, self.prompt_input.focus_set)

    def setup_fonts(self):
        self.font_title = tkfont.Font(family="Segoe UI", size=17, weight="bold")
        self.font_subtitle = tkfont.Font(family="Segoe UI", size=9)
        self.font_body = tkfont.Font(family="Segoe UI", size=10)
        self.font_label = tkfont.Font(family="Segoe UI", size=9, weight="bold")
        self.font_small = tkfont.Font(family="Segoe UI", size=8)

    def setup_styles(self):
        # Keep native ttk sizing, but use a consistent visual style.
        self.root.option_add("*TCombobox*Listbox.font", "Segoe UI 10")

    # -------------------- LAYOUT --------------------

    def build_ui(self):
        self.root.grid_rowconfigure(1, weight=1)
        self.root.grid_columnconfigure(0, weight=1)

        # Header
        header = tk.Frame(self.root, bg=NAVY, height=76)
        header.grid(row=0, column=0, sticky="ew")
        header.grid_propagate(False)
        header.grid_columnconfigure(1, weight=1)

        logo = tk.Canvas(
            header, width=42, height=42, bg=NAVY,
            highlightthickness=0, bd=0
        )
        logo.grid(row=0, column=0, padx=(22, 12), pady=16)
        logo.create_oval(2, 2, 40, 40, fill="#2D4770", outline="")
        logo.create_text(21, 21, text="J", fill="white", font=("Segoe UI", 17, "bold"))

        title_box = tk.Frame(header, bg=NAVY)
        title_box.grid(row=0, column=1, sticky="w", pady=13)
        tk.Label(
            title_box, text="Jaadu", bg=NAVY, fg="white", font=self.font_title
        ).pack(anchor="w")
        tk.Label(
            title_box, text="Your personal local AI assistant",
            bg=NAVY, fg="#B9C5D8", font=self.font_subtitle
        ).pack(anchor="w", pady=(1, 0))

        model_chip = tk.Frame(header, bg="#24334B", padx=12, pady=7)
        model_chip.grid(row=0, column=2, padx=20, pady=20, sticky="e")
        tk.Label(
            model_chip, text="●", fg="#59D49B", bg="#24334B",
            font=("Segoe UI", 8)
        ).pack(side="left", padx=(0, 7))
        tk.Label(
            model_chip, text=MODEL_NAME, fg="#E2E9F4", bg="#24334B",
            font=("Segoe UI", 8, "bold")
        ).pack(side="left")

        # Main chat surface
        main = tk.Frame(self.root, bg=BG, padx=22, pady=18)
        main.grid(row=1, column=0, sticky="nsew")
        main.grid_rowconfigure(0, weight=1)
        main.grid_columnconfigure(0, weight=1)

        chat_card = tk.Frame(main, bg=PANEL, highlightthickness=1, highlightbackground=BORDER)
        chat_card.grid(row=0, column=0, sticky="nsew")
        chat_card.grid_rowconfigure(0, weight=1)
        chat_card.grid_columnconfigure(0, weight=1)

        self.chat_canvas = tk.Canvas(
            chat_card, bg=PANEL, highlightthickness=0, bd=0
        )
        self.chat_canvas.grid(row=0, column=0, sticky="nsew")

        scrollbar = tk.Scrollbar(
            chat_card, orient="vertical", command=self.chat_canvas.yview,
            bg=BG, troughcolor=BG, activebackground="#CBD5E1"
        )
        scrollbar.grid(row=0, column=1, sticky="ns")
        self.chat_canvas.configure(yscrollcommand=scrollbar.set)

        self.messages_frame = tk.Frame(self.chat_canvas, bg=PANEL)
        self.messages_window = self.chat_canvas.create_window(
            (0, 0), window=self.messages_frame, anchor="nw"
        )
        self.messages_frame.bind("<Configure>", self.on_messages_configure)
        self.chat_canvas.bind("<Configure>", self.on_canvas_configure)
        self.bind_mousewheel(self.chat_canvas)

        # Composer area
        composer_outer = tk.Frame(self.root, bg=BG, padx=22, pady=0)
        composer_outer.grid(row=2, column=0, sticky="ew", pady=(0, 10))
        composer_outer.grid_columnconfigure(0, weight=1)

        composer_card = tk.Frame(
            composer_outer, bg=PANEL, highlightthickness=1,
            highlightbackground=BORDER, padx=12, pady=10
        )
        composer_card.grid(row=0, column=0, sticky="ew")
        composer_card.grid_columnconfigure(0, weight=1)

        self.prompt_input = tk.Text(
            composer_card, height=3, wrap="word", undo=True,
            font=self.font_body, bg=PANEL, fg=TEXT,
            insertbackground=TEXT, relief="flat", bd=0,
            padx=5, pady=5, highlightthickness=0
        )
        self.prompt_input.grid(row=0, column=0, sticky="nsew", padx=(2, 12))
        self.prompt_input.bind("<Return>", self.handle_enter)
        self.prompt_input.bind("<FocusIn>", self.remove_placeholder)
        self.prompt_input.bind("<FocusOut>", self.restore_placeholder)
        self.placeholder = "Message Jaadu..."
        self.show_placeholder = True
        self.prompt_input.insert("1.0", self.placeholder)
        self.prompt_input.configure(fg="#98A2B3")

        self.send_button = tk.Button(
            composer_card, text="Send  ➤", command=self.send_message,
            font=("Segoe UI", 10, "bold"), bg=ACCENT, fg="white",
            activebackground=ACCENT_HOVER, activeforeground="white",
            disabledforeground="#E8EDF5", relief="flat", bd=0,
            padx=20, pady=12, cursor="hand2"
        )
        self.send_button.grid(row=0, column=1, sticky="se")

        helper_row = tk.Frame(composer_outer, bg=BG)
        helper_row.grid(row=1, column=0, sticky="ew", pady=(7, 0))
        tk.Label(
            helper_row, text="Enter to send  ·  Shift + Enter for a new line",
            bg=BG, fg=MUTED, font=self.font_small
        ).pack(side="left")
        self.status_var = tk.StringVar(value="Starting...")
        self.status_label = tk.Label(
            helper_row, textvariable=self.status_var,
            bg=BG, fg=MUTED, font=self.font_small
        )
        self.status_label.pack(side="right")

    # -------------------- SCROLLING --------------------

    def on_messages_configure(self, _event=None):
        self.chat_canvas.configure(scrollregion=self.chat_canvas.bbox("all"))

    def on_canvas_configure(self, event):
        self.chat_canvas.itemconfigure(self.messages_window, width=event.width)
        self.root.after_idle(self.update_message_widths)

    def update_message_widths(self):
        canvas_width = max(self.chat_canvas.winfo_width(), 400)
        max_bubble_width = max(260, min(700, int(canvas_width * 0.76)))
        for bubble, text_label in self.message_widgets:
            bubble.configure(width=max_bubble_width)
            text_label.configure(wraplength=max_bubble_width - 34)

    def bind_mousewheel(self, widget):
        if self._wheel_bound:
            return
        widget.bind_all("<MouseWheel>", self.on_mousewheel)
        widget.bind_all("<Button-4>", self.on_mousewheel_linux)
        widget.bind_all("<Button-5>", self.on_mousewheel_linux)
        self._wheel_bound = True

    def on_mousewheel(self, event):
        if self.chat_canvas.winfo_exists():
            self.chat_canvas.yview_scroll(int(-event.delta / 120), "units")

    def on_mousewheel_linux(self, event):
        direction = -1 if event.num == 4 else 1
        self.chat_canvas.yview_scroll(direction, "units")

    def scroll_to_bottom(self):
        self.chat_canvas.update_idletasks()
        self.chat_canvas.configure(scrollregion=self.chat_canvas.bbox("all"))
        self.chat_canvas.yview_moveto(1.0)

    # -------------------- CHAT MESSAGES --------------------

    def add_message(self, sender: str, message: str, scroll: bool = True):
        is_user = sender == "You"
        is_jaadu = sender == "Jaadu"

        row = tk.Frame(self.messages_frame, bg=PANEL)
        row.pack(fill="x", padx=22, pady=(17, 2))

        if is_user:
            bubble_bg = USER_BUBBLE
            anchor = "e"
            side = "right"
            label_text = "You"
            label_color = "#315DBB"
        elif is_jaadu:
            bubble_bg = AI_BUBBLE
            anchor = "w"
            side = "left"
            label_text = "Jaadu"
            label_color = GREEN
        else:
            bubble_bg = "#FFF7E8"
            anchor = "center"
            side = "left"
            label_text = sender
            label_color = "#A66A12"

        bubble_width = max(260, min(700, int(max(self.chat_canvas.winfo_width(), 400) * 0.76)))
        bubble = tk.Frame(
            row, bg=bubble_bg, padx=15, pady=11,
            highlightthickness=1,
            highlightbackground=("#D6E2FF" if is_user else BORDER)
        )
        bubble.pack(anchor=anchor, side=side)
        bubble.configure(width=bubble_width)

        name = tk.Label(
            bubble, text=label_text, bg=bubble_bg, fg=label_color,
            font=self.font_label, anchor="w"
        )
        name.pack(fill="x", anchor="w", pady=(0, 5))

        body = tk.Label(
            bubble, text=message, bg=bubble_bg, fg=TEXT,
            font=self.font_body, justify="left", anchor="w",
            wraplength=bubble_width - 34
        )
        body.pack(fill="x", anchor="w")

        self.message_widgets.append((bubble, body))
        self.root.after_idle(self.update_message_widths)
        self.root.after_idle(self.on_messages_configure)

        if scroll:
            self.root.after_idle(self.scroll_to_bottom)

    def load_saved_history(self):
        try:
            history_text = read_text_file(HISTORY_FILE)
        except OSError as exc:
            self.add_message("System", str(exc))
            return

        messages = parse_history(history_text)
        if not messages:
            self.add_message("Jaadu", "Hi, I am Jaadu. How can I help you?")
            return

        for role, content in messages:
            self.add_message("You" if role == "You" else "Jaadu", content, scroll=False)
        self.root.after_idle(self.scroll_to_bottom)

    # -------------------- INPUT --------------------

    def remove_placeholder(self, _event=None):
        if self.show_placeholder:
            self.prompt_input.delete("1.0", "end")
            self.prompt_input.configure(fg=TEXT)
            self.show_placeholder = False

    def restore_placeholder(self, _event=None):
        if not self.prompt_input.get("1.0", "end-1c").strip():
            self.prompt_input.delete("1.0", "end")
            self.prompt_input.insert("1.0", self.placeholder)
            self.prompt_input.configure(fg="#98A2B3")
            self.show_placeholder = True

    def handle_enter(self, event):
        # Shift+Enter inserts a newline; Enter sends the message.
        if event.state & 0x0001:
            return None
        self.send_message()
        return "break"

    def send_message(self):
        if self.is_busy:
            return

        if self.show_placeholder:
            prompt = ""
        else:
            prompt = self.prompt_input.get("1.0", "end-1c").strip()

        if not prompt:
            return

        try:
            import requests  # noqa: F401
        except ImportError:
            self.add_message(
                "System",
                "The 'requests' package is not installed. Run this in your terminal:\n\npython -m pip install requests"
            )
            self.set_status("Missing dependency: requests")
            return

        self.prompt_input.delete("1.0", "end")
        self.show_placeholder = False
        self.prompt_input.configure(fg=TEXT)
        self.add_message("You", prompt)

        self.is_busy = True
        self.send_button.configure(state="disabled", text="Thinking...")
        self.set_status("Jaadu is thinking...", ready=False)

        threading.Thread(
            target=self.get_ai_response, args=(prompt,), daemon=True
        ).start()

    # -------------------- OLLAMA --------------------

    def get_ai_response(self, user_prompt: str):
        try:
            import requests

            instructions = read_text_file(INSTRUCTION_FILE, DEFAULT_INSTRUCTIONS).strip()
            history = read_text_file(HISTORY_FILE).strip()
            full_prompt = (
                f"Instructions:\n{instructions}\n\n"
                f"Conversation history (read carefully):\n{history}\n\n"
                f"User: {user_prompt}\nJaadu:"
            )

            payload = {
                "model": MODEL_NAME,
                "prompt": full_prompt,
                "stream": False,
            }
            response = requests.post(OLLAMA_URL, json=payload, timeout=300)
            response.raise_for_status()
            answer = response.json().get("response", "").strip()
            if not answer:
                raise RuntimeError("Ollama returned an empty response.")

            append_exchange(user_prompt, answer)
            self.root.after(0, self.finish_response, answer, None)

        except Exception as exc:
            self.root.after(0, self.finish_response, None, str(exc))

    def finish_response(self, answer, error):
        if error:
            self.add_message("System", f"Could not get a response:\n{error}")
            self.set_status("Request failed · Check Ollama and the model", ready=False)
        else:
            self.add_message("Jaadu", answer)
            self.set_status(f"Ready · {MODEL_NAME}", ready=True)

        self.is_busy = False
        self.send_button.configure(state="normal", text="Send  ➤")
        self.prompt_input.focus_set()

    def set_status(self, message: str, ready: bool = False):
        self.status_var.set(("●  " if ready else "○  ") + message)
        self.status_label.configure(fg=GREEN if ready else MUTED)

    def close_app(self):
        self.root.destroy()


def main():
    root = tk.Tk()
    JaaduChatApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()

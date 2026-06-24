import csv
import json
import os
import random
import tkinter as tk
from datetime import date, datetime, timedelta
from tkinter import messagebox, simpledialog, ttk

try:
    from tkcalendar import Calendar
    TKCALENDAR_AVAILABLE = True
except ImportError:
    TKCALENDAR_AVAILABLE = False

DATA_FILE = "tracker_90.json"
CSV_FILE = "progress_export.csv"
TOTAL_DAYS = 90

DEFAULT_GOALS = [
    {"time": "7:00-8:00 AM", "text": "Wake up", "done": False, "emoji": "☀️"},
    {"time": "8:30-10:30 AM", "text": "Deep study", "done": False, "emoji": "📚"},
    {"time": "All day", "text": "Walk 10k steps", "done": False, "emoji": "👟"},
    {"time": "11:00 AM-1:00 PM", "text": "Code", "done": False, "emoji": "💻"},
    {"time": "2:00-4:00 PM", "text": "Study", "done": False, "emoji": "📝"},
    {"time": "5:00 PM", "text": "Workout", "done": False, "emoji": "🏋️"},
    {"time": "All day", "text": "1200 calories taken", "done": False, "emoji": "🥗"},
]

QUOTES = [
    ("Small steps every day create big results.", "Unknown"),
    ("Discipline is doing what needs to be done, even when you don't feel like it.", "Unknown"),
    ("Success is the sum of small efforts repeated daily.", "Robert Collier"),
    ("The secret of getting ahead is getting started.", "Mark Twain"),
    ("Progress, not perfection.", "Unknown"),
    ("You do not have to be extreme, just consistent.", "Unknown"),
    ("One day at a time, one goal at a time.", "Unknown"),
]

# Refined Minimalist & Pastel Palette
PALETTE = {
    "bg": "#F9F7F3",          # Warmer, softer background
    "card": "#FFFFFF",        # Crisp white for cards
    "accent": "#E2B4BD",      # Dusty rose main accent
    "accent_hover": "#D5A0A9",
    "accent2": "#9BB1A0",     # Sage green secondary
    "accent2_hover": "#8A9F8E",
    "text": "#4A4A4A",        # Soft dark gray (less harsh than black)
    "text_done": "#B0B0B0",   # Faded gray for completed tasks
    "muted": "#8A8A8A",       # Subtle text
    "soft": "#F4EAE6",        # Very light warm tint for quotes
    "border": "#EBEBEB",      # Subtle borders
    "danger": "#ECA8A8",      # Soft red
    "danger_hover": "#D99393"
}

# Typography
FONT_TITLE = ("Segoe UI", 22, "bold")
FONT_SUBTITLE = ("Segoe UI", 14, "bold")
FONT_MAIN = ("Segoe UI", 11)
FONT_BOLD = ("Segoe UI", 11, "bold")
FONT_ITALIC = ("Segoe UI", 11, "italic")
FONT_STRIKE = ("Segoe UI", 11, "overstrike")

# --- Utility Functions ---
def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
    else:
        data = {"start_date": None, "days": {}, "notes": {}}
    data.setdefault("days", {})
    data.setdefault("notes", {})
    return data

def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4)

def today(): return date.today()
def to_str(d): return d.strftime("%Y-%m-%d")
def from_str(s): return datetime.strptime(s, "%Y-%m-%d").date()

def add_hover(widget, normal_bg, hover_bg):
    widget.bind("<Enter>", lambda e: widget.config(bg=hover_bg))
    widget.bind("<Leave>", lambda e: widget.config(bg=normal_bg))

# --- Custom Scrollable Frame ---
class ScrollableFrame(tk.Frame):
    def __init__(self, container, *args, **kwargs):
        super().__init__(container, *args, **kwargs)
        self.canvas = tk.Canvas(self, bg=PALETTE["card"], highlightthickness=0)
        self.scrollbar = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.scrollable_frame = tk.Frame(self.canvas, bg=PALETTE["card"])

        self.scrollable_frame.bind(
            "<Configure>",
            lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        )

        self.canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw", width=500)
        self.canvas.configure(yscrollcommand=self.scrollbar.set)

        self.canvas.pack(side="left", fill="both", expand=True)
        self.scrollbar.pack(side="right", fill="y")
        
        # Mousewheel scrolling
        self.canvas.bind_all("<MouseWheel>", self._on_mousewheel)
        self.canvas.bind_all("<Button-4>", self._on_mousewheel)
        self.canvas.bind_all("<Button-5>", self._on_mousewheel)

    def _on_mousewheel(self, event):
        # Handle cross-platform scroll
        if event.num == 4 or event.delta > 0:
            self.canvas.yview_scroll(-1, "units")
        elif event.num == 5 or event.delta < 0:
            self.canvas.yview_scroll(1, "units")

# --- Main App ---
class AestheticTracker:
    def __init__(self, root):
        self.root = root
        self.root.title("🌷 90 Day Goal Tracker")
        self.root.geometry("1150x850")
        self.root.configure(bg=PALETTE["bg"])
        self.root.minsize(1100, 800)

        self.data = load_data()
        if not self.data["start_date"]:
            self.ask_start_date()
            if not self.data["start_date"]: return

        self.start_date = from_str(self.data["start_date"])
        
        self.setup_style()
        self.build_ui()
        self.ensure_today_defaults()
        self.refresh()
        self.schedule_reminders()

    def setup_style(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TProgressbar", 
                        troughcolor=PALETTE["border"], 
                        background=PALETTE["accent"], 
                        thickness=12)

    def ask_start_date(self):
        while True:
            start = simpledialog.askstring("Start Date", "Enter start date (YYYY-MM-DD):", 
                                           initialvalue=to_str(today()))
            if start is None:
                self.root.destroy()
                return
            try:
                datetime.strptime(start, "%Y-%m-%d")
                self.data["start_date"] = start
                save_data(self.data)
                break
            except ValueError:
                messagebox.showerror("Invalid Date", "Use YYYY-MM-DD format.")

    def create_card(self, parent, **kwargs):
        return tk.Frame(parent, bg=PALETTE["card"], highlightthickness=1, 
                        highlightbackground=PALETTE["border"], **kwargs)

    def create_btn(self, parent, text, command, bg, hover_bg, fg="white", font=FONT_BOLD, width=None):
        btn = tk.Button(parent, text=text, command=command, bg=bg, fg=fg, 
                        font=font, relief="flat", cursor="hand2", padx=10, pady=5)
        if width: btn.config(width=width)
        add_hover(btn, bg, hover_bg)
        return btn

    def build_ui(self):
        # --- Header Section ---
        header_frame = tk.Frame(self.root, bg=PALETTE["bg"])
        header_frame.pack(fill="x", padx=30, pady=(20, 10))

        title = tk.Label(header_frame, text="🌸 90 Day Tracker", font=FONT_TITLE, fg=PALETTE["text"], bg=PALETTE["bg"])
        title.pack(side="left")

        self.info_label = tk.Label(header_frame, text="", font=FONT_MAIN, fg=PALETTE["muted"], bg=PALETTE["bg"])
        # FIXED BUG: using 'anchor' instead of repeating 'side'
        self.info_label.pack(side="right", anchor="s")

        # --- Progress & Quote Card ---
        top_card = self.create_card(self.root)
        top_card.pack(fill="x", padx=30, pady=5)

        self.progress_text = tk.Label(top_card, text="", font=FONT_BOLD, fg=PALETTE["text"], bg=PALETTE["card"])
        self.progress_text.pack(pady=(15, 5))

        self.progress = ttk.Progressbar(top_card, orient="horizontal", mode="determinate")
        self.progress.pack(fill="x", padx=30, pady=(0, 15))

        self.quote_label = tk.Label(top_card, text="", font=FONT_ITALIC, fg=PALETTE["text"], 
                                    bg=PALETTE["soft"], wraplength=900, pady=10)
        self.quote_label.pack(fill="x", padx=30, pady=(0, 15))

        # --- Main Two-Column Layout ---
        main_content = tk.Frame(self.root, bg=PALETTE["bg"])
        main_content.pack(fill="both", expand=True, padx=30, pady=10)

        main_content.columnconfigure(0, weight=1)
        main_content.columnconfigure(1, weight=2)

        # -- Left Column (Calendar & Notes) --
        left_col = tk.Frame(main_content, bg=PALETTE["bg"])
        left_col.grid(row=0, column=0, sticky="nsew", padx=(0, 10))

        cal_card = self.create_card(left_col)
        cal_card.pack(fill="x", pady=(0, 15))
        
        tk.Label(cal_card, text="🗓️ Calendar", font=FONT_SUBTITLE, bg=PALETTE["card"], fg=PALETTE["text"]).pack(pady=10)
        if TKCALENDAR_AVAILABLE:
            self.calendar = Calendar(cal_card, selectmode="day", date_pattern="yyyy-mm-dd",
                                     background=PALETTE["accent"], headersbackground=PALETTE["card"],
                                     normalbackground=PALETTE["card"], foreground=PALETTE["text"],
                                     normalforeground=PALETTE["text"], bordercolor=PALETTE["border"])
            self.calendar.pack(padx=15, pady=5, fill="both", expand=True)
            btn = self.create_btn(cal_card, "View Day", self.show_selected_day, PALETTE["accent"], PALETTE["accent_hover"])
            btn.pack(pady=10)
        else:
            self.calendar = None
            tk.Label(cal_card, text="Install tkcalendar for calendar view\npip install tkcalendar", 
                     fg=PALETTE["danger"], bg=PALETTE["card"]).pack(pady=20)

        notes_card = self.create_card(left_col)
        notes_card.pack(fill="both", expand=True)
        tk.Label(notes_card, text="📝 Daily Reflection", font=FONT_SUBTITLE, bg=PALETTE["card"], fg=PALETTE["text"]).pack(pady=10)
        
        self.note_entry = tk.Text(notes_card, height=6, font=FONT_MAIN, bg="#FAFAFA", fg=PALETTE["text"], 
                                  relief="flat", highlightthickness=1, highlightbackground=PALETTE["border"])
        self.note_entry.pack(padx=15, pady=5, fill="both", expand=True)
        
        btn = self.create_btn(notes_card, "Save Note", self.save_note, PALETTE["accent2"], PALETTE["accent2_hover"])
        btn.pack(pady=10)

        # -- Right Column (Interactive Task List) --
        right_col = self.create_card(main_content)
        right_col.grid(row=0, column=1, sticky="nsew", padx=(10, 0))

        header = tk.Frame(right_col, bg=PALETTE["card"])
        header.pack(fill="x", padx=20, pady=15)
        
        tk.Label(header, text="📋 Today's Goals", font=FONT_SUBTITLE, bg=PALETTE["card"], fg=PALETTE["text"]).pack(side="left")
        
        clear_btn = self.create_btn(header, "Clear All", self.clear_today, PALETTE["danger"], PALETTE["danger_hover"], width=10)
        clear_btn.pack(side="right")

        # Add Goal Entry
        entry_frame = tk.Frame(right_col, bg=PALETTE["card"])
        entry_frame.pack(fill="x", padx=20, pady=(0, 10))
        self.goal_entry = tk.Entry(entry_frame, font=FONT_MAIN, relief="flat", bg="#FAFAFA", 
                                   highlightthickness=1, highlightbackground=PALETTE["border"])
        self.goal_entry.pack(side="left", fill="x", expand=True, ipady=5, padx=(0, 10))
        self.goal_entry.bind("<Return>", lambda e: self.add_goal())
        
        add_btn = self.create_btn(entry_frame, "Add Goal", self.add_goal, PALETTE["accent"], PALETTE["accent_hover"])
        add_btn.pack(side="right")

        # Scrollable Task List
        list_container = tk.Frame(right_col, bg=PALETTE["card"], highlightthickness=1, highlightbackground=PALETTE["border"])
        list_container.pack(fill="both", expand=True, padx=20, pady=(0, 20))
        
        self.task_list = ScrollableFrame(list_container)
        self.task_list.pack(fill="both", expand=True)

        # --- Bottom Action Bar ---
        bottom_bar = tk.Frame(self.root, bg=PALETTE["bg"])
        bottom_bar.pack(fill="x", padx=30, pady=10)
        
        export_btn = self.create_btn(bottom_bar, "📤 Export to CSV", self.export_csv, PALETTE["accent2"], PALETTE["accent2_hover"])
        export_btn.pack(side="left")

        reset_btn = self.create_btn(bottom_bar, "🔄 Reset Tracker", self.reset_start_date, PALETTE["danger"], PALETTE["danger_hover"])
        reset_btn.pack(side="right")

    # --- Core Logic ---
    def day_number(self, d=None):
        d = d or today()
        return (d - self.start_date).days + 1

    def active_day(self, d=None):
        return 1 <= self.day_number(d) <= TOTAL_DAYS

    def key(self, d=None):
        return to_str(d or today())

    def ensure_day(self, d=None):
        k = self.key(d)
        if k not in self.data["days"]:
            self.data["days"][k] = []

    def ensure_today_defaults(self):
        if not self.active_day(): return
        self.ensure_day()
        k = self.key()
        if not self.data["days"][k]:
            self.data["days"][k] = [dict(item) for item in DEFAULT_GOALS]
            save_data(self.data)

    def goals_for_day(self, d=None):
        self.ensure_day(d)
        return self.data["days"][self.key(d)]

    def add_goal(self):
        text = self.goal_entry.get().strip()
        if not text: return
        if not self.active_day():
            messagebox.showwarning("Warning", "This tracker is only active for 90 days.")
            return
        self.ensure_today_defaults()
        self.data["days"][self.key()].append({"time": "", "text": text, "done": False, "emoji": "🌼"})
        save_data(self.data)
        self.goal_entry.delete(0, tk.END)
        self.refresh()

    def toggle_goal(self, index):
        goals = self.goals_for_day()
        goals[index]["done"] = not goals[index]["done"]
        save_data(self.data)
        self.refresh()

    def delete_goal(self, index):
        goals = self.goals_for_day()
        del goals[index]
        save_data(self.data)
        self.refresh()

    def clear_today(self):
        if messagebox.askyesno("Confirm", "Delete all goals for today?"):
            self.data["days"][self.key()] = []
            save_data(self.data)
            self.refresh()

    def save_note(self):
        self.data["notes"][self.key()] = self.note_entry.get("1.0", tk.END).strip()
        save_data(self.data)
        
        # Temporary success feedback on button
        orig_text = self.note_entry.get("1.0", tk.END)
        messagebox.showinfo("Saved", "Daily reflection saved successfully! ✨")

    def completed_days(self):
        count = 0
        for i in range(TOTAL_DAYS):
            d = self.start_date + timedelta(days=i)
            goals = self.data["days"].get(self.key(d), [])
            if goals and all(g.get("done") for g in goals): count += 1
        return count

    def streak_count(self):
        streak = 0
        d = today()
        for _ in range(TOTAL_DAYS):
            goals = self.data["days"].get(self.key(d), [])
            if goals and all(g.get("done") for g in goals):
                streak += 1
                d -= timedelta(days=1)
            else: break
        return streak

    def export_csv(self):
        rows = []
        for i in range(TOTAL_DAYS):
            d = self.start_date + timedelta(days=i)
            k = self.key(d)
            goals = self.data["days"].get(k, [])
            note = self.data["notes"].get(k, "")
            if goals:
                for g in goals:
                    rows.append([k, g.get("time", ""), g.get("emoji", ""), g["text"], "Done" if g["done"] else "Pending", note])
            else:
                rows.append([k, "", "", "", "No goals", note])
        try:
            with open(CSV_FILE, "w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow(["Date", "Time", "Emoji", "Goal", "Status", "Note"])
                writer.writerows(rows)
            messagebox.showinfo("Exported", f"Successfully exported to {CSV_FILE}")
        except Exception as e:
            messagebox.showerror("Export Error", str(e))

    def schedule_reminders(self):
        if not self.active_day(): return
        now = datetime.now()
        reminders = [(9, 0), (14, 0), (20, 0)]
        deltas = []
        for h, m in reminders:
            target = datetime.combine(today(), datetime.min.time()).replace(hour=h, minute=m, second=0, microsecond=0)
            if target > now:
                deltas.append(int((target - now).total_seconds() * 1000))
        if deltas:
            self.root.after(min(deltas), self.reminder_popup)

    def reminder_popup(self):
        if self.active_day():
            messagebox.showinfo("Reminder", "🌷 Time to check your goals and log your progress!")
            self.schedule_reminders()

    def show_random_quote(self):
        q, a = random.choice(QUOTES)
        self.quote_label.config(text=f'"{q}" — {a}')

    def show_selected_day(self):
        if not self.calendar: return
        try:
            d = self.calendar.selection_get()
            day = d if isinstance(d, date) else datetime.strptime(str(d), "%Y-%m-%d").date()
            goals = self.data["days"].get(self.key(day), [])
            note = self.data["notes"].get(self.key(day), "")
            
            if not goals:
                messagebox.showinfo("Selected Day", f"📅 {self.key(day)}\n\nNo goals logged.\n\nNotes:\n{note or 'None'}")
                return
            
            lines = [f"{'✅' if g['done'] else '⏳'} {g.get('emoji', '•')} {g['text']}" for g in goals]
            messagebox.showinfo("Selected Day", f"📅 {self.key(day)}\n\n" + "\n".join(lines) + f"\n\nNotes:\n{note or 'None'}")
        except Exception:
            pass

    def reset_start_date(self):
        if messagebox.askyesno("Warning", "Are you sure you want to completely reset the tracker?\nAll data will be lost."):
            self.data = {"start_date": None, "days": {}, "notes": {}}
            save_data(self.data)
            self.root.destroy()

    def refresh(self):
        self.ensure_today_defaults()
        
        # Update Info Bar
        day_num = self.day_number()
        if self.active_day():
            self.info_label.config(text=f"Start: {self.data['start_date']}   |   Today: {self.key()}   |   Day {day_num} of {TOTAL_DAYS}")
        else:
            self.info_label.config(text=f"Start: {self.data['start_date']}   |   Today: {self.key()}   |   Cycle completed ✨")

        # Update Progress
        goals = self.goals_for_day() if self.active_day() else []
        done_today = sum(1 for g in goals if g.get("done"))
        total_today = len(goals)
        
        self.progress["maximum"] = TOTAL_DAYS
        self.progress["value"] = min(max(day_num, 0), TOTAL_DAYS)

        self.progress_text.config(
            text=f"Progress: {min(max(day_num, 0), TOTAL_DAYS)}/{TOTAL_DAYS} Days   •   "
                 f"Today: {done_today}/{total_today} Goals   •   "
                 f"Streak: {self.streak_count()} 🔥"
        )

        # Rebuild Task List UI
        for widget in self.task_list.scrollable_frame.winfo_children():
            widget.destroy()

        for i, g in enumerate(goals):
            row = tk.Frame(self.task_list.scrollable_frame, bg=PALETTE["card"])
            row.pack(fill="x", pady=4, padx=5)
            
            is_done = g.get("done", False)
            
            # Checkbox equivalent
            btn_text = "✔️" if is_done else "⬜"
            btn_fg = PALETTE["accent2"] if is_done else PALETTE["muted"]
            toggle_btn = tk.Button(row, text=btn_text, font=("Segoe UI", 14), fg=btn_fg, bg=PALETTE["card"], 
                                   relief="flat", cursor="hand2", command=lambda idx=i: self.toggle_goal(idx))
            toggle_btn.pack(side="left", padx=(0, 10))

            # Goal Text (Strikethrough if done)
            lbl_font = FONT_STRIKE if is_done else FONT_MAIN
            lbl_color = PALETTE["text_done"] if is_done else PALETTE["text"]
            
            time_str = f" ({g['time']})" if g.get('time') else ""
            text_str = f"{g.get('emoji', '🌿')}  {g['text']}{time_str}"
            
            lbl = tk.Label(row, text=text_str, font=lbl_font, fg=lbl_color, bg=PALETTE["card"], anchor="w")
            lbl.pack(side="left", fill="x", expand=True)

            # Delete Button
            del_btn = tk.Button(row, text="✖", font=FONT_MAIN, fg=PALETTE["muted"], bg=PALETTE["card"], 
                                relief="flat", cursor="hand2", command=lambda idx=i: self.delete_goal(idx))
            add_hover(del_btn, PALETTE["card"], PALETTE["danger_hover"])
            del_btn.pack(side="right")

        # Update Notes & Quotes
        if self.key() in self.data["notes"]:
            self.note_entry.delete("1.0", tk.END)
            self.note_entry.insert("1.0", self.data["notes"][self.key()])

        if not self.quote_label.cget("text"):
            self.show_random_quote()

        if TKCALENDAR_AVAILABLE and self.calendar:
            try:
                self.calendar.selection_set(today())
            except Exception:
                pass


if __name__ == "__main__":
    root = tk.Tk()
    app = AestheticTracker(root)
    root.mainloop()
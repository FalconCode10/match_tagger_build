"""
Match Tagger - Football Event Logger & Clip Cutter
Lightweight tkinter app for tagging match events and cutting clips via MoviePy
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox, simpledialog
import json
import os
import subprocess
import sys
import threading
import time
from datetime import datetime

# ─── Constants ────────────────────────────────────────────────────────────────

CLIP_BEFORE = 6  # seconds before event
CLIP_AFTER  = 6  # seconds after event

CREDENTIALS = {
    "admin": "scout2024",
    "user1": "pass123",
}

POSITIONS = {
    "Attacker / Midfielder": [
        "BALL CONTROL", "VISION", "CONSISTENCY",
        "DRIBBLING", "SHOOTING", "PASSING",
        "DEFENSE", "PHYSICALITY"
    ],
    "Defender": [
        "BALL CONTROL", "TACKLING", "AERIAL",
        "PASSING", "VISION", "CONSISTENCY",
        "PHYSICALITY", "DEFENSIVE AWARENESS"
    ],
    "Goalkeeper": [
        "SAVES", "CONSISTENCY", "CLEARANCES", "PASS ACCURACY"
    ],
}

EVENT_KEYS = {
    "1": None, "2": None, "3": None, "4": None,
    "5": None, "6": None, "7": None, "8": None,
}

COLORS = {
    "bg":       "#0d0d0d",
    "panel":    "#161616",
    "border":   "#2a2a2a",
    "accent":   "#00c853",
    "accent2":  "#1de9b6",
    "text":     "#f0f0f0",
    "subtext":  "#888888",
    "red":      "#ff1744",
    "yellow":   "#ffd600",
    "btn":      "#1e1e1e",
    "btn_hover":"#2a2a2a",
}

# ─── Login Window ─────────────────────────────────────────────────────────────

class LoginWindow:
    def __init__(self, root, on_success):
        self.root = root
        self.on_success = on_success
        self.root.title("Match Tagger — Login")
        self.root.geometry("380x280")
        self.root.resizable(False, False)
        self.root.configure(bg=COLORS["bg"])
        self._center()
        self._build()

    def _center(self):
        self.root.update_idletasks()
        x = (self.root.winfo_screenwidth()  - 380) // 2
        y = (self.root.winfo_screenheight() - 280) // 2
        self.root.geometry(f"380x280+{x}+{y}")

    def _build(self):
        tk.Label(self.root, text="⚽ MATCH TAGGER", font=("Segoe UI", 18, "bold"),
                 bg=COLORS["bg"], fg=COLORS["accent"]).pack(pady=(30, 4))
        tk.Label(self.root, text="Football Event Logger", font=("Segoe UI", 9),
                 bg=COLORS["bg"], fg=COLORS["subtext"]).pack(pady=(0, 24))

        frame = tk.Frame(self.root, bg=COLORS["panel"], pady=20, padx=30)
        frame.pack(fill="x", padx=30)

        tk.Label(frame, text="Username", font=("Segoe UI", 9),
                 bg=COLORS["panel"], fg=COLORS["subtext"]).pack(anchor="w")
        self.user_var = tk.StringVar()
        self._entry(frame, self.user_var, show=None).pack(fill="x", pady=(2, 10))

        tk.Label(frame, text="Password", font=("Segoe UI", 9),
                 bg=COLORS["panel"], fg=COLORS["subtext"]).pack(anchor="w")
        self.pass_var = tk.StringVar()
        self._entry(frame, self.pass_var, show="●").pack(fill="x", pady=(2, 4))

        self.err_label = tk.Label(self.root, text="", font=("Segoe UI", 9),
                                  bg=COLORS["bg"], fg=COLORS["red"])
        self.err_label.pack(pady=4)

        btn = tk.Button(self.root, text="LOGIN", font=("Segoe UI", 10, "bold"),
                        bg=COLORS["accent"], fg="#000", relief="flat",
                        cursor="hand2", command=self._login, padx=20, pady=6)
        btn.pack()
        self.root.bind("<Return>", lambda e: self._login())

    def _entry(self, parent, var, show):
        e = tk.Entry(parent, textvariable=var, font=("Segoe UI", 10),
                     bg=COLORS["border"], fg=COLORS["text"], relief="flat",
                     insertbackground=COLORS["accent"], show=show or "")
        e.configure(highlightthickness=1, highlightcolor=COLORS["accent"],
                    highlightbackground=COLORS["border"])
        return e

    def _login(self):
        u = self.user_var.get().strip()
        p = self.pass_var.get().strip()
        if CREDENTIALS.get(u) == p:
            self.on_success(u)
        else:
            self.err_label.config(text="❌ Invalid credentials, try again")

# ─── Player Manager ────────────────────────────────────────────────────────────

class PlayerManagerDialog(tk.Toplevel):
    def __init__(self, parent, players, on_save):
        super().__init__(parent)
        self.players  = dict(players)
        self.on_save  = on_save
        self.title("Player Manager")
        self.geometry("480x500")
        self.configure(bg=COLORS["bg"])
        self.resizable(False, True)
        self._build()
        self.grab_set()

    def _build(self):
        tk.Label(self, text="Registered Players", font=("Segoe UI", 12, "bold"),
                 bg=COLORS["bg"], fg=COLORS["accent"]).pack(pady=(16, 8))

        list_frame = tk.Frame(self, bg=COLORS["bg"])
        list_frame.pack(fill="both", expand=True, padx=16)

        self.listbox = tk.Listbox(list_frame, bg=COLORS["panel"], fg=COLORS["text"],
                                  selectbackground=COLORS["accent"], selectforeground="#000",
                                  font=("Segoe UI", 10), relief="flat", bd=0,
                                  highlightthickness=0)
        self.listbox.pack(fill="both", expand=True)
        self._refresh_list()

        form = tk.Frame(self, bg=COLORS["panel"], padx=12, pady=10)
        form.pack(fill="x", padx=16, pady=8)

        tk.Label(form, text="Player Name:", bg=COLORS["panel"],
                 fg=COLORS["subtext"], font=("Segoe UI", 9)).grid(row=0, column=0, sticky="w")
        self.name_var = tk.StringVar()
        tk.Entry(form, textvariable=self.name_var, bg=COLORS["border"], fg=COLORS["text"],
                 relief="flat", font=("Segoe UI", 10), insertbackground=COLORS["accent"],
                 width=18).grid(row=0, column=1, padx=6)

        tk.Label(form, text="Position:", bg=COLORS["panel"],
                 fg=COLORS["subtext"], font=("Segoe UI", 9)).grid(row=1, column=0, sticky="w", pady=(6,0))
        self.pos_var = tk.StringVar(value=list(POSITIONS.keys())[0])
        tk.OptionMenu(form, self.pos_var, *POSITIONS.keys()).grid(row=1, column=1, padx=6, pady=(6,0), sticky="w")

        btn_row = tk.Frame(self, bg=COLORS["bg"])
        btn_row.pack(pady=8)
        self._btn(btn_row, "➕ Add Player", COLORS["accent"], "#000", self._add).pack(side="left", padx=4)
        self._btn(btn_row, "🗑 Delete", COLORS["red"],    "#fff", self._delete).pack(side="left", padx=4)
        self._btn(btn_row, "✅ Save",  COLORS["accent2"],"#000", self._save).pack(side="left", padx=4)

    def _btn(self, parent, text, bg, fg, cmd):
        return tk.Button(parent, text=text, bg=bg, fg=fg, font=("Segoe UI", 9, "bold"),
                         relief="flat", cursor="hand2", command=cmd, padx=10, pady=4)

    def _refresh_list(self):
        self.listbox.delete(0, "end")
        for name, pos in self.players.items():
            self.listbox.insert("end", f"  {name}  —  {pos}")

    def _add(self):
        name = self.name_var.get().strip()
        pos  = self.pos_var.get()
        if not name:
            messagebox.showwarning("Warning", "Please enter a player name first", parent=self)
            return
        self.players[name] = pos
        self._refresh_list()
        self.name_var.set("")

    def _delete(self):
        sel = self.listbox.curselection()
        if not sel:
            return
        key = list(self.players.keys())[sel[0]]
        del self.players[key]
        self._refresh_list()

    def _save(self):
        self.on_save(self.players)
        self.destroy()

# ─── Key Binding Dialog ────────────────────────────────────────────────────────

class KeyBindDialog(tk.Toplevel):
    def __init__(self, parent, players, bindings, on_save):
        super().__init__(parent)
        self.players  = players
        self.bindings = dict(bindings)
        self.on_save  = on_save
        self.title("Configure Event Hotkeys")
        self.geometry("520x420")
        self.configure(bg=COLORS["bg"])
        self._build()
        self.grab_set()

    def _build(self):
        tk.Label(self, text="Hotkey Configuration (Keys 1–8)", font=("Segoe UI", 12, "bold"),
                 bg=COLORS["bg"], fg=COLORS["accent"]).pack(pady=(14, 8))

        self.rows = {}
        for i, key in enumerate(["1","2","3","4","5","6","7","8"]):
            row = tk.Frame(self, bg=COLORS["panel"], padx=10, pady=6)
            row.pack(fill="x", padx=16, pady=2)

            tk.Label(row, text=f"  [{key}]", width=4, font=("Segoe UI", 11, "bold"),
                     bg=COLORS["panel"], fg=COLORS["accent"]).pack(side="left")

            player_names = ["— None —"] + list(self.players.keys())
            pvar = tk.StringVar()
            evar = tk.StringVar()

            bound = self.bindings.get(key)
            if bound:
                pvar.set(bound["player"])
                evar.set(bound["event"])
            else:
                pvar.set(player_names[0])
                evar.set("")

            pm = ttk.Combobox(row, textvariable=pvar, values=player_names,
                              width=14, state="readonly")
            pm.pack(side="left", padx=4)

            em = ttk.Combobox(row, textvariable=evar, width=24, state="readonly")
            em.pack(side="left", padx=4)

            def update_events(event, pv=pvar, ev=evar, em=em):
                name = pv.get()
                if name in self.players:
                    pos = self.players[name]
                    events = POSITIONS[pos]
                    em["values"] = events
                    ev.set(events[0])
                else:
                    em["values"] = []
                    ev.set("")

            pm.bind("<<ComboboxSelected>>", update_events)
            update_events(None)
            if bound:
                evar.set(bound["event"])

            self.rows[key] = (pvar, evar)

        tk.Button(self, text="✅ Save Hotkeys", font=("Segoe UI", 10, "bold"),
                  bg=COLORS["accent"], fg="#000", relief="flat",
                  cursor="hand2", command=self._save, padx=20, pady=6).pack(pady=14)

    def _save(self):
        result = {}
        for key, (pvar, evar) in self.rows.items():
            p = pvar.get()
            e = evar.get()
            if p and p != "— None —" and e:
                result[key] = {"player": p, "event": e}
        self.on_save(result)
        self.destroy()

# ─── Main App ─────────────────────────────────────────────────────────────────

class MatchTaggerApp:
    def __init__(self, root, username):
        self.root      = root
        self.username  = username
        self.video_path = None
        self.players   = {}
        self.bindings  = {}
        self.events    = []
        self.event_counts = {}

        self.timer_running  = False
        self.elapsed_seconds = 0.0
        self.timer_speed    = 1.0
        self._last_tick     = None

        self.root.title("⚽ Match Tagger")

        try:
            self.root.state('zoomed')  # Windows maximize
        except tk.TclError:
            try:
                self.root.attributes('-zoomed', True)  # Linux maximize
            except tk.TclError:
                self.root.geometry("1280x720")

        self.root.configure(bg=COLORS["bg"])
        self.root.resizable(True, True)
        self._build_ui()
        self._bind_keys()

    def _build_ui(self):
        topbar = tk.Frame(self.root, bg=COLORS["panel"], pady=8)
        topbar.pack(fill="x")
        tk.Label(topbar, text="⚽ MATCH TAGGER", font=("Segoe UI", 13, "bold"),
                 bg=COLORS["panel"], fg=COLORS["accent"]).pack(side="left", padx=16)
        tk.Label(topbar, text=f"👤 {self.username}", font=("Segoe UI", 9),
                 bg=COLORS["panel"], fg=COLORS["subtext"]).pack(side="right", padx=16)

        vrow = tk.Frame(self.root, bg=COLORS["bg"], pady=8)
        vrow.pack(fill="x", padx=14)
        self.vid_label = tk.Label(vrow, text="No video selected", font=("Segoe UI", 9),
                                  bg=COLORS["bg"], fg=COLORS["subtext"], anchor="w")
        self.vid_label.pack(side="left", fill="x", expand=True)
        self._small_btn(vrow, "📂 Select Video", self._pick_video).pack(side="left", padx=4)
        self._small_btn(vrow, "▶ Play", self._open_video).pack(side="left", padx=4)

        timer_frame = tk.Frame(self.root, bg=COLORS["panel"], pady=14)
        timer_frame.pack(fill="x", padx=14, pady=4)

        self.timer_label = tk.Label(timer_frame, text="00:00", font=("Consolas", 42, "bold"),
                                    bg=COLORS["panel"], fg=COLORS["accent"])
        self.timer_label.pack()

        ctrl = tk.Frame(timer_frame, bg=COLORS["panel"])
        ctrl.pack(pady=6)
        self._icon_btn(ctrl, "⏮", self._reset_timer,  COLORS["subtext"]).pack(side="left", padx=3)
        self.play_btn = self._icon_btn(ctrl, "▶", self._toggle_timer, COLORS["accent"])
        self.play_btn.pack(side="left", padx=3)
        self._icon_btn(ctrl, "⏹", self._stop_timer,   COLORS["red"]).pack(side="left", padx=3)

        adj = tk.Frame(timer_frame, bg=COLORS["panel"])
        adj.pack(pady=4)
        tk.Label(adj, text="Speed:", bg=COLORS["panel"], fg=COLORS["subtext"],
                 font=("Segoe UI", 9)).pack(side="left")
        self.speed_var = tk.DoubleVar(value=1.0)
        speed_scale = tk.Scale(adj, from_=0.5, to=3.0, resolution=0.25,
                               orient="horizontal", variable=self.speed_var,
                               bg=COLORS["panel"], fg=COLORS["text"],
                               highlightthickness=0, troughcolor=COLORS["border"],
                               activebackground=COLORS["accent"], length=120,
                               command=self._set_speed)
        speed_scale.pack(side="left", padx=6)
        tk.Label(adj, text="x", bg=COLORS["panel"], fg=COLORS["subtext"],
                 font=("Segoe UI", 9)).pack(side="left")

        self._small_btn(adj, "⏱ Set Manually", self._manual_time).pack(side="left", padx=12)

        mid = tk.Frame(self.root, bg=COLORS["bg"])
        mid.pack(fill="x", padx=14, pady=6)
        self._action_btn(mid, "👥 Player Manager",   COLORS["accent2"], "#000", self._manage_players).pack(side="left", padx=4)
        self._action_btn(mid, "⌨ Assign Hotkeys", COLORS["accent"],  "#000", self._manage_bindings).pack(side="left", padx=4)
        self._action_btn(mid, "🎬 Cut Clips",      COLORS["yellow"],  "#000", self._cut_clips).pack(side="right", padx=4)
        self._action_btn(mid, "💾 Export Log",        COLORS["subtext"], "#fff", self._export_log).pack(side="right", padx=4)

        self.keys_frame = tk.Frame(self.root, bg=COLORS["bg"])
        self.keys_frame.pack(fill="x", padx=14, pady=2)
        self._refresh_keys_display()

        log_label = tk.Label(self.root, text="Match Timeline / Logs", font=("Segoe UI", 9, "bold"),
                             bg=COLORS["bg"], fg=COLORS["subtext"])
        log_label.pack(anchor="w", padx=16, pady=(8,2))

        log_outer = tk.Frame(self.root, bg=COLORS["panel"])
        log_outer.pack(fill="both", expand=True, padx=14, pady=(0,12))

        scrollbar = tk.Scrollbar(log_outer)
        scrollbar.pack(side="right", fill="y")

        self.log_box = tk.Listbox(log_outer, bg=COLORS["panel"], fg=COLORS["text"],
                                  selectbackground=COLORS["accent"], font=("Consolas", 9),
                                  relief="flat", bd=0, highlightthickness=0,
                                  yscrollcommand=scrollbar.set)
        self.log_box.pack(fill="both", expand=True, padx=4)
        scrollbar.config(command=self.log_box.yview)

    def _small_btn(self, parent, text, cmd):
        return tk.Button(parent, text=text, font=("Segoe UI", 8),
                         bg=COLORS["btn"], fg=COLORS["text"], relief="flat",
                         cursor="hand2", command=cmd, padx=8, pady=3)

    def _icon_btn(self, parent, text, cmd, color):
        return tk.Button(parent, text=text, font=("Segoe UI", 11, "bold"),
                         bg=COLORS["btn"], fg=color, relief="flat",
                         cursor="hand2", command=cmd, padx=12, pady=4, width=3)

    def _action_btn(self, parent, text, bg, fg, cmd):
        return tk.Button(parent, text=text, font=("Segoe UI", 9, "bold"),
                         bg=bg, fg=fg, relief="flat", cursor="hand2",
                         command=cmd, padx=10, pady=5)

    def _refresh_keys_display(self):
        for w in self.keys_frame.winfo_children():
            w.destroy()
        for key in ["1","2","3","4","5","6","7","8"]:
            b = self.bindings.get(key)
            if b:
                label = f"[{key}] {b['player']} — {b['event']}"
                color = COLORS["accent2"]
            else:
                label = f"[{key}] —"
                color = COLORS["border"]
            tk.Label(self.keys_frame, text=label, font=("Consolas", 8),
                     bg=COLORS["bg"], fg=color, padx=6).pack(side="left")

    def _toggle_timer(self):
        if self.timer_running:
            self._pause_timer()
        else:
            self._start_timer()

    def _start_timer(self):
        self.timer_running = True
        self._last_tick = time.time()
        self.play_btn.config(text="⏸", fg=COLORS["yellow"])
        self._tick()

    def _pause_timer(self):
        self.timer_running = False
        self.play_btn.config(text="▶", fg=COLORS["accent"])

    def _stop_timer(self):
        self._pause_timer()

    def _reset_timer(self):
        self._pause_timer()
        self.elapsed_seconds = 0.0
        self._update_timer_display()

    def _tick(self):
        if not self.timer_running:
            return
        now  = time.time()
        delta = (now - self._last_tick) * self.timer_speed
        self._last_tick = now
        self.elapsed_seconds += delta
        self._update_timer_display()
        self.root.after(100, self._tick)

    def _update_timer_display(self):
        total = int(self.elapsed_seconds)
        mins  = total // 60
        secs  = total % 60
        self.timer_label.config(text=f"{mins:02d}:{secs:02d}")

    def _set_speed(self, val):
        self.timer_speed = float(val)

    def _manual_time(self):
        val = simpledialog.askstring("Set Time Manually",
                                     "Enter time as (MM:SS) e.g., 45:30",
                                     parent=self.root)
        if val:
            try:
                parts = val.strip().split(":")
                if len(parts) == 2:
                    self.elapsed_seconds = int(parts[0]) * 60 + int(parts[1])
                else:
                    self.elapsed_seconds = int(parts[0])
                self._update_timer_display()
            except:
                messagebox.showerror("Error", "Invalid format! Use MM:SS structure.", parent=self.root)

    def _pick_video(self):
        path = filedialog.askopenfilename(
            title="Select Match Video File",
            filetypes=[("Video files", "*.mp4 *.avi *.mkv *.mov *.wmv *.flv"), ("All Files", "*.*")]
        )
        if path:
            self.video_path = path
            name = os.path.basename(path)
            self.vid_label.config(text=f"📹 {name}", fg=COLORS["text"])

    def _open_video(self):
        if not self.video_path:
            messagebox.showwarning("Warning", "Please select a video file first", parent=self.root)
            return
        if sys.platform == "win32":
            os.startfile(self.video_path)
        elif sys.platform == "darwin":
            subprocess.Popen(["open", self.video_path])
        else:
            subprocess.Popen(["xdg-open", self.video_path])

    def _manage_players(self):
        PlayerManagerDialog(self.root, self.players, self._on_players_saved)

    def _on_players_saved(self, players):
        self.players = players
        self.bindings = {k: v for k, v in self.bindings.items()
                         if v["player"] in self.players}
        self._refresh_keys_display()

    def _manage_bindings(self):
        if not self.players:
            messagebox.showwarning("Warning", "Add players first using 'Player Manager'", parent=self.root)
            return
        KeyBindDialog(self.root, self.players, self.bindings, self._on_bindings_saved)

    def _on_bindings_saved(self, bindings):
        self.bindings = bindings
        self._refresh_keys_display()

    def _bind_keys(self):
        for key in ["1","2","3","4","5","6","7","8"]:
            self.root.bind(key, self._on_key)
        self.root.bind("<space>", lambda e: self._toggle_timer())

    def _on_key(self, event):
        key = event.char
        binding = self.bindings.get(key)
        if not binding:
            return
        player = binding["player"]
        ev_type = binding["event"]
        ts = self.elapsed_seconds

        combo_key = (player, ev_type)
        self.event_counts[combo_key] = self.event_counts.get(combo_key, 0) + 1
        seq = self.event_counts[combo_key]

        entry = {
            "time":    ts,
            "player":  player,
            "event":   ev_type,
            "seq":     seq,
            "clip_start": max(0, ts - CLIP_BEFORE),
            "clip_end":   ts + CLIP_AFTER,
        }
        self.events.append(entry)

        mins = int(ts) // 60
        secs = int(ts) % 60
        log_text = f"  [{mins:02d}:{secs:02d}]  {player}  —  {ev_type}  #{seq}"
        self.log_box.insert("end", log_text)
        self.log_box.see("end")

        self.timer_label.config(fg=COLORS["yellow"])
        self.root.after(300, lambda: self.timer_label.config(fg=COLORS["accent"]))

    def _export_log(self):
        if not self.events:
            messagebox.showinfo("Information", "No logged events to export.", parent=self.root)
            return
        path = filedialog.asksaveasfilename(
            defaultextension=".json",
            filetypes=[("JSON", "*.json"), ("All Files", "*.*")],
            title="Export Event Log"
        )
        if path:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(self.events, f, ensure_ascii=False, indent=2)
            messagebox.showinfo("Success", f"Log data exported successfully:\n{path}", parent=self.root)

    def _cut_clips(self):
        if not self.video_path:
            messagebox.showwarning("Warning", "Select match video first", parent=self.root)
            return
        if not self.events:
            messagebox.showwarning("Warning", "No logged events found", parent=self.root)
            return

        out_dir = filedialog.askdirectory(title="Select Output Folder for Clips")
        if not out_dir:
            return

        t = threading.Thread(target=self._run_cutting, args=(out_dir,), daemon=True)
        t.start()

    def _run_cutting(self, out_dir):
        self.root.after(0, lambda: self._show_progress("Cutting clips in progress..."))
        try:
            from moviepy.editor import VideoFileClip
            video = VideoFileClip(self.video_path)
            total = len(self.events)
            done  = []

            for i, ev in enumerate(self.events):
                t_start = ev["clip_start"]
                t_end   = min(ev["clip_end"], video.duration)
                player  = ev["player"].replace(" ", "_")
                event   = ev["event"].replace(" ", "_")
                seq     = ev["seq"]
                fname   = f"{player}__{event}__#{seq}.mp4"
                fpath   = os.path.join(out_dir, fname)

                clip = video.subclip(t_start, t_end)
                clip.write_videofile(fpath, logger=None, audio_codec="aac")
                clip.close()
                done.append(fname)

                progress = f"({i+1}/{total}) {fname}"
                self.root.after(0, lambda p=progress: self._show_progress(p))

            video.close()
            self.root.after(0, lambda: self._on_cut_done(out_dir, done))

        except Exception as e:
            self.root.after(0, lambda: messagebox.showerror("Error", str(e), parent=self.root))
            self.root.after(0, self._hide_progress)

    def _show_progress(self, msg):
        if not hasattr(self, '_prog_win') or not self._prog_win.winfo_exists():
            self._prog_win = tk.Toplevel(self.root)
            self._prog_win.title("Processing...")
            self._prog_win.geometry("420x80")
            self._prog_win.configure(bg=COLORS["bg"])
            self._prog_win.resizable(False, False)
            self._prog_label = tk.Label(self._prog_win, text="", font=("Segoe UI", 9),
                                        bg=COLORS["bg"], fg=COLORS["text"], wraplength=400)
            self._prog_label.pack(expand=True)
        self._prog_label.config(text=msg)

    def _hide_progress(self):
        if hasattr(self, '_prog_win') and self._prog_win.winfo_exists():
            self._prog_win.destroy()

    def _on_cut_done(self, out_dir, done):
        self._hide_progress()
        messagebox.showinfo("Success", f"Successfully cut {len(done)} clips.\nSaved in: {out_dir}", parent=self.root)


# ─── Entry Point ──────────────────────────────────────────────────────────────

def main():
    root = tk.Tk()
    root.withdraw()

    login_win = tk.Toplevel(root)

    def on_login_success(username):
        login_win.destroy()
        root.deiconify()
        MatchTaggerApp(root, username)

    build_login_window(login_win, on_login_success)
    root.mainloop()


def build_login_window(win, on_success):
    win.title("Match Tagger — Login")
    win.geometry("380x280")
    win.resizable(False, False)
    win.configure(bg=COLORS["bg"])

    win.update_idletasks()
    x = (win.winfo_screenwidth()  - 380) // 2
    y = (win.winfo_screenheight() - 280) // 2
    win.geometry(f"380x280+{x}+{y}")

    tk.Label(win, text="⚽ MATCH TAGGER", font=("Segoe UI", 18, "bold"),
             bg=COLORS["bg"], fg=COLORS["accent"]).pack(pady=(30, 4))
    tk.Label(win, text="Football Event Logger", font=("Segoe UI", 9),
             bg=COLORS["bg"], fg=COLORS["subtext"]).pack(pady=(0, 24))

    frame = tk.Frame(win, bg=COLORS["panel"], pady=20, padx=30)
    frame.pack(fill="x", padx=30)

    tk.Label(frame, text="Username", font=("Segoe UI", 9),
             bg=COLORS["panel"], fg=COLORS["subtext"]).pack(anchor="w")

    user_var = tk.StringVar()
    e1 = tk.Entry(frame, textvariable=user_var, font=("Segoe UI", 10),
                 bg=COLORS["border"], fg=COLORS["text"], relief="flat",
                 insertbackground=COLORS["accent"])
    e1.configure(highlightthickness=1, highlightcolor=COLORS["accent"], highlightbackground=COLORS["border"])
    e1.pack(fill="x", pady=(2, 10))

    tk.Label(frame, text="Password", font=("Segoe UI", 9),
             bg=COLORS["panel"], fg=COLORS["subtext"]).pack(anchor="w")

    pass_var = tk.StringVar()
    e2 = tk.Entry(frame, textvariable=pass_var, font=("Segoe UI", 10),
                 bg=COLORS["border"], fg=COLORS["text"], relief="flat",
                 insertbackground=COLORS["accent"], show="●")
    e2.configure(highlightthickness=1, highlightcolor=COLORS["accent"], highlightbackground=COLORS["border"])
    e2.pack(fill="x", pady=(2, 4))

    err_label = tk.Label(win, text="", font=("Segoe UI", 9), bg=COLORS["bg"], fg=COLORS["red"])
    err_label.pack(pady=4)

    def do_login():
        u = user_var.get().strip()
        p = pass_var.get().strip()
        if CREDENTIALS.get(u) == p:
            on_success(u)
        else:
            err_label.config(text="❌ Invalid credentials, please try again")

    btn = tk.Button(win, text="LOGIN", font=("Segoe UI", 10, "bold"),
                    bg=COLORS["accent"], fg="#000", relief="flat",
                    cursor="hand2", command=do_login, padx=20, pady=6)
    btn.pack()
    win.bind("<Return>", lambda e: do_login())


if __name__ == "__main__":
    main()

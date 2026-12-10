"""
AI STUDY SUPPORTER
A standalone, scrollable Tkinter desktop application for Classes 1-12,
NEET, JEE and CET aspirants.

Features:
- Corporate navy/blue dashboard
- Preloaded subject lists for Classes 1-12 (CBSE/NCERT and Karnataka State Board)
- AI Notes & Summary Maker for selected class/subject and uploaded lesson files
- Class and curriculum selector with editable subject lists
- AI Study Planner (local, instant timetable generation)
- Daily Task Assistant (add/edit/delete/complete/prioritize)
- Subject and chapter progress
- JSON persistence (no SQL / SQLite)
- Optional Gemini API integration for enhanced plan suggestions
- Subject-wise saved lesson library (class + subject + lesson)
- Notes export to PDF / DOCX / TXT / Markdown
- Excel/CSV student contact import and class-wise WhatsApp sharing
- CSV export for tasks and study plans

Run:
    py AI_STUDY_SUPPORTER.py

Gemini model: gemini-3.8-flash (Interactions API with GenerateContent fallback).
Optional Gemini:
    Set GEMINI_API_KEY in Windows environment variables, or enter it in Settings.
    The app remains usable without an API key.
"""

import os
import json
import csv
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
import urllib.request
import urllib.error
import urllib.parse
import webbrowser
import re
import time
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog, filedialog
from datetime import datetime, date, timedelta
from pathlib import Path

APP_NAME = "AI STUDY SUPPORTER"
DATA_DIR = Path.home() / "AI_Study_Supporter"
DATA_DIR.mkdir(parents=True, exist_ok=True)
DATA_FILE = DATA_DIR / "student_data.json"

# ---------- THEME ----------
BG = "#07142F"
PANEL = "#0D2050"
PANEL2 = "#102B66"
BLUE = "#087BFF"
CYAN = "#00C8F0"
PURPLE = "#713BFF"
GREEN = "#00C985"
ORANGE = "#FF9B35"
RED = "#FF5570"
WHITE = "#F4F7FF"
MUTED = "#B8C8E8"
BORDER = "#1E5CA8"

# Broad default subject maps. Schools/boards vary; users can edit these in Subjects.
SUBJECTS = {
    "CBSE / NCERT": {
        "1": ["English", "Hindi", "Mathematics", "Environmental Studies", "Computer Studies", "Art Education", "Physical Education"],
        "2": ["English", "Hindi", "Mathematics", "Environmental Studies", "Computer Studies", "Art Education", "Physical Education"],
        "3": ["English", "Hindi", "Mathematics", "Environmental Studies", "Computer Studies", "Art Education", "Physical Education"],
        "4": ["English", "Hindi", "Mathematics", "Environmental Studies", "Computer Studies", "Art Education", "Physical Education"],
        "5": ["English", "Hindi", "Mathematics", "Environmental Studies", "Computer Studies", "Art Education", "Physical Education"],
        "6": ["English", "Hindi", "Mathematics", "Science", "Social Science", "Sanskrit", "Computer", "Art Education", "Physical Education"],
        "7": ["English", "Hindi", "Mathematics", "Science", "Social Science", "Sanskrit", "Computer", "Art Education", "Physical Education"],
        "8": ["English", "Hindi", "Mathematics", "Science", "Social Science", "Sanskrit", "Computer", "Art Education", "Physical Education"],
        "9": ["English", "Hindi", "Mathematics", "Science", "Social Science", "Information Technology", "Artificial Intelligence", "Physical Education"],
        "10": ["English", "Hindi", "Mathematics", "Science", "Social Science", "Information Technology", "Artificial Intelligence", "Physical Education"],
        "11": ["English", "Physics", "Chemistry", "Mathematics", "Biology", "Accountancy", "Business Studies", "Economics", "Computer Science", "Informatics Practices", "Psychology", "Physical Education", "Entrepreneurship", "Fine Arts"],
        "12": ["English", "Physics", "Chemistry", "Mathematics", "Biology", "Accountancy", "Business Studies", "Economics", "Computer Science", "Informatics Practices", "Psychology", "Physical Education", "Entrepreneurship", "Fine Arts"],
    },
    "Karnataka State Board": {
        "1": ["Kannada", "English", "Mathematics", "Environmental Studies"],
        "2": ["Kannada", "English", "Mathematics", "Environmental Studies"],
        "3": ["Kannada", "English", "Mathematics", "Environmental Studies"],
        "4": ["Kannada", "English", "Mathematics", "Environmental Studies"],
        "5": ["Kannada", "English", "Mathematics", "Environmental Studies"],
        "6": ["Kannada", "English", "Hindi", "Mathematics", "Science", "Social Science"],
        "7": ["Kannada", "English", "Hindi", "Mathematics", "Science", "Social Science"],
        "8": ["Kannada", "English", "Hindi", "Mathematics", "Science", "Social Science"],
        "9": ["Kannada", "English", "Hindi", "Mathematics", "Science", "Social Science"],
        "10": ["Kannada", "English", "Hindi", "Mathematics", "Science", "Social Science"],
        "11": ["Kannada", "English", "Physics", "Chemistry", "Mathematics", "Biology", "Statistics", "Computer Science", "Accountancy", "Business Studies", "Economics"],
        "12": ["Kannada", "English", "Physics", "Chemistry", "Mathematics", "Biology", "Statistics", "Computer Science", "Accountancy", "Business Studies", "Economics"],
    }
}

EXAM_SUBJECTS = {
    "NEET": ["Physics", "Chemistry", "Biology"],
    "JEE": ["Physics", "Chemistry", "Mathematics"],
    "CET / KCET": ["Physics", "Chemistry", "Mathematics", "Biology"],
    "None / School only": []
}

DEFAULT_DATA = {
    "profile": {"name": "Student", "board": "CBSE / NCERT", "class": "12", "exam": "NEET", "api_key": ""},
    "custom_subjects": {},
    "tasks": [],
    "plans": [],
    "progress": {},
    "lesson_library": [],
    "last_notes": {},
    "students": [],
    "whatsapp": {"phone_number_id": "", "access_token": "", "graph_version": "v23.0"},
}

def load_data():
    if DATA_FILE.exists():
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            merged = DEFAULT_DATA.copy()
            merged.update(data)
            for key in DEFAULT_DATA:
                if isinstance(DEFAULT_DATA[key], dict):
                    merged[key] = {**DEFAULT_DATA[key], **(data.get(key) or {})}
            return merged
        except Exception:
            pass
    return json.loads(json.dumps(DEFAULT_DATA))

def save_data():
    try:
        with open(DATA_FILE, "w", encoding="utf-8") as f:
            json.dump(APP.data, f, indent=2, ensure_ascii=False)
    except Exception as exc:
        messagebox.showerror("Save error", f"Could not save data:\n{exc}")

def current_subjects(board, cls):
    custom = APP.data.get("custom_subjects", {}).get(f"{board}|{cls}")
    if custom is not None:
        return list(custom)
    return list(SUBJECTS.get(board, SUBJECTS["CBSE / NCERT"]).get(str(cls), []))

def card(parent, title, subtitle="", accent=BLUE):
    frame = tk.Frame(parent, bg=PANEL, highlightbackground=accent, highlightthickness=1)
    tk.Label(frame, text=title, bg=PANEL, fg=WHITE, font=("Segoe UI", 14, "bold")).pack(anchor="w", padx=14, pady=(12, 3))
    if subtitle:
        tk.Label(frame, text=subtitle, bg=PANEL, fg=MUTED, font=("Segoe UI", 9), wraplength=500, justify="left").pack(anchor="w", padx=14, pady=(0, 10))
    return frame

class ScrollableFrame(tk.Frame):
    def __init__(self, parent, bg=BG):
        super().__init__(parent, bg=bg)
        self.canvas = tk.Canvas(self, bg=bg, highlightthickness=0, bd=0)
        self.scrollbar = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.inner = tk.Frame(self.canvas, bg=bg)
        self.window = self.canvas.create_window((0, 0), window=self.inner, anchor="nw")
        self.inner.bind("<Configure>", self._configure)
        self.canvas.bind("<Configure>", self._resize)
        self.canvas.configure(yscrollcommand=self.scrollbar.set)
        self.canvas.pack(side="left", fill="both", expand=True)
        self.scrollbar.pack(side="right", fill="y")
        self.canvas.bind_all("<MouseWheel>", self._wheel)

    def _configure(self, _):
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))

    def _resize(self, event):
        self.canvas.itemconfigure(self.window, width=event.width)

    def _wheel(self, event):
        try:
            self.canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
        except Exception:
            pass

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        global APP
        APP = self
        self.data = load_data()
        self.title(f"{APP_NAME} | Learn Better. Achieve Bigger.")
        self.geometry("1440x900")
        self.minsize(1050, 700)
        self.configure(bg=BG)
        self.option_add("*Font", ("Segoe UI", 10))
        self.style = ttk.Style(self)
        try:
            self.style.theme_use("clam")
        except Exception:
            pass
        self.style.configure("TCombobox", fieldbackground="#EAF1FF", background="#EAF1FF", foreground="#10234B", padding=6)
        self.style.configure("Vertical.TScrollbar", background=BLUE, troughcolor=BG, arrowcolor=WHITE)
        self.selected_page = "Home"
        self._build_shell()
        self.show_page("Home")
        self.protocol("WM_DELETE_WINDOW", self.on_close)

    def _build_shell(self):
        header = tk.Frame(self, bg="#061B4A", height=112, highlightbackground=CYAN, highlightthickness=1)
        header.pack(fill="x", padx=8, pady=(8, 5))
        header.pack_propagate(False)
        tk.Label(header, text="🎓", font=("Segoe UI Emoji", 43), bg="#061B4A", fg=WHITE).pack(side="left", padx=(22, 10))
        titlebox = tk.Frame(header, bg="#061B4A")
        titlebox.pack(side="left", fill="y", pady=15)
        tk.Label(titlebox, text=APP_NAME, bg="#061B4A", fg=WHITE, font=("Segoe UI", 27, "bold")).pack(anchor="w")
        tk.Label(titlebox, text="Study Smart   •   Learn Better   •   Achieve Bigger", bg="#061B4A", fg="#B9E7FF", font=("Segoe UI", 11, "bold")).pack(anchor="w")
        tk.Label(header, text="CLASSES 1–12  |  NEET  |  JEE  |  CET / KCET", bg="#061B4A", fg="#FFD65A", font=("Segoe UI", 15, "bold")).pack(side="right", padx=28)

        body = tk.Frame(self, bg=BG)
        body.pack(fill="both", expand=True, padx=8, pady=4)
        self.sidebar = tk.Frame(body, bg="#081B46", width=205, highlightbackground=BORDER, highlightthickness=1)
        self.sidebar.pack(side="left", fill="y", padx=(0, 7))
        self.sidebar.pack_propagate(False)
        tk.Label(self.sidebar, text="NAVIGATION", bg="#081B46", fg="#8CB7FF", font=("Segoe UI", 9, "bold")).pack(anchor="w", padx=15, pady=(18, 10))
        self.nav_buttons = {}
        navs = [
            ("Home", "⌂"), ("AI Agents", "🤖"), ("Teacher AI Assistant", "👩‍🏫"), ("Subject & PDF Assistant", "⚡"), ("Subjects & Chapters", "📚"),
            ("Notes & Summary", "📝"), ("Class WhatsApp Share", "💬"),
            ("AI Study Planner", "🗓"), ("Daily Task Assistant", "☑"),
            ("Progress Tracker", "📈"), ("Settings", "⚙"), ("About", "ⓘ")
        ]
        for name, icon in navs:
            btn = tk.Button(self.sidebar, text=f"{icon}   {name}", anchor="w", command=lambda n=name: self.show_page(n),
                            bg="#102B66", fg=WHITE, activebackground=BLUE, activeforeground=WHITE,
                            relief="flat", bd=0, padx=13, pady=12, font=("Segoe UI", 10, "bold"), cursor="hand2")
            btn.pack(fill="x", padx=8, pady=3)
            self.nav_buttons[name] = btn
        tk.Label(self.sidebar, text="● SYSTEM ONLINE", bg="#081B46", fg=GREEN, font=("Segoe UI", 9, "bold")).pack(side="bottom", pady=18)

        self.content_host = tk.Frame(body, bg=BG)
        self.content_host.pack(side="left", fill="both", expand=True)
        self.footer = tk.Frame(self, bg="#061B4A", height=34)
        self.footer.pack(fill="x", padx=8, pady=(4, 8))
        self.footer.pack_propagate(False)
        self.footer_label = tk.Label(self.footer, text=f"● Ready     |     Data saved locally: {DATA_DIR}", bg="#061B4A", fg=MUTED, font=("Segoe UI", 9))
        self.footer_label.pack(side="left", padx=12, pady=7)

    def page_container(self):
        # Each page rebuild gets fresh card-row references (Tk widgets are destroyed below).
        self._agent_card_rows = {}
        for child in self.content_host.winfo_children():
            child.destroy()
        sf = ScrollableFrame(self.content_host)
        sf.pack(fill="both", expand=True)
        return sf.inner

    def show_page(self, page):
        self.selected_page = page
        for name, btn in self.nav_buttons.items():
            btn.configure(bg=BLUE if name == page else "#102B66")
        if page == "Home":
            self.home_page()
        elif page == "AI Agents":
            self.agents_page()
        elif page == "Teacher AI Assistant":
            self.teacher_assistant_page()
        elif page == "Subject & PDF Assistant":
            self.assistant_hub_page()
        elif page == "Subjects & Chapters":
            self.subjects_page()
        elif page == "Notes & Summary":
            self.notes_page()
        elif page == "Class WhatsApp Share":
            self.whatsapp_page()
        elif page == "AI Study Planner":
            self.planner_page()
        elif page == "Daily Task Assistant":
            self.tasks_page()
        elif page == "Progress Tracker":
            self.progress_page()
        elif page == "Settings":
            self.settings_page()
        else:
            self.about_page()

    def selector_bar(self, parent):
        bar = tk.Frame(parent, bg="#EAF1FF", padx=12, pady=10)
        bar.pack(fill="x", padx=8, pady=(8, 14))
        tk.Label(bar, text="Curriculum", bg="#EAF1FF", fg="#10234B", font=("Segoe UI", 10, "bold")).pack(side="left")
        board = ttk.Combobox(bar, values=list(SUBJECTS.keys()), state="readonly", width=22)
        board.set(self.data["profile"].get("board", "CBSE / NCERT"))
        board.pack(side="left", padx=(8, 18))
        tk.Label(bar, text="Class", bg="#EAF1FF", fg="#10234B", font=("Segoe UI", 10, "bold")).pack(side="left")
        cls = ttk.Combobox(bar, values=[str(i) for i in range(1, 13)], state="readonly", width=7)
        cls.set(str(self.data["profile"].get("class", "12")))
        cls.pack(side="left", padx=8)
        tk.Label(bar, text="Entrance exam", bg="#EAF1FF", fg="#10234B", font=("Segoe UI", 10, "bold")).pack(side="left", padx=(12, 0))
        exam = ttk.Combobox(bar, values=list(EXAM_SUBJECTS.keys()), state="readonly", width=18)
        exam.set(self.data["profile"].get("exam", "NEET"))
        exam.pack(side="left", padx=8)

        def changed(_=None):
            self.data["profile"]["board"] = board.get()
            self.data["profile"]["class"] = cls.get()
            self.data["profile"]["exam"] = exam.get()
            save_data()
            self.footer_label.configure(text=f"● Profile updated  |  {board.get()}  |  Class {cls.get()}  |  {exam.get()}")
            if self.selected_page == "Home":
                self.home_page()
            elif self.selected_page == "Subjects & Chapters":
                self.subjects_page()
            elif self.selected_page == "Notes & Summary":
                self.notes_page()
        board.bind("<<ComboboxSelected>>", changed)
        cls.bind("<<ComboboxSelected>>", changed)
        exam.bind("<<ComboboxSelected>>", changed)
        return board, cls, exam

    def page_title(self, parent, title, subtitle):
        tk.Label(parent, text=title, bg=BG, fg=WHITE, font=("Segoe UI", 22, "bold")).pack(anchor="w", padx=12, pady=(12, 2))
        tk.Label(parent, text=subtitle, bg=BG, fg=MUTED, font=("Segoe UI", 10)).pack(anchor="w", padx=12, pady=(0, 8))

    def action_button(self, parent, text, command, color=BLUE, width=None):
        return tk.Button(parent, text=text, command=command, bg=color, fg=WHITE, activebackground=CYAN,
                         activeforeground="#06152F", relief="flat", bd=0, padx=14, pady=9,
                         font=("Segoe UI", 10, "bold"), cursor="hand2", width=width)

    def home_page(self):
        p = self.page_container()
        self.page_title(p, "Welcome to AI STUDY SUPPORTER", "Your learning workspace for school subjects and competitive examinations.")
        self.master_pdf_panel(p)
        self.selector_bar(p)
        board = self.data["profile"].get("board", "CBSE / NCERT")
        cls = str(self.data["profile"].get("class", "12"))
        exam = self.data["profile"].get("exam", "NEET")
        subjects = current_subjects(board, cls)
        exam_subjects = EXAM_SUBJECTS.get(exam, [])
        tasks = self.data.get("tasks", [])
        pending = sum(1 for t in tasks if not t.get("done"))
        done = sum(1 for t in tasks if t.get("done"))

        stats = tk.Frame(p, bg=BG)
        stats.pack(fill="x", padx=8, pady=4)
        for label, value, color in [("CLASS SUBJECTS", len(subjects), BLUE), ("PENDING TASKS", pending, ORANGE), ("COMPLETED TASKS", done, GREEN), ("EXAM MODE", exam, PURPLE)]:
            f = tk.Frame(stats, bg=PANEL, highlightbackground=color, highlightthickness=1)
            f.pack(side="left", fill="both", expand=True, padx=5)
            tk.Label(f, text=str(value), bg=PANEL, fg=WHITE, font=("Segoe UI", 20, "bold")).pack(pady=(12, 0))
            tk.Label(f, text=label, bg=PANEL, fg=MUTED, font=("Segoe UI", 9, "bold")).pack(pady=(0, 12))

        self.section_label(p, "YOUR LEARNING SUBJECTS")
        subject_wrap = tk.Frame(p, bg=BG)
        subject_wrap.pack(fill="x", padx=8)
        shown = subjects + [s for s in exam_subjects if s not in subjects]
        if not shown:
            shown = subjects
        for i, sub in enumerate(shown):
            self.subject_chip(subject_wrap, sub, i)

        self.section_label(p, "OUR AI AGENTS")
        agents = tk.Frame(p, bg=BG)
        agents.pack(fill="x", padx=8)
        self.agent_card(agents, "5", "AI Study Planner", "Creates daily study schedules, subject plans and revision targets.", "Start Planning", lambda: self.show_page("AI Study Planner"), BLUE, 0)
        self.agent_card(agents, "6", "Daily Task Assistant", "Organises homework, assignments, priorities and completion.", "Open Assistant", lambda: self.show_page("Daily Task Assistant"), PURPLE, 1)
        self.agent_card(agents, "1", "AI Quiz Master", "Create practice questions from selected school or exam subjects.", "Create Quiz", lambda: self.quick_quiz(), "#5633C8", 2)
        self.agent_card(agents, "2", "Daily English Tutor", "Practice vocabulary, grammar and sentence formation.", "Open Tutor", lambda: self.simple_tool("Daily English Tutor", "Enter a word or sentence to practise English:"), GREEN, 3)
        self.agent_card(agents, "3", "Jarvis Study Assistant", "Quick study helper for explanations, ideas and study questions.", "Ask Assistant", lambda: self.simple_tool("Jarvis Study Assistant", "What would you like help studying?"), CYAN, 4)
        self.agent_card(agents, "4", "Syllabus Sage", "Organise subjects, chapters and notes from your syllabus.", "Open Subjects", lambda: self.show_page("Subjects & Chapters"), ORANGE, 5)
        self.agent_card(agents, "7", "Subject & PDF Assistant", "Extract subjects from online commands or auto-extract PDFs by class.", "Open Assistant", lambda: self.show_page("Subject & PDF Assistant"), CYAN, 6)
        self.agent_card(agents, "8", "Teacher AI Assistant", "Enter any class & topic to generate classroom notes, MCQs, or full exam papers.", "Open Teacher Studio", lambda: self.show_page("Teacher AI Assistant"), GREEN, 7)

        self.section_label(p, "QUICK ACCESS")
        quick = tk.Frame(p, bg=BG)
        quick.pack(fill="x", padx=8, pady=(0, 20))
        for label, command, col in [
            ("👩‍🏫 Teacher AI Assistant", lambda: self.show_page("Teacher AI Assistant"), GREEN),
            ("⚡ Subject & PDF Assistant", lambda: self.show_page("Subject & PDF Assistant"), CYAN),
            ("📚 Subjects & Chapters", lambda: self.show_page("Subjects & Chapters"), PANEL2),
            ("📝 Make Short Notes", lambda: self.show_page("Notes & Summary"), PURPLE),
            ("💬 Class WhatsApp Share", lambda: self.show_page("Class WhatsApp Share"), GREEN),
            ("📈 Progress Tracker", lambda: self.show_page("Progress Tracker"), PANEL2),
            ("☑ Manage Tasks", lambda: self.show_page("Daily Task Assistant"), PANEL2),
            ("⚙ Settings", lambda: self.show_page("Settings"), PANEL2),
        ]:
            self.action_button(quick, label, command, col).pack(side="left", padx=5, pady=5)

    def section_label(self, parent, text):
        tk.Label(parent, text=text, bg=BG, fg="#8FCBFF", font=("Segoe UI", 12, "bold")).pack(anchor="w", padx=12, pady=(18, 8))

    def subject_chip(self, parent, subject, index):
        colors = [BLUE, PURPLE, "#087F9B", "#287A58", "#8A5A13"]
        chip = tk.Label(parent, text=f"  {subject}  ", bg=colors[index % len(colors)], fg=WHITE,
                        font=("Segoe UI", 9, "bold"), padx=8, pady=7)
        chip.pack(side="left", padx=4, pady=4)

    def agent_card(self, parent, number, title, desc, button, command, accent, index):
        # Cards use pack exclusively inside dedicated row frames. The previous
        # grid-on-page implementation crashed because page titles were already packed.
        if not hasattr(self, "_agent_card_rows"):
            self._agent_card_rows = {}
        key = str(parent)
        rows = self._agent_card_rows.setdefault(key, {})
        row_no = index // 2
        if row_no not in rows:
            row = tk.Frame(parent, bg=BG)
            row.pack(fill="x", padx=5, pady=4)
            rows[row_no] = row
        row = rows[row_no]
        frame = tk.Frame(row, bg=PANEL, highlightbackground=accent, highlightthickness=1)
        frame.pack(side="left", fill="both", expand=True, padx=5, pady=5)
        top = tk.Frame(frame, bg=PANEL)
        top.pack(fill="x", padx=13, pady=(12, 3))
        tk.Label(top, text=f"{number}.", bg=PANEL, fg=CYAN, font=("Segoe UI", 18, "bold")).pack(side="left")
        tk.Label(top, text=title, bg=PANEL, fg=WHITE, font=("Segoe UI", 13, "bold")).pack(side="left", padx=8)
        tk.Label(frame, text=desc, bg=PANEL, fg=MUTED, wraplength=440, justify="left").pack(anchor="w", padx=15, pady=3)
        self.action_button(frame, button + "  →", command, accent).pack(anchor="w", padx=14, pady=(8, 13))

    def agents_page(self):
        p = self.page_container()
        self.page_title(p, "AI Agents", "Select an assistant. Each agent opens a dedicated workspace.")
        self.master_pdf_panel(p)
        self.agent_card(p, "5", "AI Study Planner", "Personalized timetable and revision plan.", "Start Planning", lambda: self.show_page("AI Study Planner"), BLUE, 0)
        self.agent_card(p, "6", "Daily Task Assistant", "Task priorities, homework, reminders and progress.", "Open Assistant", lambda: self.show_page("Daily Task Assistant"), PURPLE, 1)
        self.agent_card(p, "1", "AI Quiz Master", "Quick practice prompt for your selected subject.", "Create Quiz", self.quick_quiz, "#5633C8", 2)
        self.agent_card(p, "2", "Daily English Tutor", "Vocabulary and sentence practice.", "Start Practice", lambda: self.simple_tool("English Tutor", "Enter a word or sentence:"), GREEN, 3)
        self.agent_card(p, "3", "Jarvis Study Assistant", "Ask a question about your lessons.", "Ask Question", lambda: self.simple_tool("Jarvis Study Assistant", "Enter your study question:"), CYAN, 4)
        self.agent_card(p, "4", "Syllabus Sage", "Manage your subjects and chapter progress.", "Open Syllabus", lambda: self.show_page("Subjects & Chapters"), ORANGE, 5)
        self.agent_card(p, "7", "Subject & PDF Assistant", "Auto-extract subjects from online commands & batch-extract PDFs fast.", "Open Assistant", lambda: self.show_page("Subject & PDF Assistant"), CYAN, 6)
        self.agent_card(p, "8", "Teacher AI Assistant", "Generate topic notes, MCQs, answer keys & printable worksheets for any class.", "Open Teacher Studio", lambda: self.show_page("Teacher AI Assistant"), GREEN, 7)

    def subjects_page(self):
        p = self.page_container()
        self.page_title(p, "Subjects & Chapters", "Subjects are loaded from the selected curriculum and class. You can add or remove subjects.")
        self.selector_bar(p)
        board = self.data["profile"].get("board", "CBSE / NCERT")
        cls = str(self.data["profile"].get("class", "12"))
        subs = current_subjects(board, cls)
        imported_subjects = sorted({x.get("subject", "") for x in self.data.get("lesson_library", [])
                                    if x.get("board") == board and str(x.get("class")) == cls and x.get("subject")})
        for imported_subject in imported_subjects:
            if imported_subject not in subs:
                subs.append(imported_subject)
        exam = self.data["profile"].get("exam", "NEET")
        for sub in EXAM_SUBJECTS.get(exam, []):
            if sub not in subs and exam != "None / School only":
                subs.append(sub)
        toolbar = tk.Frame(p, bg=BG)
        toolbar.pack(fill="x", padx=10, pady=8)
        self.action_button(toolbar, "+ Add Subject", lambda: self.add_subject(board, cls), GREEN).pack(side="left", padx=4)
        self.action_button(toolbar, "Reset Default Subjects", lambda: self.reset_subjects(board, cls), ORANGE).pack(side="left", padx=4)
        for i, sub in enumerate(subs):
            key = f"{board}|{cls}|{sub}"
            prog = self.data.get("progress", {}).get(key, {})
            frame = tk.Frame(p, bg=PANEL, highlightbackground=BORDER, highlightthickness=1)
            frame.pack(fill="x", padx=10, pady=4)
            row = tk.Frame(frame, bg=PANEL)
            row.pack(fill="x", padx=12, pady=8)
            tk.Label(row, text=sub, bg=PANEL, fg=WHITE, font=("Segoe UI", 11, "bold")).pack(side="left")
            tk.Label(row, text=f"{prog.get('chapters_done', 0)} chapters completed", bg=PANEL, fg=MUTED).pack(side="right")
            row2 = tk.Frame(frame, bg=PANEL)
            row2.pack(fill="x", padx=12, pady=(0, 8))
            chapter_entry = tk.Entry(row2, bg="#EAF1FF", fg="#10234B", relief="flat")
            chapter_entry.pack(side="left", fill="x", expand=True, ipady=6)
            chapter_entry.insert(0, "Enter chapter / topic name")
            self.action_button(row2, "＋ Add Chapter", lambda s=sub, e=chapter_entry: self.add_chapter(board, cls, s, e.get()), BLUE).pack(side="left", padx=6)
            imported_lessons = [x for x in self.data.get("lesson_library", [])
                                if x.get("board") == board and str(x.get("class")) == cls and x.get("subject") == sub]
            if imported_lessons:
                tk.Label(frame, text="Imported textbook lessons: " + "  •  ".join(x.get("name", "Lesson") for x in imported_lessons[:8]),
                         bg=PANEL, fg=CYAN, wraplength=950, justify="left").pack(anchor="w", padx=12, pady=(0, 8))
            chapters = prog.get("chapters", [])
            if chapters:
                listbox = tk.Listbox(frame, height=min(5, len(chapters)), bg="#0A1940", fg=WHITE, selectbackground=BLUE, relief="flat")
                listbox.pack(fill="x", padx=12, pady=(0, 10))
                for ch in chapters:
                    listbox.insert("end", f"{'✓' if ch.get('done') else '○'}  {ch.get('name')}")
                def toggle_ch(s=sub, lb=listbox):
                    sel = lb.curselection()
                    if not sel: return
                    k = f"{board}|{cls}|{s}"
                    arr = self.data["progress"].setdefault(k, {}).setdefault("chapters", [])
                    arr[sel[0]]["done"] = not arr[sel[0]].get("done", False)
                    self.data["progress"][k]["chapters_done"] = sum(1 for x in arr if x.get("done"))
                    save_data()
                    self.subjects_page()
                self.action_button(frame, "Mark selected chapter complete / incomplete", toggle_ch, GREEN).pack(anchor="e", padx=12, pady=(0, 8))

    def add_subject(self, board, cls):
        name = simpledialog.askstring("Add subject", f"Subject name for {board}, Class {cls}:")
        if name and name.strip():
            key = f"{board}|{cls}"
            self.data.setdefault("custom_subjects", {})[key] = current_subjects(board, cls)
            if name.strip() not in self.data["custom_subjects"][key]:
                self.data["custom_subjects"][key].append(name.strip())
            save_data()
            self.subjects_page()

    def reset_subjects(self, board, cls):
        if messagebox.askyesno("Reset subjects", "Remove custom subject changes and reload the default list?"):
            self.data.get("custom_subjects", {}).pop(f"{board}|{cls}", None)
            save_data()
            self.subjects_page()

    def add_chapter(self, board, cls, subject, chapter):
        chapter = chapter.strip()
        if not chapter or chapter == "Enter chapter / topic name":
            messagebox.showinfo("Chapter", "Type a chapter or topic name first.")
            return
        key = f"{board}|{cls}|{subject}"
        item = self.data.setdefault("progress", {}).setdefault(key, {})
        arr = item.setdefault("chapters", [])
        arr.append({"name": chapter, "done": False})
        item["chapters_done"] = sum(1 for x in arr if x.get("done"))
        save_data()
        self.subjects_page()

    def notes_page(self):
        p = self.page_container()
        self.page_title(p, "AI Notes, Lesson Library & Export",
                        "Extract lessons into a class → subject → lesson library, create short notes, then export or share them.")
        self.selector_bar(p)
        board = self.data["profile"].get("board", "CBSE / NCERT")
        cls = str(self.data["profile"].get("class", "12"))
        exam = self.data["profile"].get("exam", "NEET")
        subjects = current_subjects(board, cls)
        for sub in EXAM_SUBJECTS.get(exam, []):
            if sub not in subjects and exam != "None / School only":
                subjects.append(sub)

        panel = card(p, "1. ADD / EXTRACT A LESSON",
                     "Upload a textbook chapter or syllabus file. The extracted content is saved against the selected class and subject, so you can reuse it later without uploading again.",
                     CYAN)
        panel.pack(fill="x", padx=10, pady=6)
        form = tk.Frame(panel, bg=PANEL)
        form.pack(fill="x", padx=14, pady=(0, 12))
        tk.Label(form, text="Subject", bg=PANEL, fg=WHITE, font=("Segoe UI", 10, "bold")).grid(row=0, column=0, sticky="w", pady=5)
        subject_var = tk.StringVar(value=(subjects[0] if subjects else "English"))
        subject_box = ttk.Combobox(form, textvariable=subject_var, values=subjects, state="readonly", width=30)
        subject_box.grid(row=0, column=1, sticky="w", padx=8, pady=5)
        tk.Label(form, text="Lesson / Chapter name", bg=PANEL, fg=WHITE, font=("Segoe UI", 10, "bold")).grid(row=1, column=0, sticky="w", pady=5)
        lesson_entry = tk.Entry(form, bg="#EAF1FF", fg="#10234B", relief="flat", width=55)
        lesson_entry.grid(row=1, column=1, sticky="ew", padx=8, pady=5, ipady=7)
        tk.Label(form, text="Notes style", bg=PANEL, fg=WHITE, font=("Segoe UI", 10, "bold")).grid(row=2, column=0, sticky="w", pady=5)
        length_var = tk.StringVar(value="Short revision notes")
        ttk.Combobox(form, textvariable=length_var,
                     values=["Very short key points", "Short revision notes", "Detailed easy notes", "Exam-focused notes / MCQ points"],
                     state="readonly", width=30).grid(row=2, column=1, sticky="w", padx=8, pady=5)
        form.grid_columnconfigure(1, weight=1)

        source_state = {"path": None, "text": ""}
        source_label = tk.Label(panel, text="No lesson loaded.", bg=PANEL, fg=MUTED, wraplength=900, justify="left")
        source_label.pack(anchor="w", padx=14, pady=(0, 7))
        controls = tk.Frame(panel, bg=PANEL)
        controls.pack(fill="x", padx=14, pady=(0, 12))
        def choose_source():
            path = filedialog.askopenfilename(title="Select a lesson file",
                filetypes=[("Lesson files", "*.pdf *.docx *.txt"), ("PDF", "*.pdf"), ("Word", "*.docx"), ("Text", "*.txt")])
            if not path: return
            try:
                extracted = self.extract_document_text(path)
                if not extracted.strip():
                    raise ValueError("No text could be extracted. Scanned image-only PDFs need OCR before import.")
                source_state.update({"path": path, "text": extracted[:120000]})
                if not lesson_entry.get().strip():
                    lesson_entry.insert(0, Path(path).stem)
                source_label.configure(text=f"Loaded {Path(path).name} • {len(extracted):,} characters. Select Save Lesson to add it to this class and subject.", fg=GREEN)
            except Exception as exc:
                messagebox.showerror("Import error", str(exc))
        def save_lesson():
            if not source_state["text"]:
                messagebox.showwarning("No lesson", "Upload a PDF, DOCX or TXT file first.")
                return
            name = lesson_entry.get().strip() or (Path(source_state["path"]).stem if source_state["path"] else "Imported lesson")
            lesson = {"id": f"{int(datetime.now().timestamp()*1000)}", "board": board, "class": cls,
                      "subject": subject_var.get(), "name": name, "source_file": Path(source_state["path"]).name if source_state["path"] else "",
                      "text": source_state["text"], "created": datetime.now().isoformat()}
            self.data.setdefault("lesson_library", []).append(lesson)
            save_data()
            refresh_lessons()
            messagebox.showinfo("Lesson saved", f"{name} saved under {board} → Class {cls} → {subject_var.get()}.")
        self.action_button(controls, "📂 Upload & Extract File", choose_source, PANEL2).pack(side="left", padx=4)
        self.action_button(controls, "＋ Save Lesson to Class", save_lesson, GREEN).pack(side="left", padx=4)
        self.action_button(controls, "📚 Import Textbook Folder (Batch)", self.import_textbook_folder, PURPLE).pack(side="left", padx=4)
        tk.Label(panel, text="Batch import: download official textbook PDFs into one folder, then use this button. The app estimates board/class/subject from filenames and page text, detects likely chapter headings, and saves lesson text in the local library. Review the detected categories after import.", bg=PANEL, fg="#C7D8F7", wraplength=1000, justify="left").pack(anchor="w", padx=14, pady=(0,10))

        library = card(p, "2. SAVED LESSONS FOR THIS CLASS & SUBJECT",
                       "Choose a previously imported lesson to generate notes again. Lessons are stored locally in the app's JSON data file.", PURPLE)
        library.pack(fill="x", padx=10, pady=6)
        librow = tk.Frame(library, bg=PANEL)
        librow.pack(fill="x", padx=14, pady=(0, 12))
        lesson_var = tk.StringVar()
        lesson_combo = ttk.Combobox(librow, textvariable=lesson_var, state="readonly", width=65)
        lesson_combo.pack(side="left", padx=(0, 8), fill="x", expand=True)
        lesson_map = {}
        def refresh_lessons():
            matches = [x for x in self.data.get("lesson_library", [])
                       if x.get("board")==board and str(x.get("class"))==cls and x.get("subject")==subject_var.get()]
            lesson_map.clear()
            values=[]
            for x in matches:
                label=f"{x.get('name','Lesson')}  [{x.get('source_file','saved text')}]"
                lesson_map[label]=x
                values.append(label)
            lesson_combo["values"]=values
            if values:
                lesson_combo.current(len(values)-1)
            else:
                lesson_var.set("")
        def load_saved_lesson():
            item=lesson_map.get(lesson_var.get())
            if not item:
                messagebox.showinfo("Select lesson","Choose a saved lesson first."); return
            source_state.update({"path":None,"text":item.get("text","")})
            lesson_entry.delete(0,"end"); lesson_entry.insert(0,item.get("name",""))
            source_label.configure(text=f"Loaded saved lesson: {item.get('name')} • {len(source_state['text']):,} characters",fg=GREEN)
        def delete_saved_lesson():
            item=lesson_map.get(lesson_var.get())
            if not item: return
            if messagebox.askyesno("Delete lesson",f"Delete '{item.get('name')}' from this class library?"):
                self.data["lesson_library"]=[x for x in self.data.get("lesson_library",[]) if x.get("id")!=item.get("id")]
                save_data(); refresh_lessons()
        self.action_button(librow,"Load Lesson",load_saved_lesson,BLUE).pack(side="left",padx=3)
        self.action_button(librow,"Delete Lesson",delete_saved_lesson,RED).pack(side="left",padx=3)
        subject_box.bind("<<ComboboxSelected>>",lambda e:refresh_lessons())
        refresh_lessons()

        notes_panel=card(p,"3. GENERATE, EXPORT & SHARE NOTES",
                         "Select a lesson above or enter a topic. Gemini creates concise notes based on the selected class, subject and uploaded lesson.",ORANGE)
        notes_panel.pack(fill="both",expand=True,padx=10,pady=6)
        topicrow=tk.Frame(notes_panel,bg=PANEL); topicrow.pack(fill="x",padx=14,pady=(0,8))
        tk.Label(topicrow,text="Topic (optional if a lesson is loaded)",bg=PANEL,fg=WHITE).pack(side="left")
        topic_entry=tk.Entry(topicrow,bg="#EAF1FF",fg="#10234B",relief="flat")
        topic_entry.pack(side="left",fill="x",expand=True,padx=8,ipady=6)
        output_frame=tk.Frame(notes_panel,bg=PANEL); output_frame.pack(fill="both",expand=True,padx=14,pady=5)
        output=tk.Text(output_frame,bg="#081A40",fg=WHITE,insertbackground=WHITE,wrap="word",relief="flat",height=18,padx=14,pady=12)
        sc=ttk.Scrollbar(output_frame,orient="vertical",command=output.yview); output.configure(yscrollcommand=sc.set)
        output.pack(side="left",fill="both",expand=True); sc.pack(side="right",fill="y")
        output.insert("1.0","Notes will appear here after you select a saved lesson or enter a topic.")
        state={"notes":""}
        def get_selected_source():
            selected=lesson_map.get(lesson_var.get())
            return (selected.get("text",""),selected.get("name","")) if selected else (source_state["text"],lesson_entry.get().strip())
        def generate():
            topic=topic_entry.get().strip()
            source,lesson_name=get_selected_source()
            if not topic and not source:
                messagebox.showwarning("Choose lesson or topic","Load a saved lesson, upload and save one, or enter a topic."); return
            api=self.data["profile"].get("api_key") or os.getenv("GEMINI_API_KEY","")
            if not api:
                if not source:
                    messagebox.showwarning("Gemini key required","Add your Gemini API key in Settings to generate AI notes."); return
                extracted="\n".join("• "+re.sub(r"\s+"," ",ln).strip() for ln in source.splitlines() if len(ln.strip())>25)[:9000]
                result=f"QUICK EXTRACTED LESSON OUTLINE\nClass {cls} | {board} | {subject_var.get()} | {lesson_name}\n\n{extracted}\n\nThis is source extraction, not AI-generated notes. Add Gemini API key for simplified notes."
                state["notes"]=result
                self.data["last_notes"]={"content":result,"class":cls,"board":board,"subject":subject_var.get(),"saved_at":datetime.now().isoformat()}
                save_data()
                output.delete("1.0","end"); output.insert("1.0",result); return
            prompt=("Create accurate, concise, age-appropriate lesson notes. Use ONLY the source text for textbook-specific claims. "
                    "Preserve the source's terminology and headings; do not invent missing chapter details. Organize into: lesson overview, "
                    "key concepts, definitions, formulas/dates if present, examples, exam points (NEET/JEE/CET only if relevant), "
                    "5-line quick revision and 5 practice questions with answers. If a requested fact is absent, say not present in source.\n"
                    f"Curriculum: {board}\nClass: {cls}\nSubject: {subject_var.get()}\nLesson: {lesson_name}\nTopic: {topic or 'Whole lesson'}\n"
                    f"Format: {length_var.get()}\nSOURCE TEXT:\n{source[:45000] if source else 'No uploaded source; provide a general topic explanation and label it general.'}")
            output.delete("1.0","end"); output.insert("1.0","Generating notes… The window remains responsive.")
            def worker():
                answer=self.call_gemini(api,prompt)
                result=f"AI STUDY SUPPORTER — NOTES\nClass {cls} | {board} | {subject_var.get()}\nLesson: {lesson_name or topic}\nGenerated: {datetime.now().strftime('%d %b %Y %H:%M')}\n\n{answer}"
                def update():
                    state["notes"]=result
                    self.data["last_notes"]={"content":result,"class":cls,"board":board,"subject":subject_var.get(),"saved_at":datetime.now().isoformat()}
                    save_data()
                    output.delete("1.0","end"); output.insert("1.0",result)
                self.after(0,update)
            threading.Thread(target=worker,daemon=True).start()
        def export_notes():
            content=output.get("1.0","end").strip()
            if not content or content.startswith("Notes will appear") or content.startswith("Generating"):
                messagebox.showinfo("No notes","Generate notes before exporting."); return
            profile=self.data.get("profile",{})
            student=re.sub(r"[^A-Za-z0-9_-]+","_",profile.get("name","Student")).strip("_") or "Student"
            mobile=re.sub(r"\D","",profile.get("mobile",""))
            safe_sub=re.sub(r"[^A-Za-z0-9_-]+","_",subject_var.get()).strip("_")
            base=f"Class_{cls}_{safe_sub}_{student}"+(f"_{mobile}" if mobile else "")
            path=filedialog.asksaveasfilename(defaultextension=".pdf",initialfile=base+".pdf",
                filetypes=[("PDF document","*.pdf"),("Word document","*.docx"),("Text file","*.txt"),("Markdown","*.md")])
            if not path:return
            ext=Path(path).suffix.lower()
            try:
                if ext==".pdf":
                    try:
                        from reportlab.lib.pagesizes import A4
                        from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer
                        from reportlab.lib.styles import getSampleStyleSheet,ParagraphStyle
                        from reportlab.lib import colors
                        from xml.sax.saxutils import escape
                    except ImportError:
                        raise RuntimeError("Install PDF export package: python -m pip install reportlab")
                    doc=SimpleDocTemplate(path,pagesize=A4,rightMargin=42,leftMargin=42,topMargin=42,bottomMargin=42)
                    styles=getSampleStyleSheet(); body=ParagraphStyle("BodyCustom",parent=styles["BodyText"],fontName="Helvetica",fontSize=9,leading=13,textColor=colors.HexColor("#15233F"))
                    story=[]
                    for line in content.splitlines():
                        line=line.strip()
                        if not line: story.append(Spacer(1,5)); continue
                        safe_line=line.replace("•", "-").replace("—", "-").replace("–", "-").replace("→", "->")
                        safe_line=safe_line.encode("latin-1", "replace").decode("latin-1")
                        story.append(Paragraph(escape(safe_line),body))
                    doc.build(story)
                elif ext==".docx":
                    from docx import Document
                    doc=Document()
                    for line in content.splitlines(): doc.add_paragraph(line)
                    doc.save(path)
                else:
                    Path(path).write_text(content,encoding="utf-8")
                messagebox.showinfo("Export complete",f"Notes exported:\n{path}")
            except ImportError as exc:
                messagebox.showerror("Export dependency missing",f"{exc}\nInstall required package and try again.")
            except Exception as exc:
                messagebox.showerror("Export failed",str(exc))
        actionrow=tk.Frame(notes_panel,bg=PANEL); actionrow.pack(fill="x",padx=14,pady=10)
        self.action_button(actionrow,"⚡ Generate Short Notes",generate,BLUE).pack(side="left",padx=4)
        self.action_button(actionrow,"Export PDF / DOCX / TXT",export_notes,GREEN).pack(side="left",padx=4)
        self.action_button(actionrow,"Share to Class WhatsApp",lambda:self.show_page("Class WhatsApp Share"),PURPLE).pack(side="left",padx=4)

    def teacher_assistant_page(self):
        p = self.page_container()
        self.page_title(
            p,
            "Teacher AI Assistant • Topic Notes, MCQ & Test Generator",
            "Select Class & Subject, type any topic, and generate ready-to-teach AI notes, MCQ sets with answer keys, or full question papers—no textbook PDF needed."
        )
        self.selector_bar(p)

        board = self.data["profile"].get("board", "CBSE / NCERT")
        cls = str(self.data["profile"].get("class", "12"))
        exam = self.data["profile"].get("exam", "NEET")
        subjects = current_subjects(board, cls)
        for s in EXAM_SUBJECTS.get(exam, []):
            if s not in subjects and exam != "None / School only":
                subjects.append(s)

        # --- CONFIGURATION CARD ---
        cfg = card(
            p,
            "1. CLASS, SUBJECT & TOPIC INPUT",
            "Enter any topic or chapter name. Works immediately with Gemini AI (or generates an instant structured offline template if no API key is set).",
            CYAN,
        )
        cfg.pack(fill="x", padx=10, pady=6)

        grid = tk.Frame(cfg, bg=PANEL)
        grid.pack(fill="x", padx=14, pady=(0, 10))

        tk.Label(grid, text="Subject:", bg=PANEL, fg=WHITE, font=("Segoe UI", 10, "bold")).grid(row=0, column=0, sticky="w", pady=5)
        subj_var = tk.StringVar(value=(subjects[0] if subjects else "Science"))
        subj_cb = ttk.Combobox(grid, textvariable=subj_var, values=subjects, state="normal", width=26)
        subj_cb.grid(row=0, column=1, sticky="w", padx=8, pady=5)

        tk.Label(grid, text="Difficulty / Level:", bg=PANEL, fg=WHITE, font=("Segoe UI", 10, "bold")).grid(row=0, column=2, sticky="w", padx=(16, 0), pady=5)
        diff_var = tk.StringVar(value="Board Exam Standard")
        ttk.Combobox(
            grid,
            textvariable=diff_var,
            values=["Easy / Foundation", "Board Exam Standard", "HOTS / Conceptual", "Competitive (NEET / JEE / CET)"],
            state="readonly",
            width=26,
        ).grid(row=0, column=3, sticky="w", padx=8, pady=5)

        tk.Label(grid, text="Topic / Chapter:", bg=PANEL, fg=WHITE, font=("Segoe UI", 10, "bold")).grid(row=1, column=0, sticky="w", pady=5)
        topic_entry = tk.Entry(grid, bg="#EAF1FF", fg="#10234B", relief="flat", font=("Segoe UI", 11))
        topic_entry.grid(row=1, column=1, columnspan=3, sticky="ew", padx=8, pady=5, ipady=7)
        topic_entry.insert(0, "Photosynthesis in Higher Plants")

        tk.Label(grid, text="MCQ Count:", bg=PANEL, fg=WHITE, font=("Segoe UI", 10, "bold")).grid(row=2, column=0, sticky="w", pady=5)
        mcq_count_var = tk.StringVar(value="10")
        ttk.Combobox(
            grid,
            textvariable=mcq_count_var,
            values=["5", "10", "15", "20", "30"],
            state="readonly",
            width=10,
        ).grid(row=2, column=1, sticky="w", padx=8, pady=5)

        tk.Label(grid, text="Notes Depth:", bg=PANEL, fg=WHITE, font=("Segoe UI", 10, "bold")).grid(row=2, column=2, sticky="w", padx=(16, 0), pady=5)
        notes_style_var = tk.StringVar(value="Complete Classroom Notes + Key Points")
        ttk.Combobox(
            grid,
            textvariable=notes_style_var,
            values=[
                "Quick 1-Page Revision Notes",
                "Complete Classroom Notes + Key Points",
                "Board Exam Q&A (2, 3 & 5 Marks)",
                "Blackboard Teaching Outline & Examples",
            ],
            state="readonly",
            width=34,
        ).grid(row=2, column=3, sticky="w", padx=8, pady=5)

        grid.grid_columnconfigure(1, weight=1)
        grid.grid_columnconfigure(3, weight=1)

        include_ans_var = tk.BooleanVar(value=True)
        tk.Checkbutton(
            cfg,
            text="Include Answer Key & Step-by-Step Explanations at the end (uncheck for student test paper)",
            variable=include_ans_var,
            bg=PANEL,
            fg=CYAN,
            selectcolor="#17376F",
            activebackground=PANEL,
            activeforeground=CYAN,
            font=("Segoe UI", 9, "bold"),
        ).pack(anchor="w", padx=14, pady=(0, 8))

        # --- OUTPUT AREA ---
        out_card = card(
            p,
            "2. AI GENERATED TEACHING MATERIAL (EDITABLE)",
            "Review or edit the generated notes/MCQs below, then export as PDF / DOCX / TXT, save to Lesson Library, or share on Class WhatsApp.",
            PURPLE,
        )
        out_card.pack(fill="both", expand=True, padx=10, pady=6)

        out_frame = tk.Frame(out_card, bg=PANEL)
        out_frame.pack(fill="both", expand=True, padx=14, pady=6)
        output = tk.Text(out_frame, bg="#081A40", fg=WHITE, insertbackground=WHITE, wrap="word", relief="flat", height=20, padx=14, pady=12, font=("Segoe UI", 10))
        sc = ttk.Scrollbar(out_frame, orient="vertical", command=output.yview)
        output.configure(yscrollcommand=sc.set)
        output.pack(side="left", fill="both", expand=True)
        sc.pack(side="right", fill="y")
        output.insert("1.0", "Enter a Topic above and click 'Generate Topic Notes', 'Generate MCQ Test', or 'Generate Complete Teaching Pack (Notes + MCQs)'.")

        status_lbl = tk.Label(out_card, text="● Ready", bg=PANEL, fg=GREEN, font=("Segoe UI", 9, "bold"))
        status_lbl.pack(anchor="w", padx=14, pady=(2, 4))

        def set_buttons_state(state_str):
            for b in (btn_notes, btn_mcq, btn_pack):
                b.configure(state=state_str)

        def run_teacher_ai(mode):
            topic = topic_entry.get().strip()
            subj = subj_var.get().strip() or "General"
            if not topic:
                messagebox.showwarning("Topic required", "Please enter a topic or chapter name first.")
                return

            cur_board = self.data["profile"].get("board", "CBSE / NCERT")
            cur_cls = str(self.data["profile"].get("class", "12"))
            cur_exam = self.data["profile"].get("exam", "NEET")
            diff = diff_var.get()
            n_mcq = mcq_count_var.get()
            n_style = notes_style_var.get()
            with_ans = include_ans_var.get()
            api_key = self.data["profile"].get("api_key") or os.getenv("GEMINI_API_KEY", "")

            if not api_key:
                offline_text = self._offline_teacher_template(
                    cur_board, cur_cls, subj, topic, mode, n_mcq, n_style, diff, with_ans
                )
                output.delete("1.0", "end")
                output.insert("1.0", offline_text)
                self.data["last_notes"] = {
                    "content": offline_text,
                    "class": cur_cls,
                    "board": cur_board,
                    "subject": subj,
                    "saved_at": datetime.now().isoformat(),
                }
                save_data()
                status_lbl.configure(
                    text="● Generated offline structured template (Add Gemini API key in Settings for full AI content)",
                    fg=ORANGE,
                )
                return

            if mode == "notes":
                task_instruction = (
                    f"Generate comprehensive, teacher-ready classroom notes in the style: '{n_style}'. "
                    "Structure clearly with:\n"
                    "1. Learning Objectives (3 bullet points)\n"
                    "2. Topic Overview & Core Explanation (clear, student-friendly paragraphs)\n"
                    "3. Key Definitions, Laws & Important Terms\n"
                    "4. Formulas / Equations / Dates / Diagrams-in-Text (if applicable)\n"
                    "5. Worked Examples / Classroom Illustrations\n"
                    "6. Common Student Misconceptions & Exam Tips\n"
                    "7. 5-Line Quick Board Summary"
                )
            elif mode == "mcq":
                ans_rule = (
                    "At the end, provide a clearly separated 'ANSWER KEY & EXPLANATIONS' section with the correct option and a 1-2 line explanation for every question."
                    if with_ans
                    else "Do NOT include the answers or explanations—format this strictly as a clean printable student question paper."
                )
                task_instruction = (
                    f"Generate {n_mcq} high-quality Multiple Choice Questions (MCQs) on this topic at '{diff}' difficulty level. "
                    "Number questions Q1 to Q" + n_mcq + ". Each question must have 4 distinct options labeled (A), (B), (C), (D). "
                    "Include a balanced mix of conceptual, application, and assertion-reason / analytical questions appropriate for the class. "
                    + ans_rule
                )
            else:
                ans_rule = (
                    "Include a clearly separated 'ANSWER KEY & SOLUTIONS' section at the very end."
                    if with_ans
                    else "Omit answers at the end so the questions can be handed directly to students."
                )
                task_instruction = (
                    f"Create a COMPLETE TEACHING PACK containing:\n"
                    f"PART A — CLASSROOM NOTES ({n_style}): Learning objectives, clear concept explanation, key definitions, formulas/examples, and quick revision summary.\n"
                    f"PART B — PRACTICE WORKSHEET ({n_mcq} MCQs + 3 Short Answer Questions at '{diff}' level): Numbered questions with options (A)-(D) for MCQs.\n"
                    + ans_rule
                )

            prompt = (
                f"You are an expert school & competitive exam teacher preparing material for {cur_board}, Class {cur_cls} (Exam focus: {cur_exam}).\n"
                f"Subject: {subj}\n"
                f"Topic: {topic}\n"
                f"Difficulty: {diff}\n\n"
                f"{task_instruction}\n\n"
                "Keep formatting clean plain text with clear headings and bullet points so it exports cleanly to PDF/Word and copies well to WhatsApp."
            )

            set_buttons_state("disabled")
            status_lbl.configure(text=f"⏳ Generating {mode.upper()} for '{topic}' (Class {cur_cls} {subj})...", fg=CYAN)
            output.delete("1.0", "end")
            output.insert("1.0", f"Generating {mode} for Class {cur_cls} • {subj} • {topic}...\nPlease wait a few seconds.")

            def worker():
                answer = self.call_gemini(api_key, prompt)
                header_block = (
                    f"{cur_board.upper()}  |  CLASS {cur_cls}  |  {subj.upper()}\n"
                    f"TOPIC: {topic}\n"
                    f"Difficulty: {diff}  |  Generated: {datetime.now().strftime('%d %b %Y %H:%M')}\n"
                    + "=" * 68 + "\n\n"
                )
                final_text = header_block + answer

                def finish():
                    output.delete("1.0", "end")
                    output.insert("1.0", final_text)
                    self.data["last_notes"] = {
                        "content": final_text,
                        "class": cur_cls,
                        "board": cur_board,
                        "subject": subj,
                        "saved_at": datetime.now().isoformat(),
                    }
                    save_data()
                    set_buttons_state("normal")
                    status_lbl.configure(text=f"● Ready • Generated {mode} for '{topic}'", fg=GREEN)
                    self.footer_label.configure(text=f"● Teacher AI generated {mode} for Class {cur_cls} {subj}: {topic}")

                self.after(0, finish)

            threading.Thread(target=worker, daemon=True).start()

        def save_to_library():
            content = output.get("1.0", "end").strip()
            topic = topic_entry.get().strip() or "AI Topic Notes"
            subj = subj_var.get().strip() or "General"
            cur_board = self.data["profile"].get("board", "CBSE / NCERT")
            cur_cls = str(self.data["profile"].get("class", "12"))
            if not content or content.startswith("Enter a Topic") or content.startswith("Generating "):
                messagebox.showinfo("Nothing to save", "Generate notes or MCQs first.")
                return
            self.data.setdefault("lesson_library", []).append({
                "id": f"teacher-ai-{int(datetime.now().timestamp() * 1000)}",
                "board": cur_board,
                "class": cur_cls,
                "subject": subj,
                "name": topic[:180],
                "source_file": "Teacher AI Assistant",
                "text": content[:120000],
                "created": datetime.now().isoformat(),
                "import_method": "teacher_ai_generated",
            })
            save_data()
            messagebox.showinfo("Saved", f"Saved '{topic}' under {cur_board} → Class {cur_cls} → {subj} in Lesson Library.")

        def export_teacher_doc():
            content = output.get("1.0", "end").strip()
            if not content or content.startswith("Enter a Topic") or content.startswith("Generating "):
                messagebox.showinfo("Nothing to export", "Generate notes or MCQs first.")
                return
            cur_cls = str(self.data["profile"].get("class", "12"))
            safe_sub = re.sub(r"[^A-Za-z0-9_-]+", "_", subj_var.get()).strip("_") or "Subject"
            safe_top = re.sub(r"[^A-Za-z0-9_-]+", "_", topic_entry.get()).strip("_")[:35] or "Topic"
            base = f"Class_{cur_cls}_{safe_sub}_{safe_top}"
            path = filedialog.asksaveasfilename(
                defaultextension=".pdf",
                initialfile=base + ".pdf",
                filetypes=[("PDF document", "*.pdf"), ("Word document", "*.docx"), ("Text file", "*.txt"), ("Markdown", "*.md")],
            )
            if not path:
                return
            ext = Path(path).suffix.lower()
            try:
                if ext == ".pdf":
                    try:
                        from reportlab.lib.pagesizes import A4
                        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
                        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
                        from reportlab.lib import colors
                        from xml.sax.saxutils import escape
                    except ImportError:
                        raise RuntimeError("Install PDF export package: python -m pip install reportlab")
                    doc = SimpleDocTemplate(path, pagesize=A4, rightMargin=42, leftMargin=42, topMargin=42, bottomMargin=42)
                    styles = getSampleStyleSheet()
                    body = ParagraphStyle("TeacherBody", parent=styles["BodyText"], fontName="Helvetica", fontSize=10, leading=14, textColor=colors.HexColor("#15233F"))
                    story = []
                    for line in content.splitlines():
                        line = line.strip()
                        if not line:
                            story.append(Spacer(1, 6))
                            continue
                        safe_line = line.replace("•", "-").replace("—", "-").replace("–", "-").replace("→", "->")
                        safe_line = safe_line.encode("latin-1", "replace").decode("latin-1")
                        story.append(Paragraph(escape(safe_line), body))
                    doc.build(story)
                elif ext == ".docx":
                    from docx import Document
                    doc = Document()
                    for line in content.splitlines():
                        doc.add_paragraph(line)
                    doc.save(path)
                else:
                    Path(path).write_text(content, encoding="utf-8")
                messagebox.showinfo("Exported", f"Teaching material saved to:\n{path}")
            except Exception as exc:
                messagebox.showerror("Export failed", str(exc))

        def copy_to_clipboard():
            content = output.get("1.0", "end").strip()
            if content:
                self.clipboard_clear()
                self.clipboard_append(content)
                status_lbl.configure(text="● Copied to clipboard! Ready to paste anywhere.", fg=CYAN)

        gen_bar = tk.Frame(cfg, bg=PANEL)
        gen_bar.pack(fill="x", padx=14, pady=(2, 12))
        btn_notes = self.action_button(gen_bar, "📝 Generate Topic Notes", lambda: run_teacher_ai("notes"), BLUE)
        btn_notes.pack(side="left", padx=4)
        btn_mcq = self.action_button(gen_bar, "❓ Generate MCQ Test", lambda: run_teacher_ai("mcq"), PURPLE)
        btn_mcq.pack(side="left", padx=4)
        btn_pack = self.action_button(gen_bar, "⚡ Generate Full Teaching Pack (Notes + MCQs)", lambda: run_teacher_ai("pack"), GREEN)
        btn_pack.pack(side="left", padx=4)

        exp_bar = tk.Frame(out_card, bg=PANEL)
        exp_bar.pack(fill="x", padx=14, pady=(4, 12))
        self.action_button(exp_bar, "💾 Save to Lesson Library", save_to_library, BLUE).pack(side="left", padx=4)
        self.action_button(exp_bar, "📄 Export PDF / DOCX / TXT", export_teacher_doc, GREEN).pack(side="left", padx=4)
        self.action_button(exp_bar, "📋 Copy Text", copy_to_clipboard, PANEL2).pack(side="left", padx=4)
        self.action_button(exp_bar, "💬 Share on Class WhatsApp", lambda: self.show_page("Class WhatsApp Share"), ORANGE).pack(side="left", padx=4)

    def _offline_teacher_template(self, board, cls, subj, topic, mode, n_mcq, n_style, diff, with_ans):
        header = (
            f"{board.upper()}  |  CLASS {cls}  |  {subj.upper()}\n"
            f"TOPIC: {topic}  ({diff})\n"
            + "=" * 68 + "\n"
            "[Offline Worksheet Template — Add your Gemini API key in Settings to auto-fill full AI notes & MCQs]\n\n"
        )
        notes_part = (
            f"CLASSROOM NOTES ({n_style})\n"
            f"1. Learning Objectives for {topic}:\n"
            f"   - Define key terms and fundamental concepts of {topic}.\n"
            f"   - Explain the core mechanism / rules / principles with examples.\n"
            f"   - Solve standard {board} Class {cls} questions on {topic}.\n\n"
            f"2. Key Concepts & Definitions:\n"
            f"   - Concept 1: [Add definition / rule]\n"
            f"   - Concept 2: [Add formula / law]\n\n"
            f"3. Classroom Examples & Board Summary:\n"
            f"   - Example 1: [Worked example]\n"
            f"   - Summary: Key takeaways for quick student revision.\n\n"
        )
        mcq_lines = [f"MULTIPLE CHOICE QUESTIONS ({n_mcq} Questions — {diff})"]
        for i in range(1, int(n_mcq) + 1):
            mcq_lines.append(
                f"Q{i}. [Question {i} on {topic}]\n"
                f"    (A) Option A    (B) Option B    (C) Option C    (D) Option D"
            )
        if with_ans:
            mcq_lines.append("\nANSWER KEY:\n" + "  ".join(f"Q{i}: [ ]" for i in range(1, int(n_mcq) + 1)))
        mcq_part = "\n".join(mcq_lines)

        if mode == "notes":
            return header + notes_part
        if mode == "mcq":
            return header + mcq_part
        return header + notes_part + "\n" + "-" * 68 + "\n\n" + mcq_part

    def assistant_hub_page(self):
        p = self.page_container()
        self.page_title(
            p,
            "Subject & PDF Extraction Assistant",
            "Fast, non-blocking assistant: extract subjects for all classes via text command OR auto-extract PDFs with subject detection."
        )
        self.selector_bar(p)

        # --- SECTION A: ONLINE COMMAND SUBJECT EXTRACTOR ---
        cmd_card = card(
            p,
            "1. COMMAND ASSISTANT • AUTO-EXTRACT & UPLOAD SUBJECTS FOR ALL CLASSES",
            "Type a command (e.g., 'extract subjects for all classes', 'get class 1 to 12 karnataka subjects', 'fetch class 11 12 science'). Runs in parallel threads so the UI stays instant.",
            CYAN,
        )
        cmd_card.pack(fill="x", padx=10, pady=6)

        cmd_row = tk.Frame(cmd_card, bg=PANEL)
        cmd_row.pack(fill="x", padx=14, pady=(0, 8))
        cmd_entry = tk.Entry(cmd_row, bg="#EAF1FF", fg="#10234B", relief="flat", font=("Segoe UI", 11))
        cmd_entry.pack(side="left", fill="x", expand=True, ipady=7, padx=(0, 8))
        cmd_entry.insert(0, "extract subjects for all classes")

        presets = tk.Frame(cmd_card, bg=PANEL)
        presets.pack(fill="x", padx=14, pady=(0, 8))
        for sample in [
            "extract subjects for all classes",
            "extract subjects for all classes cbse",
            "extract subjects for all classes karnataka",
            "get class 11 and 12 science subjects",
            "get class 11 and 12 commerce subjects",
        ]:
            tk.Button(
                presets,
                text=sample,
                command=lambda s=sample: (cmd_entry.delete(0, "end"), cmd_entry.insert(0, s)),
                bg=PANEL2,
                fg=CYAN,
                relief="flat",
                bd=0,
                padx=8,
                pady=4,
                font=("Segoe UI", 8, "bold"),
                cursor="hand2",
            ).pack(side="left", padx=3, pady=2)

        cmd_log = tk.Text(cmd_card, bg="#081A40", fg=WHITE, height=7, wrap="word", relief="flat", padx=12, pady=8)
        cmd_log.pack(fill="x", padx=14, pady=(0, 8))
        cmd_log.insert("1.0", "Ready. Enter a command above and click 'Run Command & Upload Subjects'.\n")

        def log_cmd(text):
            cmd_log.insert("end", text + "\n")
            cmd_log.see("end")

        def run_subject_command(_=None):
            raw = cmd_entry.get().strip()
            if not raw:
                messagebox.showwarning("Command required", "Type a command such as 'extract subjects for all classes'.")
                return
            run_cmd_btn.configure(state="disabled", text="⏳ Extracting...")
            log_cmd(f">>> Command: {raw}")

            def worker():
                low = raw.lower()
                if "karnataka" in low or "ktbs" in low or "puc" in low:
                    boards = ["Karnataka State Board"]
                elif "cbse" in low or "ncert" in low:
                    boards = ["CBSE / NCERT"]
                elif "both" in low or "all board" in low or "all classes" in low:
                    boards = list(SUBJECTS.keys())
                else:
                    boards = [self.data["profile"].get("board", "CBSE / NCERT")]

                classes = set()
                for m in re.finditer(r"\b(1[0-2]|[1-9])\s*(?:to|-|–)\s*(1[0-2]|[1-9])\b", low):
                    a, b = int(m.group(1)), int(m.group(2))
                    for c in range(min(a, b), max(a, b) + 1):
                        classes.add(str(c))
                for m in re.finditer(r"\b(?:class|grade|std|standard)\s*(1[0-2]|[1-9])\b", low):
                    classes.add(str(int(m.group(1))))
                if not classes:
                    for tok in re.findall(r"\b(?:1[0-2]|[1-9])\b", low):
                        classes.add(tok)
                if not classes or "all class" in low or "all classes" in low:
                    classes = {str(i) for i in range(1, 13)}

                ordered_classes = sorted(classes, key=int)
                tasks = [(b, c) for b in boards for c in ordered_classes]
                results = {}

                with ThreadPoolExecutor(max_workers=8) as pool:
                    fut_map = {
                        pool.submit(self._fetch_subjects_fast, b, c, low): (b, c)
                        for b, c in tasks
                    }
                    for fut in as_completed(fut_map):
                        b, c = fut_map[fut]
                        try:
                            subs = fut.result()
                        except Exception:
                            subs = list(SUBJECTS.get(b, SUBJECTS["CBSE / NCERT"]).get(c, []))
                        results[(b, c)] = subs

                for (b, c), subs in sorted(results.items(), key=lambda x: (x[0][0], int(x[0][1]))):
                    self.data.setdefault("custom_subjects", {})[f"{b}|{c}"] = subs

                save_data()

                def finish():
                    for (b, c), subs in sorted(results.items(), key=lambda x: (x[0][0], int(x[0][1]))):
                        log_cmd(f"[UPLOADED] {b} | Class {c} ({len(subs)}): {', '.join(subs)}")
                    log_cmd(f"Done! Updated {len(results)} class subject lists instantly.")
                    run_cmd_btn.configure(state="normal", text="⚡ Run Command & Upload Subjects")
                    self.footer_label.configure(text=f"● Subjects updated for {len(results)} class configurations")

                self.after(0, finish)

            threading.Thread(target=worker, daemon=True).start()

        cmd_entry.bind("<Return>", run_subject_command)
        cmd_btns = tk.Frame(cmd_card, bg=PANEL)
        cmd_btns.pack(fill="x", padx=14, pady=(0, 12))
        run_cmd_btn = self.action_button(cmd_btns, "⚡ Run Command & Upload Subjects", run_subject_command, GREEN)
        run_cmd_btn.pack(side="left", padx=4)

        # --- SECTION B: AUTO-SUBJECT & LESSON PDF EXTRACTOR ---
        pdf_card = card(
            p,
            "2. SMART PDF LESSON ASSISTANT • AUTO-DETECT SUBJECT & EXTRACT LESSONS",
            "Select Class & Curriculum (or let it auto-detect), then pick one or more PDFs. Extracts chapters in parallel and uploads subjects & lessons directly.",
            PURPLE,
        )
        pdf_card.pack(fill="x", padx=10, pady=6)

        opts = tk.Frame(pdf_card, bg=PANEL)
        opts.pack(fill="x", padx=14, pady=(0, 8))
        auto_subj_var = tk.BooleanVar(value=True)
        sync_prog_var = tk.BooleanVar(value=True)

        tk.Checkbutton(
            opts,
            text="Auto-extract & upload Subject from each PDF",
            variable=auto_subj_var,
            bg=PANEL,
            fg=CYAN,
            selectcolor="#17376F",
            activebackground=PANEL,
            activeforeground=CYAN,
            font=("Segoe UI", 10, "bold"),
        ).pack(side="left", padx=(0, 16))

        tk.Checkbutton(
            opts,
            text="Sync lessons into 'Subjects & Chapters'",
            variable=sync_prog_var,
            bg=PANEL,
            fg=WHITE,
            selectcolor="#17376F",
            activebackground=PANEL,
            activeforeground=WHITE,
        ).pack(side="left", padx=(0, 16))

        tk.Label(opts, text="Fallback Subject:", bg=PANEL, fg=WHITE).pack(side="left", padx=(6, 4))
        cur_b = self.data["profile"].get("board", "CBSE / NCERT")
        cur_c = str(self.data["profile"].get("class", "12"))
        fallback_cb = ttk.Combobox(opts, values=current_subjects(cur_b, cur_c), state="normal", width=22)
        if fallback_cb["values"]:
            fallback_cb.set(fallback_cb["values"][0])
        fallback_cb.pack(side="left", padx=4)

        pdf_log = tk.Text(pdf_card, bg="#081A40", fg=WHITE, height=9, wrap="word", relief="flat", padx=12, pady=8)
        pdf_log.pack(fill="x", padx=14, pady=(0, 8))
        pdf_log.insert("1.0", "Select PDF files or a folder below. Extraction runs in background threads for fast response.\n")

        def log_pdf(text):
            pdf_log.insert("end", text + "\n")
            pdf_log.see("end")

        def run_pdf_batch(pdf_paths):
            try:
                import fitz  # noqa: F401
            except ImportError:
                messagebox.showerror("Missing package", "Install PyMuPDF first:\npython -m pip install pymupdf")
                return

            target_board = self.data["profile"].get("board", "CBSE / NCERT")
            target_cls = str(self.data["profile"].get("class", "12"))
            fallback_subj = fallback_cb.get().strip() or "General Studies"
            auto_detect = auto_subj_var.get()
            sync_ch = sync_prog_var.get()

            pick_files_btn.configure(state="disabled")
            pick_folder_btn.configure(state="disabled")
            log_pdf(f">>> Processing {len(pdf_paths)} PDF(s) for {target_board} | Class {target_cls}...")

            def worker():
                extracted_items = []
                skipped = []

                with ThreadPoolExecutor(max_workers=4) as pool:
                    fut_map = {
                        pool.submit(self._parse_single_pdf_fast, path, fallback_subj, auto_detect): path
                        for path in pdf_paths
                    }
                    for fut in as_completed(fut_map):
                        p_obj = fut_map[fut]
                        try:
                            subj, lessons, err = fut.result()
                            if err:
                                skipped.append(f"{Path(p_obj).name}: {err}")
                            else:
                                extracted_items.append((Path(p_obj).name, subj, lessons))
                        except Exception as exc:
                            skipped.append(f"{Path(p_obj).name}: {exc}")

                lib = self.data.setdefault("lesson_library", [])
                total_lessons = 0
                uploaded_subjects = set()
                now_ts = int(datetime.now().timestamp() * 1000)

                for f_idx, (fname, subj, lessons) in enumerate(extracted_items):
                    uploaded_subjects.add(subj)
                    key = f"{target_board}|{target_cls}"
                    cur_subs = current_subjects(target_board, target_cls)
                    if subj not in cur_subs:
                        cur_subs.append(subj)
                        self.data.setdefault("custom_subjects", {})[key] = cur_subs

                    prog_key = f"{target_board}|{target_cls}|{subj}"
                    prog_entry = self.data.setdefault("progress", {}).setdefault(prog_key, {})
                    chap_list = prog_entry.setdefault("chapters", [])
                    existing_names = {c.get("name", "").strip().lower() for c in chap_list}

                    for l_idx, (l_name, l_text) in enumerate(lessons):
                        clean_name = (l_name or Path(fname).stem)[:180]
                        lib.append({
                            "id": f"fast-pdf-{now_ts}-{f_idx}-{l_idx}",
                            "board": target_board,
                            "class": target_cls,
                            "subject": subj,
                            "name": clean_name,
                            "source_file": fname,
                            "text": l_text[:120000],
                            "created": datetime.now().isoformat(),
                            "import_method": "fast_subject_pdf_assistant",
                        })
                        total_lessons += 1
                        if sync_ch and clean_name.lower() not in existing_names:
                            chap_list.append({"name": clean_name, "done": False})
                            existing_names.add(clean_name.lower())

                    if sync_ch:
                        prog_entry["chapters_done"] = sum(1 for c in chap_list if c.get("done"))

                save_data()

                def finish():
                    for fname, subj, lessons in extracted_items:
                        log_pdf(f"[OK] {fname} -> Subject '{subj}' ({len(lessons)} lesson(s) uploaded)")
                    for s_msg in skipped:
                        log_pdf(f"[SKIP] {s_msg}")
                    sub_str = ", ".join(sorted(uploaded_subjects)) if uploaded_subjects else "None"
                    log_pdf(f"Completed! {total_lessons} lesson(s) saved under Class {target_cls} ({sub_str}).")
                    pick_files_btn.configure(state="normal")
                    pick_folder_btn.configure(state="normal")
                    self.footer_label.configure(text=f"● Extracted {total_lessons} lessons into Class {target_cls}")

                self.after(0, finish)

            threading.Thread(target=worker, daemon=True).start()

        def choose_pdfs():
            paths = filedialog.askopenfilenames(
                title="Select PDF files",
                filetypes=[("PDF files", "*.pdf")],
            )
            if paths:
                run_pdf_batch(list(paths))

        def choose_pdf_folder():
            folder = filedialog.askdirectory(title="Select folder containing PDFs")
            if not folder:
                return
            pdfs = sorted(Path(folder).glob("*.pdf"))
            if not pdfs:
                messagebox.showinfo("No PDFs", "No PDF files found in that folder.")
                return
            run_pdf_batch(pdfs)

        pdf_btns = tk.Frame(pdf_card, bg=PANEL)
        pdf_btns.pack(fill="x", padx=14, pady=(0, 12))
        pick_files_btn = self.action_button(pdf_btns, "📄 Select PDFs & Auto-Extract", choose_pdfs, BLUE)
        pick_files_btn.pack(side="left", padx=4)
        pick_folder_btn = self.action_button(pdf_btns, "📁 Select Folder & Auto-Extract", choose_pdf_folder, PURPLE)
        pick_folder_btn.pack(side="left", padx=4)
        self.action_button(pdf_btns, "📝 Open Notes & Summary", lambda: self.show_page("Notes & Summary"), GREEN).pack(side="left", padx=4)

    def _fetch_subjects_fast(self, board, cls_str, low_cmd):
        extracted = []
        q = f"{board} Class {cls_str} subjects"
        try:
            url = (
                "https://en.wikipedia.org/w/api.php?action=query&list=search&srsearch="
                + urllib.parse.quote(q)
                + "&format=json&srlimit=1"
            )
            req = urllib.request.Request(url, headers={"User-Agent": "AIStudySupporter/1.0"})
            with urllib.request.urlopen(req, timeout=2.5) as resp:
                payload = json.loads(resp.read().decode("utf-8", errors="replace"))
            snippets = " ".join(
                re.sub(r"<[^>]+>", " ", item.get("snippet", ""))
                for item in payload.get("query", {}).get("search", [])
            ).lower()
            known_pool = [
                "English", "Hindi", "Kannada", "Sanskrit", "Mathematics",
                "Environmental Studies", "Science", "Social Science",
                "Physics", "Chemistry", "Biology", "Computer Science",
                "Information Technology", "Artificial Intelligence",
                "Accountancy", "Business Studies", "Economics",
                "Statistics", "Psychology", "Physical Education",
            ]
            for subj in known_pool:
                if subj.lower() in snippets and subj not in extracted:
                    extracted.append(subj)
        except Exception:
            pass

        base_list = list(SUBJECTS.get(board, SUBJECTS["CBSE / NCERT"]).get(cls_str, []))
        for s in base_list:
            if s not in extracted:
                extracted.append(s)

        if int(cls_str) >= 11:
            if "commerce" in low_cmd and "science" not in low_cmd:
                keep = {"English", "Kannada", "Accountancy", "Business Studies", "Economics", "Statistics", "Computer Science", "Informatics Practices"}
                filtered = [s for s in extracted if s in keep]
                if filtered:
                    extracted = filtered
            elif "science" in low_cmd and "commerce" not in low_cmd:
                keep = {"English", "Kannada", "Physics", "Chemistry", "Mathematics", "Biology", "Computer Science", "Physical Education"}
                filtered = [s for s in extracted if s in keep]
                if filtered:
                    extracted = filtered

        return extracted

    def _parse_single_pdf_fast(self, pdf_path, fallback_subj, auto_detect):
        import fitz

        doc = fitz.open(str(pdf_path))
        try:
            pages = [pg.get_text("text") for pg in doc]
        finally:
            doc.close()

        if not any(p.strip() for p in pages):
            return fallback_subj, [], "Scanned/image-only PDF (no selectable text)"

        subj = fallback_subj
        if auto_detect:
            sample = (Path(pdf_path).stem + "\n" + "\n".join(pages[:3]))[:5000]
            m_exp = re.search(r"(?:^|\n)\s*(?:subject|विषಯ|ವಿಷಯ)\s*[:\-–]\s*([A-Za-z][A-Za-z &/+-]{1,40})", sample, re.I)
            if m_exp:
                cand = re.split(r"[\r\n|•]", m_exp.group(1))[0].strip(" -:")
                if 2 <= len(cand) <= 40:
                    subj = cand.title()
            else:
                low = sample.lower()
                rules = [
                    ("Environmental Studies", r"\benvironmental studies\b|\bevs\b"),
                    ("Social Science", r"\bsocial science\b|\bsocial studies\b|\bhistory\b|\bgeography\b|\bcivics\b"),
                    ("Computer Science", r"\bcomputer science\b|\binformatics practices\b|\bcomputer studies\b|\bpython\b"),
                    ("Business Studies", r"\bbusiness studies\b"),
                    ("Accountancy", r"\baccountancy\b"),
                    ("Economics", r"\beconomics\b"),
                    ("Mathematics", r"\bmathematics\b|\bmaths\b|\bmath magic\b|\bganit\b"),
                    ("Physics", r"\bphysics\b|\bkinematics\b|\bthermodynamics\b"),
                    ("Chemistry", r"\bchemistry\b|\borganic chemistry\b"),
                    ("Biology", r"\bbiology\b|\bbotany\b|\bzoology\b"),
                    ("Science", r"\bscience\b|\bvigyan\b"),
                    ("Kannada", r"\bkannada\b|ಕನ್ನಡ"),
                    ("Hindi", r"\bhindi\b|\bvasant\b|\brimjhim\b"),
                    ("English", r"\benglish\b|\bhoneycomb\b|\bhoneydew\b|\bmarigold\b|\bpoorvi\b|\bflamingo\b"),
                ]
                for s_name, pat in rules:
                    if re.search(pat, low):
                        subj = s_name
                        break

        chapter_re = re.compile(
            r"^\s*(?:chapter|lesson|unit|topic|ಪಾಠ)\s*(?:no\.?\s*)?([0-9]{1,2})?\s*[:.\-–]?\s*(.*)$",
            re.I,
        )
        lessons = []
        cur_name = Path(pdf_path).stem
        cur_pages = []

        for page_no, page_text in enumerate(pages, 1):
            if not page_text.strip():
                continue
            heading = None
            for ln in [x.strip() for x in page_text.splitlines() if x.strip()][:12]:
                m = chapter_re.match(ln)
                if m and (m.group(1) or m.group(2)):
                    num = f"Chapter {m.group(1)}" if m.group(1) else ""
                    title = (m.group(2) or "").strip(" -:")
                    heading = f"{num} - {title}".strip(" -") if (num or title) else None
                    break
            if heading and cur_pages:
                lessons.append((cur_name, "\n".join(cur_pages)))
                cur_name = heading
                cur_pages = [f"[Page {page_no}]\n{page_text}"]
            else:
                cur_pages.append(f"[Page {page_no}]\n{page_text}")

        if cur_pages:
            lessons.append((cur_name, "\n".join(cur_pages)))

        return subj, lessons, None

    def master_pdf_panel(self, parent):
        panel = tk.Frame(parent, bg=PANEL, highlightbackground=CYAN, highlightthickness=1)
        panel.pack(fill="x", padx=10, pady=8)
        tk.Label(panel, text="MASTER TEXTBOOK PDF • IMPORT & ORGANISE",
                 bg=PANEL, fg=WHITE, font=("Segoe UI", 12, "bold")).pack(anchor="w", padx=14, pady=(10, 3))
        tk.Label(panel,
                 text="Upload one combined PDF. The importer extracts its pages, detects likely class / board / subject / chapter labels, and saves lesson records into the local class-wise library. Review auto-detected labels before relying on them.",
                 bg=PANEL, fg=MUTED, wraplength=1000, justify="left").pack(anchor="w", padx=14, pady=(0, 8))
        bar = tk.Frame(panel, bg=PANEL)
        bar.pack(fill="x", padx=10, pady=(0, 10))
        self.action_button(bar, "⬆ Upload Master Textbook PDF", self.import_master_textbook_pdf, BLUE).pack(side="left", padx=4)
        self.action_button(bar, "📘 Export Saved Lessons as Master PDF", self.export_textbook_library_pdf, GREEN).pack(side="left", padx=4)
        count = len(self.data.get("lesson_library", []))
        tk.Label(bar, text=f"Saved lesson records: {count}", bg=PANEL, fg=CYAN,
                 font=("Segoe UI", 9, "bold")).pack(side="left", padx=12)

    def import_master_textbook_pdf(self):
        path = filedialog.askopenfilename(title="Select combined master textbook PDF",
                                          filetypes=[("PDF textbook", "*.pdf")])
        if not path:
            return
        try:
            import fitz
        except ImportError:
            messagebox.showerror("Missing package", "Install PyMuPDF: python -m pip install pymupdf")
            return
        try:
            doc = fitz.open(path)
            pages = [pg.get_text("text") for pg in doc]
            if not any(x.strip() for x in pages):
                messagebox.showerror("No selectable text",
                    "This PDF appears to be scanned/image-only. OCR it first, then import the searchable PDF.")
                return

            def classify(text, default="Unclassified - Review"):
                t = text.lower()
                cls = None
                for pat in (r"\bclass\s*(1[0-2]|[1-9])\b", r"\bgrade\s*(1[0-2]|[1-9])\b",
                            r"\b(1[0-2]|[1-9])(?:st|nd|rd|th)?\s*(?:standard|std)\b"):
                    m = re.search(pat, t)
                    if m:
                        cls = str(int(m.group(1))); break
                if not cls and re.search(r"\b1st\s*puc|first\s*puc", t): cls = "11"
                if not cls and re.search(r"\b2nd\s*puc|second\s*puc", t): cls = "12"
                board = "Karnataka State Board" if re.search(r"karnataka|ktbs|ಕರ್ನಾಟಕ|puc", t) else "CBSE / NCERT"
                mapping = [
                    ("Mathematics", r"mathematics|maths|math magic|ganit"),
                    ("Social Science", r"social science|social studies"),
                    ("English", r"\benglish\b|honeycomb|honeydew|marigold|poorvi"),
                    ("Kannada", r"kannada|ಕನ್ನಡ"), ("Hindi", r"\bhindi\b|vasant|rimjhim"),
                    ("Physics", r"\bphysics\b"), ("Chemistry", r"\bchemistry\b"),
                    ("Biology", r"\bbiology\b|botany|zoology"), ("Science", r"\bscience\b|vigyan"),
                    ("Accountancy", r"accountancy"), ("Business Studies", r"business studies"),
                    ("Economics", r"\beconomics\b"), ("Computer Science", r"computer science|informatics practices")
                ]
                subject = next((name for name, pat in mapping if re.search(pat, t)), default)
                return cls or str(self.data.get("profile", {}).get("class", "12")), board, subject

            # The cover/title page commonly contains class and subject. Carry the
            # last confidently detected metadata forward until another title is found.
            filename = Path(path).stem
            carry_cls, carry_board, carry_subject = classify(filename)
            records, current_title, current_pages = [], filename, []
            chapter_pat = re.compile(r"^\s*(?:chapter|lesson|unit|ಪಾಠ)\s*(?:no\.?\s*)?([0-9]{1,2})?\s*[:.\-–]?\s*(.*)$", re.I)
            for page_no, page_text in enumerate(pages, 1):
                if not page_text.strip():
                    continue
                detected = classify(Path(path).stem + "\n" + page_text[:2500])
                dcls, dboard, dsubject = detected
                # Only update metadata when page text contains a meaningful marker.
                low = page_text.lower()
                if re.search(r"class\s*(1[0-2]|[1-9])|grade\s*(1[0-2]|[1-9])|puc|karnataka|ktbs|ಕರ್ನಾಟಕ", low):
                    carry_cls, carry_board = dcls, dboard
                if any(re.search(pat, low) for _, pat in [
                    ("", r"mathematics|maths|science|english|kannada|hindi|physics|chemistry|biology|social science|accountancy|economics|computer science")
                ]):
                    if dsubject != "Unclassified - Review":
                        carry_subject = dsubject
                heading = None
                for line in [x.strip() for x in page_text.splitlines() if x.strip()][:14]:
                    m = chapter_pat.match(line)
                    if m and (m.group(1) or m.group(2)):
                        heading = (("Chapter " + m.group(1) + " - ") if m.group(1) else "") + (m.group(2) or "")
                        heading = heading.strip(" -:") or f"Chapter {m.group(1)}"
                        break
                if heading and current_pages:
                    records.append((carry_cls, carry_board, carry_subject, current_title, "\n".join(current_pages)))
                    current_title, current_pages = heading, [f"[Source page {page_no}]\n{page_text}"]
                else:
                    current_pages.append(f"[Source page {page_no}]\n{page_text}")
            if current_pages:
                records.append((carry_cls, carry_board, carry_subject, current_title, "\n".join(current_pages)))

            lib = self.data.setdefault("lesson_library", [])
            added = 0
            for n, (cls, board, subject, title, body) in enumerate(records):
                if not body.strip():
                    continue
                lib.append({"id": f"master-{int(datetime.now().timestamp()*1000)}-{n}",
                            "board": board, "class": cls, "subject": subject,
                            "name": title[:180], "source_file": Path(path).name,
                            "text": body[:120000], "created": datetime.now().isoformat(),
                            "import_method": "single_master_pdf", "needs_review": subject.startswith("Unclassified")})
                added += 1
            save_data()
            messagebox.showinfo("Master PDF import complete",
                f"Imported {added} lesson/chapter sections from {Path(path).name}.\n\n"
                "Records are saved in the local lesson library. Open Subjects & Chapters / Notes & Summary, "
                "select the curriculum and class, and review the imported subject and chapter labels. "
                "Automatic classification is approximate; a PDF with no clear headings may be split imperfectly.")
        except Exception as exc:
            messagebox.showerror("Master PDF import failed", str(exc))

    def export_textbook_library_pdf(self):
        library = self.data.get("lesson_library", [])
        if not library:
            messagebox.showinfo("No textbook lessons", "Import a master textbook PDF first.")
            return
        out = filedialog.asksaveasfilename(title="Export organised textbook library",
                                           defaultextension=".pdf",
                                           initialfile="AI_STUDY_SUPPORTER_Organised_Textbooks.pdf",
                                           filetypes=[("PDF", "*.pdf")])
        if not out:
            return
        try:
            from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak
            from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
            from reportlab.lib.pagesizes import A4
            from reportlab.lib import colors
            from xml.sax.saxutils import escape
            styles = getSampleStyleSheet()
            story = [Paragraph("AI STUDY SUPPORTER - ORGANised TEXTBOOK LIBRARY", styles["Title"]),
                     Paragraph("Extracted text grouped by curriculum, class, subject and lesson.", styles["Normal"]), Spacer(1, 14)]
            ordered = sorted(library, key=lambda x: (x.get("board",""), int(x.get("class","0")) if str(x.get("class","")).isdigit() else 99,
                                                       x.get("subject",""), x.get("name","")))
            last_group = None
            for item in ordered:
                group = (item.get("board",""), item.get("class",""), item.get("subject",""))
                if group != last_group:
                    story.append(Paragraph(escape(f"{group[0]} • Class {group[1]} • {group[2]}"), styles["Heading1"]))
                    last_group = group
                story.append(Paragraph(escape(item.get("name","Lesson")), styles["Heading2"]))
                story.append(Paragraph(escape("Source: " + item.get("source_file","")), styles["Italic"]))
                body = item.get("text","")
                for chunk in [body[i:i+4500] for i in range(0, len(body), 4500)]:
                    story.append(Paragraph(escape(chunk).replace("\n","<br/>"), styles["BodyText"]))
                    story.append(Spacer(1, 8))
            SimpleDocTemplate(out, pagesize=A4, title="AI Study Supporter Organised Textbooks").build(story)
            messagebox.showinfo("Export complete", f"Saved organised extracted-text PDF:\n{out}\n\nNote: this is a text extraction export, not a layout-faithful copy of original textbook pages.")
        except Exception as exc:
            messagebox.showerror("Export failed", str(exc))

    def import_textbook_folder(self):
        folder = filedialog.askdirectory(title="Choose folder containing downloaded official textbook PDFs")
        if not folder:
            return
        pdfs = sorted(Path(folder).glob("*.pdf"))
        if not pdfs:
            messagebox.showinfo("No PDFs found", "Place downloaded textbook PDFs in this folder first.")
            return
        try:
            import fitz
        except ImportError:
            messagebox.showerror("Missing package", "Install PyMuPDF: python -m pip install pymupdf")
            return

        def detect_class(text, filename):
            sample = (filename + " " + text[:3500]).lower()
            for pat in (r"class\s*(1[0-2]|[1-9])\b", r"grade\s*(1[0-2]|[1-9])\b",
                        r"(1[0-2]|[1-9])(?:st|nd|rd|th)?\s*(?:standard|std|class)"):
                m = re.search(pat, sample)
                if m:
                    return str(int(m.group(1)))
            if re.search(r"1st\s*puc|first\s*puc", sample): return "11"
            if re.search(r"2nd\s*puc|second\s*puc", sample): return "12"
            return str(self.data.get("profile", {}).get("class", "12"))

        def detect_subject(text, filename):
            sample = (filename + " " + text[:2500]).lower()
            terms = [
                ("Mathematics", ["mathematics", "maths", "math magic", "ganit"]),
                ("Social Science", ["social science", "social studies", "history", "geography", "civics"]),
                ("English", ["english", "honeycomb", "honeydew", "marigold", "honeysuckle", "poorvi"]),
                ("Kannada", ["kannada", "ಕನ್ನಡ"]), ("Hindi", ["hindi", "vasant", "rimjhim"]),
                ("Physics", ["physics"]), ("Chemistry", ["chemistry"]), ("Biology", ["biology", "botany", "zoology"]),
                ("Science", ["science", "vigyan"]),
                ("Accountancy", ["accountancy"]), ("Business Studies", ["business studies"]),
                ("Economics", ["economics"]), ("Computer Science", ["computer science", "informatics practices"]),
            ]
            for subject, keys in terms:
                if any(k in sample for k in keys):
                    return subject
            return "Unclassified - Review"

        imported, skipped = 0, []
        for pdf_path in pdfs:
            try:
                doc = fitz.open(str(pdf_path))
                pages = [page.get_text("text") for page in doc]
                full = "\n".join(pages).strip()
                if not full:
                    skipped.append(pdf_path.name + " (no selectable text; scanned PDF needs OCR)")
                    continue
                cls = detect_class(full, pdf_path.name)
                meta = (pdf_path.name + " " + full[:2500]).lower()
                board = "Karnataka State Board" if re.search(r"karnataka|ktbs|1st puc|2nd puc|ಕರ್ನಾಟಕ", meta) else "CBSE / NCERT"
                subject = detect_subject(full, pdf_path.name)
                chapter_re = re.compile(r"^\s*(?:chapter|lesson|ಪಾಠ)\s*(?:no\.?\s*)?([0-9]{1,2})?\s*[:.\-–]?\s*(.*)$", re.I)
                chapters, current_name, current_text = [], pdf_path.stem, []
                for page_no, page_text in enumerate(pages, 1):
                    lines = [x.strip() for x in page_text.splitlines() if x.strip()]
                    heading = None
                    for line in lines[:12]:
                        m = chapter_re.match(line)
                        if m and (m.group(1) or m.group(2)):
                            heading = (("Chapter " + m.group(1) + " - ") if m.group(1) else "") + (m.group(2) or "")
                            heading = heading.strip(" -:") or ("Chapter " + m.group(1))
                            break
                    if heading and current_text:
                        chapters.append((current_name, "\n".join(current_text)))
                        current_name, current_text = heading, [f"[Source page {page_no}]\n{page_text}"]
                    else:
                        current_text.append(f"[Source page {page_no}]\n{page_text}")
                if current_text:
                    chapters.append((current_name, "\n".join(current_text)))
                for chapter_name, chapter_text in chapters:
                    chapter_text = chapter_text.strip()
                    if not chapter_text:
                        continue
                    self.data.setdefault("lesson_library", []).append({
                        "id": f"{int(datetime.now().timestamp()*1000)}-{imported}",
                        "board": board, "class": cls, "subject": subject,
                        "name": chapter_name[:180], "source_file": pdf_path.name,
                        "text": chapter_text[:120000], "created": datetime.now().isoformat(),
                        "import_method": "folder_batch",
                        "needs_review": subject.startswith("Unclassified")
                    })
                    imported += 1
                doc.close()
            except Exception as exc:
                skipped.append(f"{pdf_path.name} ({exc})")
        save_data()
        summary = (f"Imported {imported} lesson/chapter records from {len(pdfs)-len(skipped)} PDF file(s).\n\n"
                   "Records are saved locally. Auto-detection is a best-effort estimate; review board, class, "
                   "subject and chapter assignments. Scanned image-only PDFs may be skipped.")
        if skipped:
            summary += "\n\nSkipped:\n" + "\n".join(skipped[:12])
        messagebox.showinfo("Textbook batch import complete", summary)

    def extract_document_text(self, path):
        suffix = Path(path).suffix.lower()
        if suffix == ".txt":
            return Path(path).read_text(encoding="utf-8", errors="replace")
        if suffix == ".docx":
            try:
                from docx import Document
            except ImportError:
                raise RuntimeError("Install python-docx first: python -m pip install python-docx")
            doc = Document(path)
            return "\n".join(p.text for p in doc.paragraphs)
        if suffix == ".pdf":
            try:
                import fitz
            except ImportError:
                raise RuntimeError("Install PyMuPDF first: python -m pip install pymupdf")
            doc = fitz.open(path)
            chunks = []
            for page in doc:
                chunks.append(page.get_text("text"))
            return "\n".join(chunks)
        raise ValueError("Supported files are PDF, DOCX and TXT.")

    def whatsapp_page(self):
        p=self.page_container()
        self.page_title(p,"Class-wise WhatsApp & Student Contacts",
                        "Import student records from Excel/CSV, filter by class and share notes, homework or announcements.")
        intro=card(p,"CONTACT IMPORT FORMAT","Required columns: Class, Name, Mobile / ContactNo. Optional: Section, ParentMobile, WhatsAppOptIn. Importing does not message anyone.",CYAN)
        intro.pack(fill="x",padx=10,pady=6)
        toolbar=tk.Frame(intro,bg=PANEL); toolbar.pack(fill="x",padx=14,pady=(0,12))
        self.action_button(toolbar,"⬆ Import Excel / CSV",self.import_student_contacts,BLUE).pack(side="left",padx=4)
        self.action_button(toolbar,"Export Contact List",self.export_student_contacts,GREEN).pack(side="left",padx=4)
        contacts=self.data.get("students",[])
        tk.Label(intro,text=f"Saved contacts: {len(contacts)}  |  Classes: {len(set(str(x.get('class','')) for x in contacts))}",bg=PANEL,fg=WHITE,font=("Segoe UI",10,"bold")).pack(anchor="w",padx=14,pady=(0,8))

        cfg=card(p,"WHATSAPP CONNECTION","For dashboard-based automated sending, configure the official WhatsApp Business Cloud API. Personal WhatsApp Web cannot be safely or reliably auto-sent by a desktop script.",PURPLE)
        cfg.pack(fill="x",padx=10,pady=6)
        cfgrow=tk.Frame(cfg,bg=PANEL); cfgrow.pack(fill="x",padx=14,pady=(0,12))
        wa=self.data.setdefault("whatsapp",{})
        tk.Label(cfgrow,text="Phone Number ID",bg=PANEL,fg=WHITE).grid(row=0,column=0,sticky="w",pady=4)
        phoneid=tk.Entry(cfgrow,bg="#EAF1FF",fg="#10234B",relief="flat",width=34); phoneid.insert(0,wa.get("phone_number_id","")); phoneid.grid(row=0,column=1,sticky="ew",padx=8,pady=4,ipady=5)
        tk.Label(cfgrow,text="Access token",bg=PANEL,fg=WHITE).grid(row=1,column=0,sticky="w",pady=4)
        token=tk.Entry(cfgrow,bg="#EAF1FF",fg="#10234B",relief="flat",show="•",width=34); token.insert(0,wa.get("access_token","")); token.grid(row=1,column=1,sticky="ew",padx=8,pady=4,ipady=5)
        tk.Label(cfgrow,text="Graph API version",bg=PANEL,fg=WHITE).grid(row=2,column=0,sticky="w",pady=4)
        version=tk.Entry(cfgrow,bg="#EAF1FF",fg="#10234B",relief="flat",width=15); version.insert(0,wa.get("graph_version","v23.0")); version.grid(row=2,column=1,sticky="w",padx=8,pady=4,ipady=5)
        cfgrow.grid_columnconfigure(1,weight=1)
        def save_wa():
            self.data["whatsapp"]={"phone_number_id":phoneid.get().strip(),"access_token":token.get().strip(),"graph_version":version.get().strip() or "v23.0"}
            save_data(); messagebox.showinfo("Saved","WhatsApp Cloud API settings saved locally. Protect this computer because the access token is stored in the local app data file.")
        self.action_button(cfg,"Save WhatsApp API Settings",save_wa,GREEN).pack(anchor="w",padx=14,pady=(0,12))

        share=card(p,"SEND A CLASS MESSAGE","Use {name}, {class} and {section} as optional personalization tags. Only contacts marked WhatsAppOptIn=YES are eligible for Cloud API sending.",ORANGE)
        share.pack(fill="x",padx=10,pady=6)
        row=tk.Frame(share,bg=PANEL); row.pack(fill="x",padx=14,pady=6)
        tk.Label(row,text="Select class",bg=PANEL,fg=WHITE).pack(side="left")
        class_values=sorted(set(str(x.get("class","")) for x in self.data.get("students",[]) if x.get("class")),key=lambda x:(not x.isdigit(),int(x) if x.isdigit() else x))
        latest=self.data.get("last_notes",{})
        preferred=str(latest.get("class", ""))
        class_var=tk.StringVar(value=preferred if preferred in class_values else (class_values[0] if class_values else "1"))
        classbox=ttk.Combobox(row,textvariable=class_var,values=class_values,state="readonly",width=12); classbox.pack(side="left",padx=8)
        eligible=lambda:[x for x in self.data.get("students",[]) if str(x.get("class",""))==class_var.get()]
        countlabel=tk.Label(row,text="",bg=PANEL,fg=CYAN); countlabel.pack(side="left",padx=12)
        def update_count():
            allc=eligible(); yes=[x for x in allc if str(x.get("whatsapp_opt_in","NO")).upper() in ("YES","Y","TRUE","1")]
            countlabel.configure(text=f"{len(allc)} contacts • {len(yes)} opted in")
        classbox.bind("<<ComboboxSelected>>",lambda e:update_count()); update_count()
        msg=tk.Text(share,bg="#EAF1FF",fg="#10234B",height=6,wrap="word",relief="flat")
        msg.pack(fill="x",padx=14,pady=6)
        latest_content=latest.get("content", "") if str(latest.get("class", ""))==class_var.get() else ""
        default_message=("Dear {name},\nClass {class} study notes:\n\n"+latest_content) if latest_content else "Dear {name},\nClass {class} update: "
        msg.insert("1.0",default_message)
        status=tk.Label(share,text="Ready. Choose a class and enter your message.",bg=PANEL,fg=MUTED,wraplength=900,justify="left")
        status.pack(anchor="w",padx=14,pady=5)
        actions=tk.Frame(share,bg=PANEL); actions.pack(fill="x",padx=14,pady=(4,12))
        def cloud_send():
            current=self.data.get("whatsapp",{})
            if not current.get("phone_number_id") or not current.get("access_token"):
                messagebox.showwarning("WhatsApp API not configured","Save the Phone Number ID and access token first, or use Open WhatsApp Web for manual sending."); return
            recipients=[x for x in eligible() if str(x.get("whatsapp_opt_in","NO")).upper() in ("YES","Y","TRUE","1")]
            if not recipients:
                messagebox.showinfo("No eligible contacts","No contacts in this class have WhatsAppOptIn=YES."); return
            if not messagebox.askyesno("Confirm class send",f"Send this message to {len(recipients)} opted-in contacts in Class {class_var.get()}?"):
                return
            message=msg.get("1.0","end").strip()
            if not message: messagebox.showwarning("Message required","Enter a message."); return
            status.configure(text=f"Sending to {len(recipients)} opted-in contacts…")
            def worker():
                sent=0; failed=[]
                for contact in recipients:
                    number=re.sub(r"\D","",str(contact.get("mobile","")))
                    if len(number)==10: number="91"+number
                    personalized=message.replace("{name}",contact.get("name","Student")).replace("{class}",str(contact.get("class",""))).replace("{section}",contact.get("section",""))
                    chunks=[personalized[i:i+3900] for i in range(0,len(personalized),3900)] or [" "]
                    url=f"https://graph.facebook.com/{current.get('graph_version','v23.0')}/{current['phone_number_id']}/messages"
                    try:
                        for chunk in chunks:
                            payload={"messaging_product":"whatsapp","recipient_type":"individual","to":number,"type":"text","text":{"preview_url":False,"body":chunk}}
                            req=urllib.request.Request(url,data=json.dumps(payload).encode("utf-8"),headers={"Authorization":"Bearer "+current["access_token"],"Content-Type":"application/json"},method="POST")
                            with urllib.request.urlopen(req,timeout=25) as response: response.read()
                            time.sleep(0.15)
                        sent+=1
                    except Exception as exc:
                        failed.append(f"{contact.get('name')} ({number}): {exc}")
                    time.sleep(0.25)
                summary=f"Cloud API send complete. Sent: {sent}. Failed: {len(failed)}."
                if failed: summary+="\n\n"+ "\n".join(failed[:12])
                self.after(0,lambda:status.configure(text=summary))
            threading.Thread(target=worker,daemon=True).start()
        web_state={"index":0,"class":""}
        def open_web_next():
            recipients=[x for x in eligible() if x.get("mobile") and str(x.get("whatsapp_opt_in","NO")).upper() in ("YES","Y","TRUE","1")]
            if not recipients: messagebox.showinfo("No contacts","No class contacts with mobile numbers."); return
            if web_state["class"] != class_var.get():
                web_state.update({"class":class_var.get(),"index":0})
            if web_state["index"] >= len(recipients):
                messagebox.showinfo("Class queue complete","All class contacts have been opened once. Reset by changing class and selecting it again."); return
            message=msg.get("1.0","end").strip()
            if not message: messagebox.showwarning("Message required","Enter a message."); return
            contact=recipients[web_state["index"]]
            number=re.sub(r"\D","",str(contact.get("mobile","")))
            if len(number)==10:number="91"+number
            personalized=message.replace("{name}",contact.get("name","Student")).replace("{class}",str(contact.get("class",""))).replace("{section}",contact.get("section",""))
            webbrowser.open("https://wa.me/"+number+"?text="+urllib.parse.quote(personalized))
            web_state["index"]+=1
            web_button.configure(text=f"Open next WhatsApp chat ({web_state['index']}/{len(recipients)})")
        self.action_button(actions,"Send to opted-in class (Cloud API)",cloud_send,GREEN).pack(side="left",padx=4)
        web_button=self.action_button(actions,"Open next WhatsApp chat (manual)",open_web_next,BLUE)
        web_button.pack(side="left",padx=4)

        listing=card(p,"STUDENT CONTACT PREVIEW","Contact records are stored locally. Import a new Excel file to update/append records.",BLUE)
        listing.pack(fill="x",padx=10,pady=6)
        listbox=tk.Listbox(listing,height=8,bg="#081A40",fg=WHITE,selectbackground=BLUE,relief="flat")
        listbox.pack(fill="x",padx=14,pady=(0,12))
        for c in self.data.get("students",[])[:300]:
            listbox.insert("end",f"Class {c.get('class','?')} - {c.get('section','')} | {c.get('name','')} | {c.get('mobile','')} | WhatsApp opt-in: {c.get('whatsapp_opt_in','NO')}")

    def import_student_contacts(self):
        path=filedialog.askopenfilename(title="Import student contacts",filetypes=[("Excel / CSV","*.xlsx *.csv"),("Excel","*.xlsx"),("CSV","*.csv")])
        if not path:return
        try:
            rows=[]
            if Path(path).suffix.lower()==".csv":
                with open(path,"r",encoding="utf-8-sig",newline="") as f: rows=list(csv.DictReader(f))
            else:
                try: from openpyxl import load_workbook
                except ImportError: raise RuntimeError("Install Excel support: python -m pip install openpyxl")
                wb=load_workbook(path,read_only=True,data_only=True)
                ws=wb.active
                headers=[str(c.value or "").strip() for c in next(ws.iter_rows(min_row=1,max_row=1))]
                for vals in ws.iter_rows(min_row=2,values_only=True):
                    rows.append({headers[i]:vals[i] for i in range(min(len(headers),len(vals))) if headers[i]})
            def norm(k):return re.sub(r"[^a-z]","",str(k).lower())
            imported=[]; skipped=0
            def cell_text(v):
                if isinstance(v,float) and v.is_integer(): return str(int(v))
                return str(v).strip()
            for row in rows:
                d={norm(k):cell_text(v) for k,v in row.items() if k and v is not None}
                cls=next((d[k] for k in ("class","grade","standard","std") if d.get(k)),"")
                if cls.endswith(".0"): cls=cls[:-2]
                cls=re.sub(r"^class\s*","",cls,flags=re.I).strip()
                name=next((d[k] for k in ("name","studentname","student","fullname") if d.get(k)),"")
                mobile=next((d[k] for k in ("mobile","mobileno","mobilenumber","contactno","contactnumber","contact","phone","phonenumber","whatsappnumber") if d.get(k)),"")
                section=next((d[k] for k in ("section","division") if d.get(k)),"")
                parent=next((d[k] for k in ("parentmobile","parentphone","guardianmobile","fathermobile","mothermobile") if d.get(k)),"")
                opt=next((d[k] for k in ("whatsappoptin","optin","consent","whatsappconsent") if d.get(k)),"NO").upper()
                mobile=re.sub(r"\D","",mobile)
                if not cls or not name or len(mobile)<10:
                    skipped+=1; continue
                imported.append({"class":cls.replace("Class ","").strip(),"name":name,"section":section,
                                 "mobile":mobile,"parent_mobile":re.sub(r"\D","",parent),
                                 "whatsapp_opt_in":"YES" if opt in ("YES","Y","TRUE","1","OPTED IN") else "NO"})
            # Upsert by class + name + mobile, avoiding duplicate imports.
            existing=self.data.setdefault("students",[])
            index={(str(x.get("class")),str(x.get("name")).lower(),str(x.get("mobile"))):i for i,x in enumerate(existing)}
            added=0; updated=0
            for item in imported:
                key=(str(item["class"]),item["name"].lower(),item["mobile"])
                if key in index: existing[index[key]].update(item); updated+=1
                else: existing.append(item); added+=1
            save_data()
            messagebox.showinfo("Import complete",f"Imported: {len(imported)}\\nNew contacts: {added}\\nUpdated: {updated}\\nSkipped invalid rows: {skipped}")
            self.whatsapp_page()
        except Exception as exc:messagebox.showerror("Import failed",str(exc))

    def export_student_contacts(self):
        students=self.data.get("students",[])
        if not students:messagebox.showinfo("No contacts","Import an Excel or CSV contact list first.");return
        path=filedialog.asksaveasfilename(defaultextension=".xlsx",initialfile="AI_Study_Supporter_Student_Contacts.xlsx",filetypes=[("Excel","*.xlsx"),("CSV","*.csv")])
        if not path:return
        try:
            if Path(path).suffix.lower()==".csv":
                with open(path,"w",newline="",encoding="utf-8-sig") as f:
                    fields=["class","name","section","mobile","parent_mobile","whatsapp_opt_in"]
                    w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(students)
            else:
                from openpyxl import Workbook
                wb=Workbook();ws=wb.active;ws.title="Student Contacts"
                fields=["Class","Name","Section","Mobile","ParentMobile","WhatsAppOptIn"];ws.append(fields)
                for c in students:ws.append([c.get("class"),c.get("name"),c.get("section"),c.get("mobile"),c.get("parent_mobile"),c.get("whatsapp_opt_in")])
                wb.save(path)
            messagebox.showinfo("Exported",f"Contact list exported to:\\n{path}")
        except Exception as exc:messagebox.showerror("Export failed",str(exc))

    def planner_page(self):
        p = self.page_container()
        self.page_title(p, "AI Study Planner", "Generate an instant study timetable using your class, subjects, available hours and exam target.")
        self.selector_bar(p)
        form = card(p, "PLAN YOUR STUDY DAY", "Enter realistic study hours. The planner balances subjects and includes short breaks.", BLUE)
        form.pack(fill="x", padx=10, pady=5)
        controls = tk.Frame(form, bg=PANEL)
        controls.pack(fill="x", padx=14, pady=4)
        tk.Label(controls, text="Available hours today:", bg=PANEL, fg=WHITE).pack(side="left")
        hours = ttk.Combobox(controls, values=[str(i) for i in range(1, 13)], width=5, state="readonly")
        hours.set("5")
        hours.pack(side="left", padx=8)
        tk.Label(controls, text="Start time:", bg=PANEL, fg=WHITE).pack(side="left", padx=(20, 0))
        start = ttk.Combobox(controls, values=["06:00", "07:00", "08:00", "09:00", "14:00", "16:00", "17:00", "18:00"], width=8, state="readonly")
        start.set("16:00")
        start.pack(side="left", padx=8)
        tk.Label(controls, text="Target date:", bg=PANEL, fg=WHITE).pack(side="left", padx=(20, 0))
        target = tk.Entry(controls, width=13, bg="#EAF1FF", fg="#10234B", relief="flat")
        target.insert(0, (date.today() + timedelta(days=30)).isoformat())
        target.pack(side="left", padx=8, ipady=5)
        result = tk.Frame(p, bg=BG)
        result.pack(fill="x", padx=10, pady=10)

        def generate():
            for w in result.winfo_children(): w.destroy()
            board = self.data["profile"].get("board", "CBSE / NCERT")
            cls = str(self.data["profile"].get("class", "12"))
            exam = self.data["profile"].get("exam", "NEET")
            subs = current_subjects(board, cls)
            for s in EXAM_SUBJECTS.get(exam, []):
                if s not in subs and exam != "None / School only": subs.append(s)
            if not subs:
                messagebox.showwarning("No subjects", "Add subjects first in Subjects & Chapters.")
                return
            total_minutes = int(hours.get()) * 60
            start_h, start_m = map(int, start.get().split(":"))
            now = start_h * 60 + start_m
            # Allocate more time to core exam subjects; rotate the subject order daily.
            ordered = list(subs)
            if exam in ("NEET", "JEE", "CET / KCET"):
                core = EXAM_SUBJECTS[exam]
                ordered = [s for s in core if s in subs] + [s for s in subs if s not in core]
            slot_count = max(1, min(len(ordered), total_minutes // 55))
            chosen = ordered[:slot_count]
            base = total_minutes // len(chosen)
            plan = []
            for idx, subject in enumerate(chosen):
                duration = max(30, min(90, base))
                end = now + duration
                plan.append({"subject": subject, "start": f"{now//60:02d}:{now%60:02d}", "end": f"{end//60:02d}:{end%60:02d}", "minutes": duration, "task": "Study concept + solve practice questions"})
                now = end + 10
            plan_record = {"created": datetime.now().isoformat(timespec="minutes"), "class": cls, "board": board, "exam": exam, "target": target.get(), "items": plan}
            self.data.setdefault("plans", []).append(plan_record)
            save_data()
            tk.Label(result, text=f"YOUR STUDY PLAN  •  Class {cls}  •  {exam}", bg=BG, fg=CYAN, font=("Segoe UI", 15, "bold")).pack(anchor="w", pady=6)
            for item in plan:
                row = tk.Frame(result, bg=PANEL, highlightbackground=BLUE, highlightthickness=1)
                row.pack(fill="x", pady=3)
                tk.Label(row, text=f"{item['start']} – {item['end']}", bg=PANEL, fg="#8FCBFF", font=("Segoe UI", 11, "bold"), width=15).pack(side="left", padx=10, pady=10)
                tk.Label(row, text=item["subject"], bg=PANEL, fg=WHITE, font=("Segoe UI", 11, "bold")).pack(side="left", padx=8)
                tk.Label(row, text=item["task"], bg=PANEL, fg=MUTED).pack(side="left", padx=10)
            tk.Label(result, text="Take a 10-minute break between blocks. Adjust the plan to match school/coaching hours.", bg=BG, fg=MUTED).pack(anchor="w", pady=8)
            self.action_button(result, "Export Plan as CSV", lambda: self.export_plan(plan), GREEN).pack(anchor="w", pady=5)
            self.action_button(result, "Add plan sessions as tasks", lambda: self.plan_to_tasks(plan), PURPLE).pack(anchor="w", pady=5)
            if self.data["profile"].get("api_key"):
                self.action_button(result, "Ask Gemini to improve this plan", lambda: self.gemini_plan(plan, result), CYAN).pack(anchor="w", pady=5)
        self.action_button(form, "⚡ Generate My Study Plan", generate, BLUE).pack(anchor="w", padx=14, pady=12)
        tk.Label(p, text="Saved plans are stored locally. Use Progress Tracker to review your study activity.", bg=BG, fg=MUTED).pack(anchor="w", padx=12, pady=8)

    def plan_to_tasks(self, plan):
        for item in plan:
            self.data["tasks"].append({"id": datetime.now().timestamp() + len(self.data["tasks"]), "title": f"{item['subject']} study session", "details": item["task"], "priority": "Medium", "due": date.today().isoformat(), "done": False})
        save_data()
        messagebox.showinfo("Added", "Study sessions have been added to your task list.")

    def export_plan(self, plan):
        path = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV file", "*.csv")], initialfile="study_plan.csv")
        if not path: return
        with open(path, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, fieldnames=["start", "end", "subject", "minutes", "task"])
            w.writeheader()
            w.writerows(plan)
        messagebox.showinfo("Exported", f"Plan exported to:\n{path}")

    def tasks_page(self):
        p = self.page_container()
        self.page_title(p, "Daily Task Assistant", "Add, prioritize, complete, edit and delete schoolwork, homework and revision tasks.")
        toolbar = tk.Frame(p, bg=BG)
        toolbar.pack(fill="x", padx=10, pady=8)
        self.action_button(toolbar, "+ Add New Task", self.add_task, GREEN).pack(side="left", padx=4)
        self.action_button(toolbar, "Export Tasks CSV", self.export_tasks, BLUE).pack(side="left", padx=4)
        self.action_button(toolbar, "Delete Completed", self.delete_completed, RED).pack(side="left", padx=4)
        tasks = self.data.get("tasks", [])
        pending = [t for t in tasks if not t.get("done")]
        pending.sort(key=lambda t: {"High": 0, "Medium": 1, "Low": 2}.get(t.get("priority"), 3))
        self.section_label(p, f"TASKS  •  {len(pending)} pending  •  {len(tasks)-len(pending)} completed")
        for task in tasks:
            self.task_row(p, task)
        if not tasks:
            tk.Label(p, text="No tasks yet. Select “Add New Task” to create your first task.", bg=BG, fg=MUTED).pack(anchor="w", padx=15, pady=20)

    def task_row(self, parent, task):
        col = GREEN if task.get("done") else {"High": RED, "Medium": ORANGE, "Low": GREEN}.get(task.get("priority"), BLUE)
        f = tk.Frame(parent, bg=PANEL, highlightbackground=col, highlightthickness=1)
        f.pack(fill="x", padx=10, pady=4)
        top = tk.Frame(f, bg=PANEL)
        top.pack(fill="x", padx=12, pady=9)
        var = tk.BooleanVar(value=task.get("done", False))
        cb = tk.Checkbutton(top, variable=var, bg=PANEL, activebackground=PANEL, fg=WHITE, selectcolor="#17376F",
                            command=lambda t=task, v=var: self.toggle_task(t, v.get()))
        cb.pack(side="left")
        title = task.get("title", "Untitled task")
        tk.Label(top, text=title, bg=PANEL, fg=MUTED if task.get("done") else WHITE,
                 font=("Segoe UI", 11, "bold")).pack(side="left", padx=6)
        tk.Label(top, text=f"{task.get('priority','Medium')}  •  Due: {task.get('due','—')}", bg=PANEL, fg=col).pack(side="right")
        if task.get("details"):
            tk.Label(f, text=task["details"], bg=PANEL, fg=MUTED, wraplength=800, justify="left").pack(anchor="w", padx=42, pady=(0, 5))
        actions = tk.Frame(f, bg=PANEL)
        actions.pack(anchor="e", padx=10, pady=(0, 8))
        self.action_button(actions, "Edit", lambda t=task: self.edit_task(t), BLUE).pack(side="left", padx=3)
        self.action_button(actions, "Delete", lambda t=task: self.delete_task(t), RED).pack(side="left", padx=3)

    def add_task(self):
        self.task_editor()

    def task_editor(self, task=None):
        win = tk.Toplevel(self)
        win.title("Edit Task" if task else "Add Task")
        win.configure(bg=BG)
        win.geometry("480x440")
        win.transient(self)
        win.grab_set()
        tk.Label(win, text="TASK DETAILS", bg=BG, fg=CYAN, font=("Segoe UI", 16, "bold")).pack(anchor="w", padx=20, pady=15)
        fields = {}
        for label, default in [("Task title", task.get("title", "") if task else ""),
                               ("Details", task.get("details", "") if task else ""),
                               ("Due date (YYYY-MM-DD)", task.get("due", date.today().isoformat()) if task else date.today().isoformat())]:
            tk.Label(win, text=label, bg=BG, fg=WHITE).pack(anchor="w", padx=20)
            e = tk.Entry(win, bg="#EAF1FF", fg="#10234B", relief="flat")
            e.pack(fill="x", padx=20, pady=(3, 10), ipady=7)
            e.insert(0, default)
            fields[label] = e
        tk.Label(win, text="Priority", bg=BG, fg=WHITE).pack(anchor="w", padx=20)
        priority = ttk.Combobox(win, values=["High", "Medium", "Low"], state="readonly")
        priority.set(task.get("priority", "Medium") if task else "Medium")
        priority.pack(anchor="w", padx=20, pady=5)
        def save():
            title = fields["Task title"].get().strip()
            if not title:
                messagebox.showwarning("Missing title", "Please enter a task title.", parent=win)
                return
            due = fields["Due date (YYYY-MM-DD)"].get().strip()
            try: datetime.strptime(due, "%Y-%m-%d")
            except ValueError:
                messagebox.showwarning("Invalid date", "Use YYYY-MM-DD for the due date.", parent=win)
                return
            values = {"title": title, "details": fields["Details"].get().strip(), "due": due, "priority": priority.get()}
            if task:
                task.update(values)
            else:
                values.update({"id": datetime.now().timestamp(), "done": False})
                self.data["tasks"].append(values)
            save_data()
            win.destroy()
            self.tasks_page()
        self.action_button(win, "Save Task", save, GREEN).pack(anchor="w", padx=20, pady=18)

    def edit_task(self, task):
        self.task_editor(task)

    def delete_task(self, task):
        if messagebox.askyesno("Delete task", f"Delete “{task.get('title')}”?"):
            self.data["tasks"] = [t for t in self.data["tasks"] if t.get("id") != task.get("id")]
            save_data()
            self.tasks_page()

    def toggle_task(self, task, done):
        task["done"] = done
        save_data()
        self.tasks_page()

    def delete_completed(self):
        if messagebox.askyesno("Delete completed", "Delete all completed tasks?"):
            self.data["tasks"] = [t for t in self.data["tasks"] if not t.get("done")]
            save_data()
            self.tasks_page()

    def export_tasks(self):
        path = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV file", "*.csv")], initialfile="student_tasks.csv")
        if not path: return
        with open(path, "w", newline="", encoding="utf-8-sig") as f:
            fields = ["title", "details", "priority", "due", "done"]
            w = csv.DictWriter(f, fieldnames=fields)
            w.writeheader()
            for task in self.data.get("tasks", []):
                w.writerow({k: task.get(k, "") for k in fields})
        messagebox.showinfo("Exported", f"Tasks exported to:\n{path}")

    def progress_page(self):
        p = self.page_container()
        self.page_title(p, "Progress Tracker", "A quick overview of completed tasks, subject chapters and saved study plans.")
        tasks = self.data.get("tasks", [])
        done = sum(1 for t in tasks if t.get("done"))
        pending = len(tasks) - done
        total_ch = done_ch = 0
        for entry in self.data.get("progress", {}).values():
            chapters = entry.get("chapters", [])
            total_ch += len(chapters)
            done_ch += sum(1 for ch in chapters if ch.get("done"))
        for label, val, accent in [("Tasks completed", f"{done}/{len(tasks)}", GREEN), ("Tasks pending", pending, ORANGE), ("Chapters completed", f"{done_ch}/{total_ch}", BLUE), ("Saved study plans", len(self.data.get("plans", [])), PURPLE)]:
            f = tk.Frame(p, bg=PANEL, highlightbackground=accent, highlightthickness=1)
            f.pack(fill="x", padx=12, pady=6)
            tk.Label(f, text=str(val), bg=PANEL, fg=WHITE, font=("Segoe UI", 19, "bold")).pack(anchor="w", padx=14, pady=(10, 0))
            tk.Label(f, text=label, bg=PANEL, fg=MUTED).pack(anchor="w", padx=14, pady=(0, 10))
        percent = round(done_ch * 100 / total_ch) if total_ch else 0
        tk.Label(p, text=f"Chapter completion: {percent}%", bg=BG, fg=CYAN, font=("Segoe UI", 14, "bold")).pack(anchor="w", padx=14, pady=12)

    def settings_page(self):
        p = self.page_container()
        self.page_title(p, "Settings", "Manage your student profile and optional Gemini connection.")
        f = card(p, "STUDENT PROFILE", "Your class, curriculum and exam selection are available on the dashboard.", BLUE)
        f.pack(fill="x", padx=10, pady=8)
        fields = {}
        for label, key in [("Student name", "name"), ("Student mobile number (for export filename)", "mobile")]:
            tk.Label(f, text=label, bg=PANEL, fg=WHITE).pack(anchor="w", padx=14)
            e = tk.Entry(f, bg="#EAF1FF", fg="#10234B", relief="flat")
            e.insert(0, self.data["profile"].get(key, ""))
            e.pack(fill="x", padx=14, pady=5, ipady=7)
            fields[key] = e
        g = card(p, "OPTIONAL GEMINI AI", "The core planner and task manager work locally. Add an API key only if you want AI-generated suggestions. Keep your key private.", PURPLE)
        g.pack(fill="x", padx=10, pady=8)
        tk.Label(g, text="Gemini API key", bg=PANEL, fg=WHITE).pack(anchor="w", padx=14)
        api = tk.Entry(g, bg="#EAF1FF", fg="#10234B", relief="flat", show="•")
        api.insert(0, self.data["profile"].get("api_key") or os.getenv("GEMINI_API_KEY", ""))
        api.pack(fill="x", padx=14, pady=5, ipady=7)
        def save_settings():
            self.data["profile"]["name"] = fields["name"].get().strip() or "Student"
            self.data["profile"]["api_key"] = api.get().strip()
            save_data()
            messagebox.showinfo("Saved", "Settings saved locally.")
        self.action_button(g, "Save Settings", save_settings, GREEN).pack(anchor="w", padx=14, pady=12)
        self.action_button(p, "Open local data folder", lambda: os.startfile(str(DATA_DIR)) if os.name == "nt" else messagebox.showinfo("Data folder", str(DATA_DIR)), BLUE).pack(anchor="w", padx=12, pady=8)

    def about_page(self):
        p = self.page_container()
        self.page_title(p, "About AI STUDY SUPPORTER", "A student productivity desktop application.")
        tk.Label(p, text="Designed for Classes 1–12 and NEET, JEE, CET / KCET aspirants.\n\nData is stored locally in JSON files. No SQL database is used.\n\nCurriculum subject lists are editable and should be checked against the student's current official school syllabus. The app does not bundle complete commercial/official textbook PDFs; import textbooks you are authorized to use into the class-subject lesson library.", bg=PANEL, fg=WHITE, justify="left", padx=20, pady=20, font=("Segoe UI", 12)).pack(fill="x", padx=12, pady=10)

    def simple_tool(self, title, prompt):
        value = simpledialog.askstring(title, prompt)
        if value:
            api = self.data["profile"].get("api_key") or os.getenv("GEMINI_API_KEY", "")
            if api:
                self.gemini_question(title, value)
            else:
                messagebox.showinfo(title, "For AI-generated answers, add your Gemini API key in Settings.\n\nYour question has not been sent anywhere. You can still use the planner, subjects and task tools offline.")

    def quick_quiz(self):
        self.show_page("Teacher AI Assistant")

    def gemini_question(self, title, prompt):
        api_key = self.data["profile"].get("api_key") or os.getenv("GEMINI_API_KEY", "")
        if not api_key:
            messagebox.showwarning("API key required", "Add a Gemini API key in Settings.")
            return
        self.show_ai_window(title, prompt, api_key)

    def gemini_plan(self, plan, parent):
        api_key = self.data["profile"].get("api_key") or os.getenv("GEMINI_API_KEY", "")
        prompt = "Review and improve this student timetable. Keep it realistic, add breaks and give concise tips:\n" + json.dumps(plan)
        self.show_ai_window("Gemini Study Plan Review", prompt, api_key)

    def show_ai_window(self, title, prompt, api_key):
        win = tk.Toplevel(self)
        win.title(title)
        win.geometry("720x600")
        win.configure(bg=BG)
        tk.Label(win, text=title, bg=BG, fg=CYAN, font=("Segoe UI", 16, "bold")).pack(anchor="w", padx=15, pady=12)
        output = tk.Text(win, bg="#091A3E", fg=WHITE, insertbackground=WHITE, wrap="word", relief="flat", padx=12, pady=12)
        output.pack(fill="both", expand=True, padx=15, pady=8)
        output.insert("1.0", "Generating response…")
        output.configure(state="disabled")
        def worker():
            answer = self.call_gemini(api_key, prompt)
            def update():
                output.configure(state="normal")
                output.delete("1.0", "end")
                output.insert("1.0", answer)
                output.configure(state="disabled")
            self.after(0, update)
        threading.Thread(target=worker, daemon=True).start()

    def call_gemini(self, api_key, prompt):
        """
        Gemini 3.8 Flash via the current Interactions REST API.
        Falls back to GenerateContent if the Interactions endpoint is unavailable
        for the user's project. Runs in a worker thread from the UI callers.
        """
        system_text = (
            "You are AI STUDY SUPPORTER, an accurate, age-appropriate school and "
            "competitive-exam tutor. Answer clearly, use headings and concise steps. "
            "When source text is provided, ground textbook-specific claims only in that source."
        )

        # Preferred current API: Interactions.
        interactions_url = "https://generativelanguage.googleapis.com/v1beta/interactions"
        interaction_payload = {
            "model": "gemini-3.8-flash",
            "input": system_text + "\n\n" + str(prompt)
        }
        interaction_req = urllib.request.Request(
            interactions_url,
            data=json.dumps(interaction_payload).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "x-goog-api-key": api_key
            },
            method="POST"
        )

        def parse_interaction(data):
            # API response stores text in model_output steps.
            collected = []
            for step in data.get("steps", []):
                if step.get("type") == "model_output":
                    for item in step.get("content", []):
                        if item.get("type") == "text" and item.get("text"):
                            collected.append(item["text"])
            if collected:
                return "\n".join(collected).strip()
            if data.get("output_text"):
                return str(data["output_text"]).strip()
            return ""

        try:
            with urllib.request.urlopen(interaction_req, timeout=60) as response:
                data = json.loads(response.read().decode("utf-8"))
            answer = parse_interaction(data)
            if answer:
                return answer
            return "Gemini returned an empty response. Please try again with a shorter prompt or check API usage."
        except urllib.error.HTTPError as interaction_error:
            try:
                detail = interaction_error.read().decode("utf-8", errors="replace")
            except Exception:
                detail = str(interaction_error)

            # Compatibility fallback for projects where Interactions is not enabled.
            # Use the current supported model, never the retired gemini-2.0-flash.
            fallback_url = (
                "https://generativelanguage.googleapis.com/v1beta/models/"
                "gemini-3.8-flash:generateContent"
            )
            fallback_payload = {
                "contents": [{
                    "parts": [{
                        "text": system_text + "\n\n" + str(prompt)
                    }]
                }],
                "generationConfig": {"maxOutputTokens": 3000}
            }
            fallback_req = urllib.request.Request(
                fallback_url,
                data=json.dumps(fallback_payload).encode("utf-8"),
                headers={
                    "Content-Type": "application/json",
                    "x-goog-api-key": api_key
                },
                method="POST"
            )
            try:
                with urllib.request.urlopen(fallback_req, timeout=60) as response:
                    data = json.loads(response.read().decode("utf-8"))
                candidates = data.get("candidates", [])
                if candidates:
                    parts = candidates[0].get("content", {}).get("parts", [])
                    answer = "\n".join(x.get("text", "") for x in parts if x.get("text"))
                    if answer.strip():
                        return answer.strip()
                return "Gemini returned no text. Check your API key, model access and usage limits."
            except urllib.error.HTTPError as fallback_error:
                try:
                    fallback_detail = fallback_error.read().decode("utf-8", errors="replace")
                except Exception:
                    fallback_detail = str(fallback_error)
                return (
                    f"Gemini request failed (Interactions HTTP {interaction_error.code}; "
                    f"GenerateContent HTTP {fallback_error.code}).\n\n"
                    f"Interactions response:\n{detail[:900]}\n\n"
                    f"GenerateContent response:\n{fallback_detail[:1400]}\n\n"
                    "Confirm that the API key belongs to a project with Gemini API access, "
                    "and check quota/billing in Google AI Studio."
                )
            except Exception as fallback_error:
                return (
                    f"Could not connect to Gemini: {fallback_error}\n\n"
                    "Check your internet connection and try again."
                )
        except Exception as exc:
            return f"Could not connect to Gemini: {exc}\n\nCheck your internet connection and try again."

    def on_close(self):
        save_data()
        self.destroy()

if __name__ == "__main__":
    APP = None
    app = App()
    app.mainloop()

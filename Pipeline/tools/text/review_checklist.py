"""Open and track the text inputs used by the FF7 PS1 build."""
import json
import os
import sqlite3
import sys
import tkinter as tk
from pathlib import Path
from tkinter import font as tkfont, messagebox, ttk
from typing import NamedTuple

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from common.paths import EDITED, text_inputs
from text import default_names, menu_catalog
from text.workspace import UNUSED_FIELD


CATALOG = Path(__file__).with_name("review_order.json")
ICON = Path(__file__).with_name("review.ico")
TABS = ("스토리", "재방문·선택", "추가·특수", "메뉴·시스템")
MENU_LABELS = {
    "ROOT": "메인 메뉴 · 공통 시스템 알림",
    "BGINMENU.MNU": "시작 메뉴 모듈 · 예약 문구",
    "CHNGMENU.MNU": "교체 메뉴 모듈 · 예약 문구",
    "CNFGMENU.MNU": "설정",
    "EQIPMENU.MNU": "장비",
    "FORMMENU.MNU": "대열",
    "ITEMMENU.MNU": "아이템",
    "LIMTMENU.MNU": "리미트기",
    "MGICMENU.MNU": "마법",
    "NAMEMENU.MNU": "이름 입력",
    "SAVEMENU.MNU": "타이틀 · 저장 · 불러오기",
    "SHOPMENU.MNU": "상점",
    "STATMENU.MNU": "스테이터스",
}
OTHER_INPUTS = (
    ("전투·아이템", "scene_edits", "전투 · 적 이름 · 기술 · 대사"),
    ("전투·아이템", "kernel_edits", "아이템 · 장비 · 마테리아 · 마법 · 전투 문구"),
    ("월드맵", "world_edits", "월드맵 · 지역명 · 이동 중 대사"),
    ("미니게임", "chocobo_edits", "초코보 경주 · 참가 이름"),
)
STATUS = {"todo": "☐ 미검수", "done": "☑ 완료"}


class Entry(NamedTuple):
    key: str
    label: str


class Group(NamedTuple):
    tab: str
    act: str
    section: str
    entries: list[Entry]


def review_items(project):
    edited = project / "Pipeline" / EDITED
    inputs = text_inputs(project)
    fields = {path.stem: path.relative_to(edited).as_posix() for path in inputs["field_edits"]
              if path.name != UNUSED_FIELD}
    files = {key: edited / key for key in fields.values()}
    groups = []
    placed = set()
    for record in json.loads(CATALOG.read_text(encoding="utf-8")):
        entries = []
        for code, label, _ in record["fields"]:
            if code in fields:
                entries.append(Entry(fields[code], label))
                placed.add(code)
        if entries:
            groups.append(Group(record["tab"], record["act"], record["section"], entries))
    new_fields = sorted(set(fields) - placed)
    if new_fields:
        groups.append(Group(TABS[2], "새 필드", "스토리 위치 미확인",
                            [Entry(fields[code], code) for code in new_fields]))
    unused = edited / "FIELD" / UNUSED_FIELD
    if unused.is_file():
        key = unused.relative_to(edited).as_posix()
        files[key] = unused
        groups.append(Group(TABS[2], "미사용 대사", "이벤트에서 호출하지 않는 문자열",
                            [Entry(key, "미사용 대사 · 원본 잔여·복사본")]))

    other = {"메뉴": [], "월드맵": [], "전투·아이템": [], "미니게임": []}
    for asset in dict.fromkeys(slot.asset for slot in menu_catalog.SLOTS):
        key = menu_catalog.edit_path(asset)
        section = "전투·아이템" if asset == "BATTLE.X" else "메뉴"
        other[section].append(Entry(key, "전투 화면 · 배틀 스퀘어" if asset == "BATTLE.X" else MENU_LABELS.get(asset, asset)))
    for section, input_name, label in OTHER_INPUTS:
        other[section].append(Entry(inputs[input_name].relative_to(edited).as_posix(), label))
    other["메뉴"].append(Entry(default_names.INPUT, "기본 캐릭터 이름"))

    for section, entries in other.items():
        groups.append(Group(TABS[3], "", section, entries))
        files.update((entry.key, edited / entry.key) for entry in entries)
    missing = [key for key, path in files.items() if not path.is_file()]
    if missing:
        raise ValueError("편집 파일을 찾을 수 없습니다.\n" + "\n".join(missing))
    return files, groups


def state_file(project):
    return project / "Pipeline" / "검수·보관" / "텍스트-검수-진행.sqlite3"


class ReviewState:
    def __init__(self, path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.database = sqlite3.connect(path)
        with self.database:
            self.database.execute(
                "CREATE TABLE IF NOT EXISTS reviewed (path TEXT PRIMARY KEY, digest TEXT NOT NULL)"
            )

    def states(self, files):
        status = dict.fromkeys(files, "todo")
        for (key,) in self.database.execute("SELECT path FROM reviewed"):
            if key in status:
                status[key] = "done"
        return status

    def toggle(self, key):
        with self.database:
            removed = self.database.execute("DELETE FROM reviewed WHERE path = ?", (key,))
            if not removed.rowcount:
                # Older checklists have a NOT NULL digest column. Completion follows the path.
                self.database.execute("INSERT INTO reviewed (path, digest) VALUES (?, '')", (key,))


def open_input(path):
    os.startfile(os.fspath(path))


def style_menu(window):
    background, panel, list_bg = "#080d22", "#0c1948", "#10204e"
    text, dim = "#f1f5ff", "#b6c5e6"
    edge, blue, active = "#879abc", "#1a3269", "#29477e"
    yellow, teal = "#ffe486", "#67ead9"
    family = next((name for name in ("Malgun Gothic", "맑은 고딕")
                   if name in tkfont.families(window)), None)
    if family is None:
        family = tkfont.nametofont("TkDefaultFont", root=window).actual("family")
    body = (family, 10)
    bold = (family, 10, "bold")
    row_height = tkfont.Font(window, font=body).metrics("linespace") + 11

    window.configure(background=background)
    window.option_add("*TCombobox*Listbox.background", list_bg)
    window.option_add("*TCombobox*Listbox.foreground", text)
    window.option_add("*TCombobox*Listbox.selectBackground", active)
    window.option_add("*TCombobox*Listbox.selectForeground", yellow)
    window.option_add("*TCombobox*Listbox.font", body)
    style = ttk.Style(window)
    style.theme_use("clam")
    style.configure(".", background=panel, foreground=text, font=body)
    style.configure("Canvas.TFrame", background=background)
    style.configure("Summary.TLabel", foreground=yellow, font=(family, 11, "bold"))
    style.configure("Hint.TLabel", foreground=dim)
    style.configure("TButton", padding=(12, 5), background=blue, bordercolor=edge,
                    lightcolor="#496295", darkcolor="#1d2d59", focuscolor=yellow)
    style.map("TButton", background=[("disabled", panel), ("pressed", panel),
                                     ("active", active)],
              foreground=[("disabled", "#8798bd"), ("active", yellow)],
              bordercolor=[("focus", yellow)])
    for name in ("TEntry", "TCombobox"):
        style.configure(name, padding=(6, 4), fieldbackground=background, bordercolor=edge,
                        lightcolor=panel, darkcolor=panel, insertcolor=text,
                        selectbackground=active, selectforeground=yellow)
        style.map(name, fieldbackground=[("readonly", background)],
                  foreground=[("readonly", text)],
                  bordercolor=[("focus", yellow)])
    style.configure("TCombobox", background=blue, arrowcolor=text)
    style.map("TCombobox", background=[("active", active)])
    style.configure("TNotebook", borderwidth=0, tabmargins=(0, 0, 0, 3))
    style.configure("TNotebook.Tab", padding=(13, 5), background=blue, bordercolor=edge,
                    lightcolor="#496295", darkcolor=panel, font=bold, focuscolor=yellow)
    style.map("TNotebook.Tab", background=[("selected", active), ("active", active)],
              foreground=[("selected", yellow), ("active", yellow)])
    style.configure("Treeview", rowheight=row_height, background=list_bg,
                    fieldbackground=list_bg, borderwidth=0)
    style.map("Treeview", background=[("selected", active)],
              foreground=[("selected", yellow)])
    style.configure("Treeview.Heading", padding=(7, 5), background=blue,
                    bordercolor=edge, lightcolor="#496295", darkcolor=panel, font=bold)
    style.map("Treeview.Heading", background=[("active", blue)])
    style.configure("Vertical.TScrollbar", background=blue, troughcolor=background,
                    bordercolor=panel, arrowcolor=text, lightcolor="#496295", darkcolor=panel)
    style.configure("Horizontal.TProgressbar", thickness=12, background=teal,
                    troughcolor=background, bordercolor=edge, lightcolor="#abfff2",
                    darkcolor="#2fb3b2")


def menu_panel(parent, *, padding):
    outline = tk.Frame(parent, background="#34425f", highlightbackground="#8d9db8",
                       highlightthickness=1)
    edge = tk.Frame(outline, background="#bed0e7", borderwidth=2, relief="raised")
    edge.pack(fill="both", expand=True, padx=1, pady=1)
    content = ttk.Frame(edge, padding=padding)
    content.pack(fill="both", expand=True)
    return outline, content


class Checklist:
    def __init__(self, window, files, groups, state, opener=open_input, *, project=None):
        self.project = project or Path(__file__).resolve().parents[3]
        self.window, self.files, self.groups, self.state = window, files, groups, state
        self.opener = opener
        self.status = state.states(files)
        self.pending_refresh = None
        self.refresh_error = None
        self.trees = {}
        self.rows = {}
        self.query = tk.StringVar(window)
        self.filter = tk.StringVar(window, "전체")
        self.summary = tk.StringVar(window)
        self.progress = tk.IntVar(window)

        window.title("FF7 PS1 텍스트 검수 목록")
        if ICON.is_file():
            window.iconbitmap(str(ICON))
        window.geometry("1000x680")
        window.minsize(720, 460)
        style_menu(window)
        canvas = ttk.Frame(window, padding=12, style="Canvas.TFrame")
        canvas.pack(fill="both", expand=True)

        border, top = menu_panel(canvas, padding=(13, 10))
        border.pack(fill="x", pady=(0, 9))
        ttk.Label(top, textvariable=self.summary, style="Summary.TLabel").pack(side="left")
        self.bar = ttk.Progressbar(top, variable=self.progress, maximum=len(files), length=190)
        self.bar.pack(side="right", padx=(12, 0))

        border, body = menu_panel(canvas, padding=9)
        border.pack(fill="both", expand=True)
        bar = ttk.Frame(body)
        bar.pack(fill="x", pady=(0, 9))
        ttk.Label(bar, text="장소·사건·파일 검색").pack(side="left")
        search = ttk.Entry(bar, width=30, textvariable=self.query)
        search.pack(side="left", padx=(8, 10))
        combo = ttk.Combobox(bar, textvariable=self.filter, state="readonly", width=11,
                             values=("전체", "미검수", "완료"))
        combo.pack(side="left")
        ttk.Button(bar, text="새로 고침", command=self.reload_files).pack(side="right")

        self.tabs = ttk.Notebook(body)
        self.tabs.pack(fill="both", expand=True)
        for tab in TABS:
            frame = ttk.Frame(self.tabs)
            self.tabs.add(frame, text=tab)
            self.trees[tab] = tree = ttk.Treeview(
                frame, columns=("status", "file"), selectmode="browse"
            )
            tree.heading("#0", text="장소 / 사건")
            tree.heading("status", text="체크")
            tree.heading("file", text="편집 파일")
            tree.column("#0", width=520, minwidth=230)
            tree.column("status", width=96, minwidth=96, stretch=False, anchor="center")
            tree.column("file", width=240, minwidth=185, stretch=False)
            tree.tag_configure("act", background="#203970", foreground="#ffe486")
            tree.tag_configure("section", background="#182b60", foreground="#dce8ff")
            tree.tag_configure("alternate", background="#132454")
            tree.tag_configure("done", foreground="#67ead9")
            scroll = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
            tree.configure(yscrollcommand=scroll.set)
            scroll.pack(side="right", fill="y")
            tree.pack(side="left", fill="both", expand=True)
            tree.bind("<ButtonRelease-1>", self.click_check)
            tree.bind("<Double-1>", self.double_click)
            tree.bind("<Return>", lambda event: self.open_selected())
            tree.bind("<space>", lambda event: self.toggle_selected())
            tree.bind("<<TreeviewSelect>>", lambda event: self.update_buttons())

        border, bar = menu_panel(canvas, padding=(10, 5))
        border.pack(fill="x", pady=(9, 0))
        ttk.Label(bar, text="체크 열 클릭으로 완료 전환 · 파일 열기 Enter · 체크 Space",
                  style="Hint.TLabel").pack(side="left")
        self.open_button = ttk.Button(bar, text="파일 열기", command=self.open_selected)
        self.open_button.pack(side="right")
        self.check_button = ttk.Button(bar, text="체크 / 해제", command=self.toggle_selected)
        self.check_button.pack(side="right", padx=(0, 7))

        self.query.trace_add("write", lambda *_: self.render())
        self.filter.trace_add("write", lambda *_: self.render())
        self.tabs.bind("<<NotebookTabChanged>>", lambda event: self.update_buttons())
        window.bind("<FocusIn>", self.queue_refresh, add="+")
        self.render()
        search.focus_set()

    def render(self):
        query = self.query.get().casefold().split()
        state_filter = {"미검수": "todo", "완료": "done"}.get(self.filter.get())
        done = sum(status == "done" for status in self.status.values())
        self.progress.set(done)
        self.summary.set(f"전체 진행률 {done / len(self.files):.1%}  ·  "
                         f"{done} / {len(self.files)} 파일 완료")
        for tab, tree in self.trees.items():
            previous = self.rows.get(tree, {})
            selection = tree.focus()
            opened = {item: bool(tree.item(item, "open")) for item in previous
                      if previous[item] is None}
            tree.delete(*tree.get_children())
            rows = self.rows[tree] = {}
            matched = set()
            for group in self.groups:
                if group.tab != tab:
                    continue
                parent = ""
                key = f"{group.act}/{group.section}"
                for index, entry in enumerate(group.entries):
                    status = self.status[entry.key]
                    search = f"{group.act} {group.section} {entry.label} {entry.key}".casefold()
                    if (state_filter and state_filter != status) or not all(q in search for q in query):
                        continue
                    if group.act:
                        parent = f"act:{group.act}"
                        if parent not in rows:
                            tree.insert("", "end", iid=parent, text=group.act, tags=("act",),
                                        open=bool(query or state_filter) or opened.get(parent, True))
                            rows[parent] = None
                    section = f"section:{key}"
                    if section not in rows:
                        tree.insert(parent, "end", iid=section, text=group.section, tags=("section",),
                                    open=bool(query or state_filter) or opened.get(section, not matched))
                        rows[section] = None
                    item = f"{key}:{index}"
                    tags = (status, "alternate") if index % 2 else (status,)
                    tree.insert(section, "end", iid=item, text=entry.label, tags=tags,
                                values=(STATUS[status], entry.key.split("/", 1)[-1]))
                    rows[item] = entry.key
                    matched.add(entry.key)
            label = f"{tab} ({len(matched)})" if query or state_filter else tab
            self.tabs.tab(tree.master, text=label)
            if selection in rows:
                tree.selection_set(selection)
                tree.focus(selection)
                tree.see(selection)
        self.update_buttons()

    def queue_refresh(self, _event):
        if self.pending_refresh is None:
            self.pending_refresh = self.window.after_idle(self.refresh)

    def reload_files(self):
        try:
            files, groups = review_items(self.project)
            status = self.state.states(files)
        except (OSError, ValueError, sqlite3.Error) as error:
            self.show_error("검수 목록을 갱신하지 못했습니다", error)
            return
        self.files, self.groups, self.status = files, groups, status
        self.bar.configure(maximum=len(files))
        self.render()

    def refresh(self):
        self.pending_refresh = None
        try:
            status = self.state.states(self.files)
        except (OSError, sqlite3.Error) as error:
            if self.refresh_error != str(error):
                self.refresh_error = str(error)
                self.show_error("체크 상태를 불러오지 못했습니다", error)
            return
        self.refresh_error = None
        if self.status != status:
            self.status = status
            self.render()

    def active_tree(self):
        return next((tree for tree in self.trees.values()
                     if str(tree.master) == self.tabs.select()), None)

    def selected_key(self):
        tree = self.active_tree()
        return self.rows.get(tree, {}).get(tree.focus()) if tree else None

    def update_buttons(self):
        enabled = self.selected_key() is not None
        self.open_button.state(["!disabled" if enabled else "disabled"])
        self.check_button.state(["!disabled" if enabled else "disabled"])

    def click_check(self, event):
        tree = event.widget
        if tree.identify_column(event.x) == "#1":
            key = self.rows[tree].get(tree.identify_row(event.y))
            if key:
                self.toggle(key)
                return "break"
        return None

    def double_click(self, event):
        tree = event.widget
        key = self.rows[tree].get(tree.identify_row(event.y))
        if key and tree.identify_column(event.x) in {"#0", "#2"}:
            self.open_file(key)
            return "break"
        return None

    def open_file(self, key):
        try:
            self.opener(self.files[key])
        except OSError as error:
            self.show_error("기본 앱에서 파일을 열지 못했습니다", error)

    def open_selected(self):
        key = self.selected_key()
        if key:
            self.open_file(key)
        return "break"

    def toggle(self, key):
        try:
            self.state.toggle(key)
        except (OSError, sqlite3.Error) as error:
            self.show_error("체크 상태를 저장하지 못했습니다", error)
            return
        self.refresh()

    def toggle_selected(self):
        key = self.selected_key()
        if key:
            self.toggle(key)
        return "break"

    def show_error(self, title, error):
        messagebox.showerror(title, str(error), parent=self.window)


def main():
    project = Path(__file__).resolve().parents[3]
    window = tk.Tk()
    try:
        files, groups = review_items(project)
        state = ReviewState(state_file(project))
        try:
            Checklist(window, files, groups, state, project=project)
            window.mainloop()
        finally:
            state.database.close()
    except (OSError, ValueError, sqlite3.Error, tk.TclError) as error:
        messagebox.showerror("검수 목록을 열지 못했습니다", str(error), parent=window)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

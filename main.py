import sqlite3, calendar, os
from datetime import datetime, date
from pathlib import Path
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from kivy.app import App
from kivy.lang import Builder
from kivy.uix.screenmanager import ScreenManager, Screen
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.popup import Popup
from kivy.uix.filechooser import FileChooserListView
from kivy.uix.textinput import TextInput
from kivy.uix.spinner import Spinner
from kivy.uix.checkbox import CheckBox
DB_NAME = "database.db"
def today_str():
    return datetime.now().strftime("%Y-%m-%d")
def pretty_date(dstr):
    try:
        d = datetime.strptime(dstr, "%Y-%m-%d").date()
        if d == date.today():
            return "Today - " + d.strftime("%b %d, %Y")
        return d.strftime("%A - %b %d, %Y")
    except Exception:
        return str(dstr)
def get_df(table="transactions"):
    conn = sqlite3.connect(DB_NAME)
    try:
        df = pd.read_sql("SELECT * FROM " + table, conn)
    except Exception:
        df = pd.DataFrame()
    finally:
        conn.close()
    return df
def create_category_chart():
    df = get_df("transactions")
    if df.empty:
        return False
    data = df.groupby("category")["amount"].sum().sort_values(ascending=False)
    plt.figure(figsize=(6, 6))
    plt.pie(data, labels=data.index, autopct="%1.1f%%", startangle=90)
    plt.title("Where did money go? (Live only)")
    plt.tight_layout()
    plt.savefig("category_chart.png", dpi=120)
    plt.close()
    return True
def create_monthly_trend():
    df = get_df("transactions")
    if df.empty:
        return False
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df = df.dropna(subset=["date"])
    df["month"] = df["date"].dt.strftime("%Y-%m")
    trend = df.groupby("month")["amount"].sum().reset_index().sort_values("month")
    plt.figure(figsize=(8, 4))
    plt.plot(trend["month"], trend["amount"], marker="o", linewidth=2)
    plt.title("Monthly Spending - Live")
    plt.xlabel("Month")
    plt.ylabel("Amount ($)")
    plt.xticks(rotation=45)
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig("monthly_trend.png", dpi=120)
    plt.close()
    return True
class CalendarPopup(Popup):
    def __init__(self, initial_date, on_pick, **kwargs):
        super().__init__(title="Pick a date - tap a day", size_hint=(0.96, 0.88), **kwargs)
        self.on_pick = on_pick
        try:
            d = datetime.strptime(initial_date, "%Y-%m-%d").date()
        except Exception:
            d = date.today()
        self.year, self.month = d.year, d.month
        self.build_ui()
    def build_ui(self):
        self.content = BoxLayout(orientation="vertical", spacing=6, padding=8)
        nav = BoxLayout(size_hint_y=None, height=52, spacing=8)
        prev_b = Button(text="< Prev", font_size=17)
        next_b = Button(text="Next >", font_size=17)
        self.month_label = Label(text="", font_size=20, bold=True)
        prev_b.bind(on_release=lambda x: self.change_month(-1))
        next_b.bind(on_release=lambda x: self.change_month(1))
        nav.add_widget(prev_b); nav.add_widget(self.month_label); nav.add_widget(next_b)
        self.content.add_widget(nav)
        hdr = GridLayout(cols=7, size_hint_y=None, height=30)
        for wd in ["Mo","Tu","We","Th","Fr","Sa","Su"]:
            hdr.add_widget(Label(text=wd, bold=True, font_size=15))
        self.content.add_widget(hdr)
        self.grid = GridLayout(cols=7, spacing=3)
        self.content.add_widget(self.grid)
        today_b = Button(text="Today", size_hint_y=None, height=48, font_size=17)
        today_b.bind(on_release=lambda x: self.pick(date.today()))
        self.content.add_widget(today_b)
        self.refresh()
    def change_month(self, delta):
        m = self.month + delta; y = self.year
        if m < 1: m, y = 12, y-1
        if m > 12: m, y = 1, y+1
        self.month, self.year = m, y
        self.refresh()
    def refresh(self):
        self.month_label.text = calendar.month_name[self.month] + " " + str(self.year)
        self.grid.clear_widgets()
        first_weekday, num_days = calendar.monthrange(self.year, self.month)
        for _ in range(first_weekday):
            self.grid.add_widget(Label(text=""))
        for day in range(1, num_days+1):
            b = Button(text=str(day), font_size=17)
            if date.today() == date(self.year, self.month, day):
                b.background_color = (0.2, 0.7, 0.6, 1)
            b.bind(on_release=lambda x, d=day: self.pick(date(self.year, self.month, d)))
            self.grid.add_widget(b)
    def pick(self, d):
        self.dismiss()
        self.on_pick(d.strftime("%Y-%m-%d"))
KV = """
ScreenManager:
    DashboardScreen:
    AddLiveScreen:
    QuickNotesScreen:
    AddNoteScreen:
    AnalyticsScreen:
<DashboardScreen>:
    name: "dashboard"
    BoxLayout:
        orientation: "vertical"
        padding: 10
        spacing: 8
        Label:
            text: "Pocket Analytics"
            font_size: 30
            bold: True
            size_hint_y: None
            height: 40
        Label:
            text: "Pocket Expense Notebook - simple as paper"
            font_size: 15
            size_hint_y: None
            height: 22
        Label:
            text: "For teens, parents & grandparents - jot it down, check it later, never lose a refund."
            font_size: 13
            size_hint_y: None
            height: 20
            text_size: self.width, None
        Label:
            id: monthly_expense
            text: "Total Spent (Live): $0"
            font_size: 20
            bold: True
            size_hint_y: None
            height: 34
        BoxLayout:
            size_hint_y: None
            height: 56
            spacing: 8
            Button:
                text: "+ Live Entry"
                font_size: 17
                on_release: app.open_add_live()
            Button:
                text: "Quick Notes"
                font_size: 17
                on_release: app.root.current = "quicknotes"
            Button:
                text: "Analytics"
                font_size: 17
                on_release:
                    app.load_analytics()
                    app.root.current = "analytics"
        Label:
            text: "Live Recording - money actually spent. Grouped by date."
            font_size: 13
            size_hint_y: None
            height: 20
        ScrollView:
            BoxLayout:
                id: transaction_list
                orientation: "vertical"
                size_hint_y: None
                height: self.minimum_height
                spacing: 6
        BoxLayout:
            size_hint_y: None
            height: 50
            spacing: 8
            Button:
                text: "Import CSV"
                font_size: 16
                on_release: app.open_file_manager()
            Button:
                text: "Export CSV"
                font_size: 16
                on_release: app.export_csv()
            Button:
                text: "Refund List"
                font_size: 16
                on_release: app.show_refund_list()
<AddLiveScreen>:
    name: "addlive"
    ScrollView:
        do_scroll_x: False
        BoxLayout:
            orientation: "vertical"
            size_hint_y: None
            height: self.minimum_height
            padding: 14
            spacing: 10
            Label:
                text: "Live Recording"
                font_size: 24
                bold: True
                size_hint_y: None
                height: 36
            Label:
                text: "Money actually spent. Press Tab on keyboard to go to next box."
                font_size: 13
                size_hint_y: None
                height: 22
                text_size: self.width, None
            TextInput:
                id: item_name
                hint_text: "What did you buy? e.g. Milk, Shoes, Medicine"
                multiline: False
                write_tab: False
                font_size: 17
                size_hint_y: None
                height: 50
                on_text_validate: app.focus_next(self, "live")
            TextInput:
                id: amount
                hint_text: "Price per piece ($) - e.g. 25.50"
                on_text: app.update_total_label()
                input_filter: "float"
                multiline: False
                write_tab: False
                font_size: 17
                size_hint_y: None
                height: 50
                on_text_validate: app.focus_next(self, "live")
            TextInput:
                id: location_input
                hint_text: "Location / Store (optional) - e.g. Walmart, DMart, CVS"
                multiline: False
                write_tab: False
                font_size: 17
                size_hint_y: None
                height: 50
                on_text_validate: app.focus_next(self, "live")
            TextInput:
                id: quantity_input
                hint_text: "Number of pieces - e.g. 2"
                on_text: app.update_total_label()
                input_filter: "int"
                multiline: False
                write_tab: False
                font_size: 17
                size_hint_y: None
                height: 50
                on_text_validate: app.focus_next(self, "live")
            Label:
                id: total_label
                text: "Total: $0.00"
                font_size: 18
                bold: True
                size_hint_y: None
                height: 30
            Spinner:
                id: category
                text: "Food"
                values: ["Food", "Clothing", "Pharmacy", "Recreation", "Transport", "Shopping", "Housing", "Health", "Other"]
                font_size: 17
                size_hint_y: None
                height: 50
            Button:
                id: date_btn
                text: "Date: Today - tap to pick from calendar"
                font_size: 16
                size_hint_y: None
                height: 50
                on_release: app.open_calendar("live")
            BoxLayout:
                size_hint_y: None
                height: 40
                spacing: 8
                CheckBox:
                    id: refund_check
                    size_hint_x: None
                    width: 40
                Label:
                    text: "Keep for refund / settlement check"
                    font_size: 16
                    halign: "left"
                    valign: "middle"
                    text_size: self.size
            TextInput:
                id: note
                hint_text: "Note (optional) - store, why, receipt?"
                multiline: True
                write_tab: False
                font_size: 17
                size_hint_y: None
                height: 66
            Button:
                text: "Save Live Entry"
                font_size: 18
                size_hint_y: None
                height: 54
                on_release: app.save_live()
            Button:
                text: "Back"
                font_size: 18
                size_hint_y: None
                height: 54
                on_release: app.go_back()
<QuickNotesScreen>:
    name: "quicknotes"
    BoxLayout:
        orientation: "vertical"
        padding: 10
        spacing: 8
        Label:
            text: "Quick Notes"
            font_size: 26
            bold: True
            size_hint_y: None
            height: 38
        Label:
            text: "Before you go to store / market. Reminders only."
            font_size: 14
            size_hint_y: None
            height: 20
        Label:
            text: "Not counted in spending or Analytics."
            font_size: 14
            size_hint_y: None
            height: 20
        Label:
            id: notes_count
            text: "0 notes"
            font_size: 16
            size_hint_y: None
            height: 24
        ScrollView:
            BoxLayout:
                id: notes_list
                orientation: "vertical"
                size_hint_y: None
                height: self.minimum_height
                spacing: 6
        BoxLayout:
            size_hint_y: None
            height: 54
            spacing: 8
            Button:
                text: "+ New Quick Note"
                font_size: 17
                on_release: app.open_add_note()
            Button:
                text: "Back to Live"
                font_size: 17
                on_release: app.go_back()
<AddNoteScreen>:
    name: "addnote"
    ScrollView:
        do_scroll_x: False
        BoxLayout:
            orientation: "vertical"
            size_hint_y: None
            height: self.minimum_height
            padding: 14
            spacing: 10
            Label:
                text: "Quick Note - Reminder Only"
                font_size: 24
                bold: True
                size_hint_y: None
                height: 36
            TextInput:
                id: note_item
                hint_text: "What to buy? e.g. Rice 5kg, Notebook"
                multiline: False
                write_tab: False
                font_size: 17
                size_hint_y: None
                height: 50
                on_text_validate: app.focus_next(self, "note")
            TextInput:
                id: note_amount
                hint_text: "Expected price (optional, $)"
                input_filter: "float"
                multiline: False
                write_tab: False
                font_size: 17
                size_hint_y: None
                height: 50
                on_text_validate: app.focus_next(self, "note")
            Spinner:
                id: note_category
                text: "Food"
                values: ["Food", "Clothing", "Pharmacy", "Recreation", "Transport", "Shopping", "Housing", "Health", "Other"]
                font_size: 17
                size_hint_y: None
                height: 50
            Button:
                id: note_date_btn
                text: "Date: Today - tap to pick from calendar"
                font_size: 16
                size_hint_y: None
                height: 50
                on_release: app.open_calendar("note")
            TextInput:
                id: note_text
                hint_text: "Reminder - e.g. buy from store, check price"
                multiline: True
                write_tab: False
                font_size: 17
                size_hint_y: None
                height: 76
            Button:
                text: "Save Quick Note"
                font_size: 18
                size_hint_y: None
                height: 54
                on_release: app.save_note()
            Button:
                text: "Back"
                font_size: 18
                size_hint_y: None
                height: 54
                on_release: app.go_back()
<AnalyticsScreen>:
    name: "analytics"
    BoxLayout:
        orientation: "vertical"
        padding: 10
        spacing: 10
        Label:
            text: "Quick Pocket Analytics"
            font_size: 24
            bold: True
            size_hint_y: None
            height: 36
        Label:
            text: "Live only. Quick Notes are NOT counted."
            font_size: 14
            size_hint_y: None
            height: 20
        ScrollView:
            BoxLayout:
                orientation: "vertical"
                size_hint_y: None
                height: self.minimum_height
                spacing: 10
                Label:
                    id: score_label
                    text: "Score: --"
                    font_size: 19
                    bold: True
                    size_hint_y: None
                    height: 30
                Label:
                    id: insights_label
                    text: ""
                    font_size: 16
                    size_hint_y: None
                    height: self.texture_size[1]
                    text_size: self.width, None
                Image:
                    id: category_image
                    source: ""
                    size_hint_y: None
                    height: 300
                Image:
                    id: trend_image
                    source: ""
                    size_hint_y: None
                    height: 250
        Button:
            text: "Back to Live"
            font_size: 18
            size_hint_y: None
            height: 54
            on_release: app.go_back()
"""
class DashboardScreen(Screen): pass
class AddLiveScreen(Screen): pass
class QuickNotesScreen(Screen): pass
class AddNoteScreen(Screen): pass
class AnalyticsScreen(Screen): pass
class TransactionTracker(App):
    collapsed_dates = set()
    live_date = today_str()
    note_date = today_str()
    editing_live_id = None
    editing_note_id = None
    def add_dollar_background(self, root):
        # Dollars pattern: light paper background + faint 💸 behind everything.
        # Done in Python so KV never breaks again. Put behind (index=len = bottom).
        try:
            from kivy.uix.label import Label as _Lbl
            pattern = ("💸      💸      💸\n\n\n" * 4) + "💸      💸      💸"
            for scr in list(root.screens):
                # Very faint, spaced out - background only, never over text
                bg = _Lbl(text=pattern, font_size=24, opacity=0.06, size_hint=(1, 1), pos_hint={'center_x': 0.5, 'center_y': 0.5}, halign='center', valign='middle', color=(1, 1, 1, 1))
                # Label does not block touches, leave enabled so it stays visible
                scr.add_widget(bg, index=len(scr.children))
        except Exception as e:
            print("bg error", e)
    def build(self):
        try:
            from kivy.core.window import Window
            Window.clearcolor = (0.11, 0.11, 0.13, 1)  # dark charcoal - white text stays readable
            Window.softinput_mode = 'below_target'
            Window.keyboard_anim_args = {'d': 0.2, 't': 'in_out_expo'}
        except Exception:
            pass
        self.init_db()
        root = Builder.load_string(KV)
        self.add_dollar_background(root)
        return root
    def on_start(self):
        self.load_live()
        self.load_notes()
    def show_message(self, title, text):
        content = BoxLayout(orientation="vertical", padding=10, spacing=10)
        lbl = Label(text=text, font_size=16, size_hint_y=None, height=120)
        lbl.text_size = (520, None)
        content.add_widget(lbl)
        btn = Button(text="OK", size_hint_y=None, height=48, font_size=17)
        content.add_widget(btn)
        popup = Popup(title=title, content=content, size_hint=(0.88, 0.48))
        btn.bind(on_release=popup.dismiss)
        popup.open()
    def init_db(self):
        self.conn = sqlite3.connect(DB_NAME)
        self.cursor = self.conn.cursor()
        self.cursor.execute("CREATE TABLE IF NOT EXISTS transactions (id INTEGER PRIMARY KEY AUTOINCREMENT, amount REAL NOT NULL DEFAULT 0, category TEXT, note TEXT, date TEXT, item_name TEXT, refund_check INTEGER DEFAULT 0, location TEXT, quantity INTEGER DEFAULT 1, unit_price REAL DEFAULT 0)")
        self.cursor.execute("CREATE TABLE IF NOT EXISTS quick_notes (id INTEGER PRIMARY KEY AUTOINCREMENT, item_name TEXT, expected_amount REAL DEFAULT 0, category TEXT, date TEXT, note TEXT, done INTEGER DEFAULT 0)")
        self.conn.commit()
        # MIGRATION: old database.db from first version has no item_name / refund_check - add them so it does NOT crash
        cols = [r[1] for r in self.cursor.execute("PRAGMA table_info(transactions)")]
        if "item_name" not in cols:
            self.cursor.execute("ALTER TABLE transactions ADD COLUMN item_name TEXT")
        if "refund_check" not in cols:
            self.cursor.execute("ALTER TABLE transactions ADD COLUMN refund_check INTEGER DEFAULT 0")
        if "note" not in cols:
            self.cursor.execute("ALTER TABLE transactions ADD COLUMN note TEXT")
        if "date" not in cols:
            self.cursor.execute("ALTER TABLE transactions ADD COLUMN date TEXT")
        if "location" not in cols:
            self.cursor.execute("ALTER TABLE transactions ADD COLUMN location TEXT")
        if "quantity" not in cols:
            self.cursor.execute("ALTER TABLE transactions ADD COLUMN quantity INTEGER DEFAULT 1")
        if "unit_price" not in cols:
            self.cursor.execute("ALTER TABLE transactions ADD COLUMN unit_price REAL DEFAULT 0")
        self.conn.commit()
        try:
            qcols = [r[1] for r in self.cursor.execute("PRAGMA table_info(quick_notes)")]
            if "item_name" not in qcols:
                self.cursor.execute("ALTER TABLE quick_notes ADD COLUMN item_name TEXT")
            if "expected_amount" not in qcols:
                self.cursor.execute("ALTER TABLE quick_notes ADD COLUMN expected_amount REAL DEFAULT 0")
            if "category" not in qcols:
                self.cursor.execute("ALTER TABLE quick_notes ADD COLUMN category TEXT")
            if "date" not in qcols:
                self.cursor.execute("ALTER TABLE quick_notes ADD COLUMN date TEXT")
            if "note" not in qcols:
                self.cursor.execute("ALTER TABLE quick_notes ADD COLUMN note TEXT")
            self.conn.commit()
        except Exception:
            pass
    def focus_next(self, current, form):
        if form == "live":
            order = ["item_name", "amount", "location_input", "quantity_input", "note"]
            screen = self.root.get_screen("addlive")
        else:
            order = ["note_item", "note_amount", "note_text"]
            screen = self.root.get_screen("addnote")
        for i, name in enumerate(order):
            if screen.ids.get(name) is current:
                nxt = order[(i+1) % len(order)]
                screen.ids[nxt].focus = True
                return
        screen.ids[order[0]].focus = True
    def open_calendar(self, which):
        current = self.live_date if which == "live" else self.note_date
        def on_pick(dstr):
            if which == "live":
                self.live_date = dstr
                self.root.get_screen("addlive").ids.date_btn.text = "Date: " + dstr + " - tap to change"
            else:
                self.note_date = dstr
                self.root.get_screen("addnote").ids.note_date_btn.text = "Date: " + dstr + " - tap to change"
        CalendarPopup(current, on_pick).open()
    def update_total_label(self):
        try:
            s = self.root.get_screen("addlive")
            atxt = s.ids.amount.text.strip()
            qtxt = s.ids.quantity_input.text.strip()
            unit = float(atxt) if atxt else 0.0
            qty = int(float(qtxt)) if qtxt else 1
            if qty < 1: qty = 1
            total = unit * qty
            if qty == 1:
                s.ids.total_label.text = "Total: $" + format(total, ",.2f")
            else:
                s.ids.total_label.text = "Total: $" + format(total, ",.2f") + "  (" + str(qty) + " x $" + format(unit, ",.2f") + ")"
        except Exception:
            pass
    def go_back(self):
        self.editing_live_id = None
        self.editing_note_id = None
        self.load_live()
        self.load_notes()
        self.root.current = "dashboard"
    def open_add_live(self):
        self.editing_live_id = None
        s = self.root.get_screen("addlive")
        s.ids.item_name.text = ""
        s.ids.amount.text = ""
        s.ids.category.text = "Food"
        self.live_date = today_str()
        s.ids.date_btn.text = "Date: " + self.live_date + " - tap to change"
        s.ids.refund_check.active = False
        s.ids.note.text = ""
        try:
            s.ids.location_input.text = ""
            s.ids.quantity_input.text = "1"
            s.ids.total_label.text = "Total: $0.00"
        except Exception:
            pass
        self.root.current = "addlive"
    def save_live(self):
        s = self.root.get_screen("addlive")
        item = s.ids.item_name.text.strip()
        amount_text = s.ids.amount.text.strip()
        category = s.ids.category.text.strip() or "Other"
        note = s.ids.note.text.strip()
        refund = 1 if s.ids.refund_check.active else 0
        try:
            location = s.ids.location_input.text.strip()
        except Exception:
            location = ""
        try:
            qtxt = s.ids.quantity_input.text.strip()
            quantity = int(float(qtxt)) if qtxt else 1
            if quantity < 1: quantity = 1
        except Exception:
            quantity = 1
        # Amount box = price per piece. Total = price x pieces.
        unit_price = float(amount_text) if amount_text else 0.0
        total_amount = unit_price * quantity
        if not item:
            self.show_message("Need item", "What did you buy? Type item name.")
            return
        amount = total_amount
        if self.editing_live_id:
            self.cursor.execute("UPDATE transactions SET amount=?, category=?, note=?, date=?, item_name=?, refund_check=?, location=?, quantity=?, unit_price=? WHERE id=?", (amount, category, note, self.live_date, item, refund, location, quantity, unit_price, self.editing_live_id))
        else:
            self.cursor.execute("INSERT INTO transactions (amount, category, note, date, item_name, refund_check, location, quantity, unit_price) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", (amount, category, note, self.live_date, item, refund, location, quantity, unit_price))
        self.conn.commit()
        self.editing_live_id = None
        self.show_message("Saved", "Live entry saved. You can check it later for refund.")
        self.load_live()
    def edit_live(self, row_id):
        self.cursor.execute("SELECT amount, category, note, date, item_name, refund_check, location, quantity, unit_price FROM transactions WHERE id=?", (row_id,))
        r = self.cursor.fetchone()
        if not r: return
        amount, category, note, dstr, item, refund = r[0], r[1], r[2], r[3], r[4], r[5]
        loc_val = r[6] if len(r) > 6 else ""
        qty_val = r[7] if len(r) > 7 else 1
        unit_val = r[8] if len(r) > 8 and r[8] else amount
        self.editing_live_id = row_id
        self.live_date = dstr or today_str()
        s = self.root.get_screen("addlive")
        s.ids.item_name.text = item or ""
        s.ids.amount.text = str(amount) if amount else ""
        s.ids.category.text = category or "Other"
        s.ids.date_btn.text = "Date: " + self.live_date + " - tap to change"
        s.ids.refund_check.active = bool(refund)
        s.ids.note.text = note or ""
        try:
            s.ids.location_input.text = loc_val or ""
            s.ids.quantity_input.text = str(qty_val) if qty_val else "1"
            # Show unit price in Amount box, total is calculated on save
            s.ids.amount.text = str(unit_val) if unit_val else str(amount)
        except Exception:
            pass
        self.update_total_label()
        self.root.current = "addlive"
    def delete_live(self, row_id):
        self.cursor.execute("DELETE FROM transactions WHERE id=?", (row_id,))
        self.conn.commit()
        self.load_live()
    def show_refund_list(self):
        self.cursor.execute("SELECT item_name, amount, category, date, note FROM transactions WHERE refund_check=1 ORDER BY date DESC")
        rows = self.cursor.fetchall()
        if not rows:
            self.show_message("Refund List - empty", "No entries ticked for refund check.")
            return
        parts = []
        for r in rows:
            parts.append("- " + str(r[0]) + " - $" + format(r[1], ".2f") + " | " + str(r[2]) + " | " + str(r[3]))
        txt = chr(10).join(parts)
        self.show_message("Refund / Settlement Check List", txt[:800])
    def toggle_date_group(self, dstr):
        if dstr in self.collapsed_dates:
            self.collapsed_dates.remove(dstr)
        else:
            self.collapsed_dates.add(dstr)
        self.load_live()
    def load_live(self):
        box = self.root.get_screen("dashboard").ids.transaction_list
        box.clear_widgets()
        self.cursor.execute("SELECT id, amount, category, note, date, item_name, refund_check, location, quantity, unit_price FROM transactions ORDER BY date DESC, id DESC")
        rows = self.cursor.fetchall()
        total = sum(r[1] for r in rows)
        self.root.get_screen("dashboard").ids.monthly_expense.text = "Total Spent (Live): $" + format(total, ",.2f") + "  |  " + str(len(rows)) + " entries"
        if not rows:
            box.add_widget(Label(text="No live entries yet. Tap + Live Entry.", font_size=16, size_hint_y=None, height=44))
            return
        # Group by date first, so collapse hides ALL entries of that day
        grouped = {}
        order = []
        for r in rows:
            dstr = r[4]
            if dstr not in grouped:
                grouped[dstr] = []
                order.append(dstr)
            grouped[dstr].append(r)
        for dstr in order:
            day_rows = grouped[dstr]
            day_total = sum(x[1] for x in day_rows)
            is_collapsed = dstr in self.collapsed_dates
            arrow = "[+] " if is_collapsed else "[-] "
            state = "tap to show" if is_collapsed else "tap to hide"
            header = Button(text=arrow + pretty_date(dstr) + " - $" + format(day_total, ",.2f") + " - " + state, font_size=17, bold=True, size_hint_y=None, height=44, halign="left", valign="middle")
            header.text_size = (self.root.width-30, None)
            header.bind(on_release=lambda x, dd=dstr: self.toggle_date_group(dd))
            box.add_widget(header)
            if is_collapsed:
                continue
            for row_id, amount, category, note, dstr2, item, refund, loc_v, qty_v, unit_v in day_rows:
                refund_txt = "  [KEEP FOR REFUND]" if refund else ""
                qty_txt = " x" + str(qty_v) if qty_v and int(qty_v) != 1 else ""
                loc_txt = " @ " + str(loc_v) if loc_v else ""
                # amount stored = TOTAL (unit x qty). Show total + breakdown if qty > 1
                if qty_v and int(qty_v) > 1 and unit_v:
                    breakdown = " (" + str(qty_v) + " x $" + format(unit_v, ",.2f") + ")"
                else:
                    breakdown = ""
                row_box = BoxLayout(orientation="vertical", size_hint_y=None, height=78, spacing=2)
                main_txt = str(item or "Untitled") + qty_txt + "  -  $" + format(amount, ",.2f") + breakdown + "  |  " + str(category or "Other") + loc_txt + refund_txt
                lbl = Label(text=main_txt, font_size=16, halign="left", valign="middle", size_hint_y=None, height=28)
                lbl.text_size = (self.root.width-30, None)
                row_box.add_widget(lbl)
                if note:
                    nlbl = Label(text=note, font_size=14, halign="left", valign="middle", size_hint_y=None, height=20)
                    nlbl.text_size = (self.root.width-30, None)
                    row_box.add_widget(nlbl)
                btn_row = BoxLayout(size_hint_y=None, height=28, spacing=8)
                e = Button(text="Edit", font_size=14); d = Button(text="Delete", font_size=14)
                e.bind(on_release=lambda x, rid=row_id: self.edit_live(rid))
                d.bind(on_release=lambda x, rid=row_id: self.delete_live(rid))
                btn_row.add_widget(e); btn_row.add_widget(d)
                row_box.add_widget(btn_row)
                box.add_widget(row_box)
    def open_add_note(self):
        self.editing_note_id = None
        s = self.root.get_screen("addnote")
        s.ids.note_item.text = ""; s.ids.note_amount.text = ""; s.ids.note_category.text = "Food"
        self.note_date = today_str()
        s.ids.note_date_btn.text = "Date: " + self.note_date + " - tap to change"
        s.ids.note_text.text = ""
        self.root.current = "addnote"
    def save_note(self):
        s = self.root.get_screen("addnote")
        item = s.ids.note_item.text.strip()
        amt_txt = s.ids.note_amount.text.strip()
        category = s.ids.note_category.text.strip() or "Other"
        note = s.ids.note_text.text.strip()
        if not item and not note:
            self.show_message("Need something", "Type what to buy, or a reminder.")
            return
        if not item: item = note[:30]
        try: amt = float(amt_txt) if amt_txt else 0.0
        except Exception: amt = 0.0
        if self.editing_note_id:
            self.cursor.execute("UPDATE quick_notes SET item_name=?, expected_amount=?, category=?, date=?, note=? WHERE id=?", (item, amt, category, self.note_date, note, self.editing_note_id))
        else:
            self.cursor.execute("INSERT INTO quick_notes (item_name, expected_amount, category, date, note) VALUES (?, ?, ?, ?, ?)", (item, amt, category, self.note_date, note))
        self.conn.commit()
        self.editing_note_id = None
        self.show_message("Note saved", "Quick Note saved. It is NOT counted in spending.")
        self.load_notes()
    def edit_note(self, row_id):
        self.cursor.execute("SELECT item_name, expected_amount, category, date, note FROM quick_notes WHERE id=?", (row_id,))
        r = self.cursor.fetchone()
        if not r: return
        item, amt, cat, dstr, note = r
        self.editing_note_id = row_id
        self.note_date = dstr or today_str()
        s = self.root.get_screen("addnote")
        s.ids.note_item.text = item or ""
        s.ids.note_amount.text = "" if not amt else str(amt)
        s.ids.note_category.text = cat or "Other"
        s.ids.note_date_btn.text = "Date: " + self.note_date + " - tap to change"
        s.ids.note_text.text = note or ""
        self.root.current = "addnote"
    def delete_note(self, row_id):
        self.cursor.execute("DELETE FROM quick_notes WHERE id=?", (row_id,))
        self.conn.commit()
        self.load_notes()
    def complete_note_to_live(self, row_id):
        self.cursor.execute("SELECT item_name, expected_amount, category, date, note FROM quick_notes WHERE id=?", (row_id,))
        r = self.cursor.fetchone()
        if not r: return
        item, amt, cat, dstr, note = r
        self.cursor.execute("DELETE FROM quick_notes WHERE id=?", (row_id,))
        self.conn.commit()
        self.editing_live_id = None
        self.live_date = dstr or today_str()
        s = self.root.get_screen("addlive")
        s.ids.item_name.text = item or ""
        s.ids.amount.text = "" if not amt else str(amt)
        s.ids.category.text = cat or "Other"
        s.ids.date_btn.text = "Date: " + self.live_date + " - tap to change"
        s.ids.refund_check.active = False
        s.ids.note.text = note or ""
        self.load_notes()
        self.show_message("Bought it?", "Note moved to Live. Check amount and tap Save Live Entry.")
        self.root.current = "addlive"
    def load_notes(self):
        box = self.root.get_screen("quicknotes").ids.notes_list
        box.clear_widgets()
        self.cursor.execute("SELECT id, item_name, expected_amount, category, date, note, done FROM quick_notes ORDER BY date ASC, id DESC")
        rows = self.cursor.fetchall()
        self.root.get_screen("quicknotes").ids.notes_count.text = str(len(rows)) + " notes - tap Bought it when you buy it"
        if not rows:
            box.add_widget(Label(text="No quick notes. Tap + New Quick Note before going to market.", font_size=16, size_hint_y=None, height=44))
            return
        cur = None
        for row_id, item, amt, cat, dstr, note, done in rows:
            if dstr != cur:
                cur = dstr
                h = Label(text=pretty_date(dstr), font_size=18, bold=True, halign="left", valign="middle", size_hint_y=None, height=32)
                h.text_size = (self.root.width-30, None)
                box.add_widget(h)
            amt_txt = "  ~ $" + format(amt, ",.0f") if amt else ""
            row_box = BoxLayout(orientation="vertical", size_hint_y=None, height=82, spacing=2)
            main_txt = str(item or "Note") + "  |  " + str(cat or "Other") + amt_txt
            lbl = Label(text=main_txt, font_size=16, halign="left", valign="middle", size_hint_y=None, height=28)
            lbl.text_size = (self.root.width-30, None)
            row_box.add_widget(lbl)
            if note:
                nlbl = Label(text=note, font_size=14, halign="left", valign="middle", size_hint_y=None, height=20)
                nlbl.text_size = (self.root.width-30, None)
                row_box.add_widget(nlbl)
            btn_row = BoxLayout(size_hint_y=None, height=30, spacing=6)
            bought = Button(text="Bought it -> Live", font_size=13)
            e = Button(text="Edit", font_size=13); d = Button(text="Delete", font_size=13)
            bought.bind(on_release=lambda x, rid=row_id: self.complete_note_to_live(rid))
            e.bind(on_release=lambda x, rid=row_id: self.edit_note(rid))
            d.bind(on_release=lambda x, rid=row_id: self.delete_note(rid))
            btn_row.add_widget(bought); btn_row.add_widget(e); btn_row.add_widget(d)
            row_box.add_widget(btn_row)
            box.add_widget(row_box)
    def open_file_manager(self):
        # FIX: Always start in Downloads, not in the folder where main.py lives.
        # Pydroid runs from Download/Meta AI, so old code opened that folder only.
        start = "/storage/emulated/0/Download"
        if not os.path.exists(start):
            start = str(Path.home())
        content = BoxLayout(orientation="vertical", spacing=8, padding=8)
        content.add_widget(Label(text="Put CSV in Downloads first. Columns: item,amount,category,date,note,refund_check,location,quantity", font_size=14, size_hint_y=None, height=54))
        chooser = FileChooserListView(path=start, filters=["*.csv", "*.CSV"])
        content.add_widget(chooser)
        # Folder shortcuts - tap to jump
        folder_row = BoxLayout(size_hint_y=None, height=48, spacing=6)
        for label, fpath in [("Downloads", "/storage/emulated/0/Download"), ("Documents", "/storage/emulated/0/Documents"), ("Meta AI folder", "/storage/emulated/0/Download/Meta AI"), ("Internal", "/storage/emulated/0")]:
            fb = Button(text=label, font_size=13)
            fb.bind(on_release=lambda x, pp=fpath: setattr(chooser, "path", pp))
            folder_row.add_widget(fb)
        content.add_widget(folder_row)
        content.add_widget(Label(text="Current folder: tap a folder button above to change. CSV must be in Downloads to be easy to find.", font_size=13, size_hint_y=None, height=30))
        path_input = TextInput(hint_text="Or paste full path", multiline=False, font_size=15, size_hint_y=None, height=48)
        content.add_widget(path_input)
        btn_row = BoxLayout(size_hint_y=None, height=54, spacing=8)
        ok = Button(text="Import Selected CSV", font_size=16); cancel = Button(text="Cancel", font_size=16)
        btn_row.add_widget(ok); btn_row.add_widget(cancel)
        content.add_widget(btn_row)
        popup = Popup(title="Import CSV - Live entries", content=content, size_hint=(0.95, 0.92))
        def do_import(x):
            p = path_input.text.strip() or (chooser.selection[0] if chooser.selection else "")
            popup.dismiss()
            if p: self.import_csv(p)
            else: self.show_message("No file", "Select a CSV or paste its path.")
        ok.bind(on_release=do_import); cancel.bind(on_release=popup.dismiss)
        popup.open()
    def import_csv(self, path):
        try:
            df = pd.read_csv(path)
            cols = {str(c).lower().strip(): c for c in df.columns}
            amt_c = cols.get("amount") or cols.get("amt") or cols.get("value") or cols.get("price")
            cat_c = cols.get("category") or cols.get("cat") or cols.get("type")
            note_c = cols.get("note") or cols.get("description") or cols.get("remarks")
            date_c = cols.get("date") or cols.get("transaction_date")
            item_c = cols.get("item") or cols.get("item_name") or cols.get("name") or cols.get("title") or cols.get("product")
            refund_c = cols.get("refund_check") or cols.get("refund") or cols.get("keep_for_refund")
            imported = 0
            for _, row in df.iterrows():
                try:
                    amt = float(row[amt_c]) if amt_c and pd.notna(row[amt_c]) else 0.0
                    cat = str(row[cat_c]) if cat_c and pd.notna(row[cat_c]) else "Other"
                    note = str(row[note_c]) if note_c and pd.notna(row[note_c]) else ""
                    dstr = str(row[date_c]) if date_c and pd.notna(row[date_c]) else today_str()
                    try: dstr = pd.to_datetime(dstr).strftime("%Y-%m-%d")
                    except Exception: dstr = today_str()
                    item = str(row[item_c]) if item_c and pd.notna(row[item_c]) else (note[:30] if note else "Imported")
                    refund = 1 if refund_c and pd.notna(row[refund_c]) and str(row[refund_c]).lower() in ("1","true","yes","y") else 0
                    loc_c = cols.get("location") or cols.get("store") or cols.get("place") or cols.get("shop")
                    qty_c = cols.get("quantity") or cols.get("qty") or cols.get("pieces") or cols.get("count")
                    loc_v2 = str(row[loc_c]) if loc_c and pd.notna(row[loc_c]) else ""
                    try:
                        qty_v2 = int(float(row[qty_c])) if qty_c and pd.notna(row[qty_c]) else 1
                    except Exception:
                        qty_v2 = 1
                    # In CSV, amount = TOTAL already. Unit = total / qty so list shows breakdown correctly.
                    unit_v2 = amt / qty_v2 if qty_v2 else amt
                    self.cursor.execute("INSERT INTO transactions (amount, category, note, date, item_name, refund_check, location, quantity, unit_price) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", (amt, cat, note, dstr, item, refund, loc_v2, qty_v2, unit_v2))
                    imported += 1
                except Exception:
                    continue
            self.conn.commit(); self.load_live()
            self.show_message("Success", "Imported " + str(imported) + " live entries from: " + path)
        except Exception as e:
            self.show_message("Import failed", "Check file is in Downloads and ends with .csv. Error: " + str(e)[:200])
    def export_csv(self):
        try:
            df = get_df("transactions")
            if df.empty:
                self.show_message("Nothing to export", "No live entries yet.")
                return
            out = "/storage/emulated/0/Download/pocket_analytics_export.csv"  # Always Downloads, not Meta AI folder
            try:
                df.to_csv(out, index=False)
            except Exception:
                out = "pocket_analytics_export.csv"
                df.to_csv(out, index=False)
            self.show_message("Exported", "Saved to Downloads folder: " + out + " - Open Files app > Downloads to find it.")
        except Exception as e:
            self.show_message("Export failed", str(e)[:200])
    def load_analytics(self):
        a = self.root.get_screen("analytics")
        has_cat = create_category_chart()
        has_trend = create_monthly_trend()
        a.ids.category_image.source = "category_chart.png" if has_cat else ""
        a.ids.trend_image.source = "monthly_trend.png" if has_trend else ""
        if has_cat: a.ids.category_image.reload()
        if has_trend: a.ids.trend_image.reload()
        df = get_df("transactions")
        if df.empty:
            a.ids.score_label.text = "No live spending yet"
            a.ids.insights_label.text = "- Add a Live Entry to see analytics" + chr(10) + "- Quick Notes are not counted"
            return
        out_lines = []
        by_cat = df.groupby("category")["amount"].sum().sort_values(ascending=False)
        for cat, amt in by_cat.items():
            out_lines.append(str(cat) + ": $" + format(amt, ",.2f"))
        out_lines.append("")
        out_lines.append("Biggest category: " + str(by_cat.idxmax()))
        out_lines.append("Average live entry: $" + format(df["amount"].mean(), ".2f"))
        out_lines.append("Total live entries: " + str(len(df)))
        try:
            d = df.copy(); d["date"] = pd.to_datetime(d["date"], errors="coerce"); d["weekday"] = d["date"].dt.day_name()
            out_lines.append("Highest spending day: " + str(d.groupby("weekday")["amount"].sum().idxmax()))
        except Exception: pass
        total = df["amount"].sum()
        food_mask = df["category"].astype(str).str.lower().str.contains("food", na=False)
        food_ratio = (df[food_mask]["amount"].sum() / total * 100) if total > 0 else 0
        score = 100
        if food_ratio > 50:
            score -= 12
            out_lines.append("Food spending is high (>50%)")
        else:
            out_lines.append("Food spending under control")
        if "refund_check" in df.columns and df["refund_check"].sum() > 0:
            out_lines.append("Entries kept for refund check: " + str(int(df["refund_check"].sum())))
        a.ids.score_label.text = "Score: " + str(score) + "/100"
        final_lines = []
        for x in out_lines:
            final_lines.append("- " + str(x))
        a.ids.insights_label.text = chr(10).join(final_lines)
if __name__ == "__main__":
    TransactionTracker().run()

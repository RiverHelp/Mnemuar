import json
import os
import uuid
import math
from kivy.app import App
from kivy.uix.widget import Widget
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.button import Button
from kivy.uix.textinput import TextInput
from kivy.uix.label import Label
from kivy.graphics import Color, Ellipse, Line, Rectangle, RoundedRectangle
from kivy.uix.popup import Popup

class MnemuarCanvas(Widget):
    def __init__(self, app_instance, **kwargs):
        super(MnemuarCanvas, self).__init__(**kwargs)
        self.app = app_instance
        self.selected_node = None
        self.connecting_from = None
        self.drag_offset_x = 0
        self.drag_offset_y = 0

    def on_touch_down(self, touch):
        if touch.y > self.height - 70 or touch.y < 70:
            return super(MnemuarCanvas, self).on_touch_down(touch)

        x, y = touch.x, touch.y

        # Podwójne dotknięcie linii (edycja relacji)
        if touch.is_double_tap:
            for c_key, conn in self.app.connections.items():
                if conn["from"] in self.app.nodes and conn["to"] in self.app.nodes:
                    n1 = self.app.nodes[conn["from"]]
                    n2 = self.app.nodes[conn["to"]]
                    mid_x = (n1["x"] + n2["x"]) / 2
                    mid_y = (n1["y"] + n2["y"]) / 2
                    dist = math.sqrt((x - mid_x)**2 + (y - mid_y)**2)
                    if dist < 35:
                        self.app.open_connection_edit_popup(c_key)
                        return True

        clicked_node = None
        for nid, node in self.app.nodes.items():
            nx, ny = node["x"], node["y"]
            if nx - 80 <= x <= nx + 80 and ny - 40 <= y <= ny + 40:
                clicked_node = nid
                break

        if self.app.action_mode == "add":
            if not clicked_node:
                node_id = str(uuid.uuid4())
                self.app.nodes[node_id] = {
                    "title": self.app.pending_title or "Nowe Słowo",
                    "desc": self.app.pending_desc or "",
                    "x": x,
                    "y": y
                }
                self.app.action_mode = "select"
                self.app.pending_title = ""
                self.app.pending_desc = ""
                self.app.save_board()
                self.app.redraw()
            return True

        elif self.app.action_mode == "connect":
            if clicked_node:
                if not self.connecting_from:
                    self.connecting_from = clicked_node
                else:
                    if self.connecting_from != clicked_node:
                        c_key = f"{self.connecting_from}_{clicked_node}"
                        r_key = f"{clicked_node}_{self.connecting_from}"
                        if c_key not in self.app.connections and r_key not in self.app.connections:
                            self.app.connections[c_key] = {
                                "from": self.connecting_from,
                                "to": clicked_node,
                                "title": "",
                                "desc": ""
                            }
                            self.app.save_board()
                            self.app.open_connection_edit_popup(c_key)
                    self.connecting_from = None
                    self.app.action_mode = "select"
                self.app.redraw()
            return True

        else:
            if clicked_node:
                self.selected_node = clicked_node
                node = self.app.nodes[clicked_node]
                self.drag_offset_x = node["x"] - x
                self.drag_offset_y = node["y"] - y
                if touch.is_double_tap:
                    self.app.open_edit_popup(clicked_node)
            else:
                self.selected_node = None
            self.app.redraw()
            return True

    def on_touch_move(self, touch):
        if self.selected_node and self.app.action_mode == "select":
            node = self.app.nodes[self.selected_node]
            node["x"] = touch.x + self.drag_offset_x
            node["y"] = touch.y + self.drag_offset_y
            self.app.redraw()
            return True
        return super(MnemuarCanvas, self).on_touch_move(touch)

    def on_touch_up(self, touch):
        if self.selected_node:
            self.app.save_board()
        return super(MnemuarCanvas, self).on_touch_up(touch)


class MnemuarMobileApp(App):
    def build(self):
        self.data_dir = os.path.join(self.user_data_dir, "mnemuar_data")
        if not os.path.exists(self.data_dir):
            os.makedirs(self.data_dir)

        self.current_board = "Główny_Grymuar"
        self.nodes = {}
        self.connections = {}
        self.sources = set()
        
        self.action_mode = "select"
        self.pending_title = ""
        self.pending_desc = ""

        self.root_layout = FloatLayout()
        self.canvas_widget = MnemuarCanvas(self)
        self.root_layout.add_widget(self.canvas_widget)

        # GÓRNY PANEL (Menu i Zapisz)
        top_layout = FloatLayout(size_hint=(1, 0.08), pos_hint={'x': 0, 'top': 1})
        with top_layout.canvas.before:
            Color(0.01, 0.53, 0.81, 1)
            Rectangle(pos=top_layout.pos, size=top_layout.size)

        def make_top_btn(txt, x_pos, callback):
            b = Button(text=txt, size_hint=(0.3, 0.75), pos_hint={'x': x_pos, 'center_y': 0.5},
                       background_color=(1, 1, 1, 1), color=(0.01, 0.53, 0.81, 1), bold=True, font_size=14)
            b.bind(on_release=callback)
            return b

        top_layout.add_widget(make_top_btn("📂 Menu", 0.05, self.open_menu_popup))
        top_layout.add_widget(make_top_btn("💾 Zapisz", 0.65, lambda x: self.save_board()))
        self.root_layout.add_widget(top_layout)

        # DOLNY PANEL (Dodaj, Połącz, Źródło)
        bot_layout = FloatLayout(size_hint=(1, 0.08), pos_hint={'x': 0, 'y': 0})
        with bot_layout.canvas.before:
            Color(0.01, 0.53, 0.81, 1)
            Rectangle(pos=bot_layout.pos, size=bot_layout.size)

        def make_bot_btn(txt, x_pos, callback):
            b = Button(text=txt, size_hint=(0.3, 0.75), pos_hint={'x': x_pos, 'center_y': 0.5},
                       background_color=(1, 1, 1, 1), color=(0.01, 0.53, 0.81, 1), bold=True, font_size=14)
            b.bind(on_release=callback)
            return b

        bot_layout.add_widget(make_bot_btn("➕ Dodaj", 0.03, self.prompt_add_node))
        bot_layout.add_widget(make_bot_btn("🔗 Połącz", 0.35, self.toggle_connect_mode))
        bot_layout.add_widget(make_bot_btn("⭐ Źródło", 0.67, self.toggle_source))
        self.root_layout.add_widget(bot_layout)

        self.load_board()
        return self.root_layout

    def get_file_path(self, board_name=None):
        name = board_name or self.current_board
        return os.path.join(self.data_dir, f"{name}.json")

    def save_board(self):
        data = {"nodes": self.nodes, "connections": self.connections, "sources": list(self.sources)}
        with open(self.get_file_path(), "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False)

    def load_board(self, board_name=None):
        if board_name:
            self.current_board = board_name
        self.nodes, self.connections, self.sources = {}, {}, set()
        path = self.get_file_path()
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8") as f:
                try:
                    data = json.load(f)
                    self.nodes = data.get("nodes", {})
                    self.connections = data.get("connections", {})
                    self.sources = set(data.get("sources", []))
                except:
                    pass
        self.redraw()

    def calculate_temperatures(self):
        distances = {nid: float('inf') for nid in self.nodes}
        queue = []
        for src in self.sources:
            if src in distances:
                distances[src] = 0
                queue.append(src)
        
        adj = {nid: [] for nid in self.nodes}
        for conn in self.connections.values():
            u, v = conn["from"], conn["to"]
            if u in adj and v in adj:
                adj[u].append(v)
                adj[v].append(u)
                
        while queue:
            curr = queue.pop(0)
            for nxt in adj[curr]:
                if distances[curr] + 1 < distances[nxt]:
                    distances[nxt] = distances[curr] + 1
                    queue.append(nxt)
        return distances

    def get_color_from_temp(self, dist):
        if dist == float('inf'): return (0.01, 0.53, 0.81, 1)
        if dist == 0: return (0.9, 0.22, 0.21, 1)
        palette = [(0.98, 0.55, 0.0, 1), (0.98, 0.75, 0.18, 1), (0.0, 0.67, 0.75, 1), (0.01, 0.53, 0.81, 1)]
        return palette[min(dist - 1, len(palette) - 1)]

    def redraw(self):
        self.canvas_widget.canvas.clear()
        distances = self.calculate_temperatures()

        with self.canvas_widget.canvas:
            Color(1, 1, 1, 1)
            Rectangle(pos=self.canvas_widget.pos, size=self.canvas_widget.size)

            # Rysowanie łuków
            for c_key, conn in self.connections.items():
                if conn["from"] in self.nodes and conn["to"] in self.nodes:
                    n1 = self.nodes[conn["from"]]
                    n2 = self.nodes[conn["to"]]
                    dist = min(distances.get(conn["from"], 99), distances.get(conn["to"], 99))
                    rgba = self.get_color_from_temp(dist)
                    
                    Color(rgba[0], rgba[1], rgba[2], 1)
                    mid_x = (n1["x"] + n2["x"]) / 2
                    mid_y = (n1["y"] + n2["y"]) / 2
                    dx = n2["x"] - n1["x"]
                    dy = n2["y"] - n1["y"]
                    ctrl_x = mid_x - (dy * 0.18)
                    ctrl_y = mid_y + (dx * 0.18)
                    
                    Line(bezier=(n1["x"], n1["y"], ctrl_x, ctrl_y, n2["x"], n2["y"]), width=4, smooth=True)

            # Rysowanie węzłów
            for nid, node in self.nodes.items():
                dist = distances.get(nid, float('inf'))
                rgba = self.get_color_from_temp(dist)
                Color(rgba[0], rgba[1], rgba[2], 1)
                RoundedRectangle(pos=(node["x"] - 75, node["y"] - 35), size=(150, 70), radius=[35])

        # Etykiety tekstowe węzłów
        self.canvas_widget.clear_widgets()
        for nid, node in self.nodes.items():
            lbl = Label(
                text=node["title"],
                pos=(node["x"] - 75, node["y"] - 35),
                size=(150, 70),
                halign="center",
                valign="middle",
                color=(1, 1, 1, 1)
            )
            self.canvas_widget.add_widget(lbl)

        # Etykiety na liniach
        for c_key, conn in self.connections.items():
            if conn.get("title") and conn["from"] in self.nodes and conn["to"] in self.nodes:
                n1 = self.nodes[conn["from"]]
                n2 = self.nodes[conn["to"]]
                mid_x = (n1["x"] + n2["x"]) / 2
                mid_y = (n1["y"] + n2["y"]) / 2
                lbl_conn = Label(
                    text=conn["title"],
                    pos=(mid_x - 50, mid_y - 15),
                    size=(100, 30),
                    halign="center",
                    valign="middle",
                    color=(0.1, 0.1, 0.1, 1),
                    font_size=12
                )
                self.canvas_widget.add_widget(lbl_conn)

    def prompt_add_node(self, instance):
        content = BoxLayout(orientation='vertical', padding=15, spacing=10)
        content.add_widget(Label(text="Słowo kluczowe:", color=(0,0,0,1), size_hint_y=None, height=30))
        ti_title = TextInput(text="", hint_text="Wpisz pojęcie", multiline=False, size_hint_y=None, height=45)
        content.add_widget(ti_title)

        content.add_widget(Label(text="Definicja / Notatka mnemotechniczna:", color=(0,0,0,1), size_hint_y=None, height=30))
        ti_desc = TextInput(text="", hint_text="Wpisz treść", size_hint_y=None, height=90)
        content.add_widget(ti_desc)

        popup = Popup(title="Nowe Słowo", content=content, size_hint=(0.85, 0.6))
        btn = Button(text="Wskaż miejsce na ekranie", size_hint_y=None, height=50, background_color=(0.01, 0.53, 0.81, 1))
        
        def confirm(btn_instance):
            if ti_title.text.strip():
                self.pending_title = ti_title.text.strip()
                self.pending_desc = ti_desc.text.strip()
                self.action_mode = "add"
                popup.dismiss()

        btn.bind(on_release=confirm)
        content.add_widget(btn)
        popup.open()

    def toggle_connect_mode(self, instance):
        if not self.nodes: return
        self.action_mode = "connect"
        self.canvas_widget.connecting_from = None

    def toggle_source(self, instance):
        sel = self.canvas_widget.selected_node
        if not sel: return
        if sel in self.sources:
            self.sources.remove(sel)
        else:
            self.sources.add(sel)
        self.save_board()
        self.redraw()

    def open_edit_popup(self, nid):
        node = self.nodes[nid]
        content = BoxLayout(orientation='vertical', padding=15, spacing=10)
        content.add_widget(Label(text="Edytuj słowo kluczowe:", color=(0,0,0,1), size_hint_y=None, height=30))
        ti_title = TextInput(text=node["title"], multiline=False, size_hint_y=None, height=45)
        content.add_widget(ti_title)

        content.add_widget(Label(text="Edytuj definicję / notatkę:", color=(0,0,0,1), size_hint_y=None, height=30))
        ti_desc = TextInput(text=node.get("desc", ""), size_hint_y=None, height=90)
        content.add_widget(ti_desc)

        popup = Popup(title="Edycja Pojęcia", content=content, size_hint=(0.85, 0.6))
        btn = Button(text="Zapisz zmiany", size_hint_y=None, height=50, background_color=(0.01, 0.53, 0.81, 1))
        
        def save(btn_instance):
            node["title"] = ti_title.text.strip()
            node["desc"] = ti_desc.text.strip()
            self.save_board()
            popup.dismiss()
            self.redraw()

        btn.bind(on_release=save)
        content.add_widget(btn)
        popup.open()

    def open_connection_edit_popup(self, c_key):
        conn = self.connections[c_key]
        content = BoxLayout(orientation='vertical', padding=15, spacing=10)
        content.add_widget(Label(text="Nazwa relacji / linii:", color=(0,0,0,1), size_hint_y=None, height=30))
        ti_title = TextInput(text=conn.get("title", ""), multiline=False, size_hint_y=None, height=45)
        content.add_widget(ti_title)

        content.add_widget(Label(text="Opis relacji / definicja linii:", color=(0,0,0,1), size_hint_y=None, height=30))
        ti_desc = TextInput(text=conn.get("desc", ""), size_hint_y=None, height=90)
        content.add_widget(ti_desc)

        popup = Popup(title="Edycja Połączenia", content=content, size_hint=(0.8, 0.55))
        btn = Button(text="Zapisz relację", size_hint_y=None, height=50, background_color=(0.01, 0.53, 0.81, 1))
        
        def save(inst):
            conn["title"] = ti_title.text.strip()
            conn["desc"] = ti_desc.text.strip()
            self.save_board()
            popup.dismiss()
            self.redraw()

        btn.bind(on_release=save)
        content.add_widget(btn)
        popup.open()

    def open_menu_popup(self, instance):
        content = BoxLayout(orientation='vertical', padding=15, spacing=10)
        content.add_widget(Label(text=f"Obecna tablica: {self.current_board}", color=(0,0,0,1), size_hint_y=None, height=30))
        
        # Globalna wyszukiwarka pojęć we wszystkich tablicach
        ti_search = TextInput(hint_text="🔍 Wpisz pojęcie, aby znaleźć tablicę...", multiline=False, size_hint_y=None, height=40)
        
        search_results_box = BoxLayout(orientation='vertical', size_hint_y=None, spacing=5)
        search_results_box.bind(minimum_height=search_results_box.setter('height'))

        def do_global_search(instance, value):
            query = value.strip().lower()
            search_results_box.clear_widgets()
            if not query:
                return
            
            # Przeszukaj wszystkie pliki JSON w folderze danych
            files = [f for f in os.listdir(self.data_dir) if f.endswith('.json')]
            found_count = 0
            for f_name in files:
                b_name = f_name[:-5]
                path = os.path.join(self.data_dir, f_name)
                try:
                    with open(path, "r", encoding="utf-8") as f:
                        data = json.load(f)
                        nodes = data.get("nodes", {})
                        # Sprawdź czy pojęcie jest w węzłach tej tablicy
                        match = any(query in n.get("title", "").lower() or query in n.get("desc", "").lower() for n in nodes.values())
                        if match:
                            found_count += 1
                            btn_res = Button(text=f"📌 Znaleziono w tablicy: {b_name}", size_hint_y=None, height=40, background_color=(0.15, 0.6, 0.8, 1))
                            btn_res.bind(on_release=lambda inst, bn=b_name: [self.load_board(bn), popup.dismiss()])
                            search_results_box.add_widget(btn_res)
                except:
                    pass
            
            if found_count == 0:
                lbl_none = Label(text="Brak wyników w tablicach", color=(0.3,0.3,0.3,1), size_hint_y=None, height=30)
                search_results_box.add_widget(lbl_none)

        ti_search.bind(text=do_global_search)
        content.add_widget(ti_search)

        # Kontener na wyniki wyszukiwania
        scroll_search = ScrollView(size_hint=(1, 0.25))
        scroll_search.add_widget(search_results_box)
        content.add_widget(scroll_search)

        btn_new = Button(text="✨ Stwórz nową tablicę", size_hint_y=None, height=45, background_color=(0.01, 0.53, 0.81, 1))
        
        def create_new(b):
            popup.dismiss()
            c2 = BoxLayout(orientation='vertical', padding=15, spacing=10)
            c2.add_widget(Label(text="Nazwa nowej tablicy:", color=(0,0,0,1), size_hint_y=None, height=30))
            ti_name = TextInput(text="", multiline=False, size_hint_y=None, height=45)
            c2.add_widget(ti_name)
            p2 = Popup(title="Nowa Tablica", content=c2, size_hint=(0.8, 0.4))
            
            def confirm_create(inst):
                name = ti_name.text.strip()
                if name:
                    self.current_board = name
                    self.nodes = {}
                    self.connections = {}
                    self.sources = set()
                    self.save_board()
                    p2.dismiss()
                    self.redraw()
            
            btn_c = Button(text="Utwórz", size_hint_y=None, height=45, background_color=(0.01, 0.53, 0.81, 1))
            btn_c.bind(on_release=confirm_create)
            c2.add_widget(btn_c)
            p2.open()

        btn_new.bind(on_release=create_new)
        content.add_widget(btn_new)

        content.add_widget(Label(text="Twoje zapisane tablice:", color=(0,0,0,1), size_hint_y=None, height=30))

        scroll = ScrollView(size_hint=(1, 0.35))
        list_box = BoxLayout(orientation='vertical', size_hint_y=None, spacing=5)
        list_box.bind(minimum_height=list_box.setter('height'))

        files = [f[:-5] for f in os.listdir(self.data_dir) if f.endswith('.json')]
        for fname in files:
            row = BoxLayout(orientation='horizontal', size_hint_y=None, height=45, spacing=5)
            
            b_load = Button(text=fname, background_color=(0.15, 0.6, 0.8, 1))
            b_load.bind(on_release=lambda inst, fn=fname: [self.load_board(fn), popup.dismiss()])
            row.add_widget(b_load)

            b_del = Button(text="❌", size_hint_x=None, width=50, background_color=(0.9, 0.2, 0.2, 1))
            def confirm_delete(inst, fn=fname):
                c_del = BoxLayout(orientation='vertical', padding=15, spacing=10)
                c_del.add_widget(Label(text=f"Na pewno usunąć '{fn}'?", color=(0,0,0,1), size_hint_y=None, height=40))
                p_del = Popup(title="Potwierdzenie usunięcia", content=c_del, size_hint=(0.75, 0.35))
                
                def do_delete(x):
                    path = self.get_file_path(fn)
                    if os.path.exists(path):
                        os.remove(path)
                    p_del.dismiss()
                    popup.dismiss()
                    self.open_menu_popup(None)

                btn_yes = Button(text="Tak, usuń", size_hint_y=None, height=40, background_color=(0.9, 0.2, 0.2, 1))
                btn_yes.bind(on_release=do_delete)
                c_del.add_widget(btn_yes)
                p_del.open()

            b_del.bind(on_release=confirm_delete)
            row.add_widget(b_del)
            list_box.add_widget(row)

        scroll.add_widget(list_box)
        content.add_widget(scroll)

        popup = Popup(title="Zarządzanie Tablicami (Menu)", content=content, size_hint=(0.9, 0.85))
        popup.open()


if __name__ == '__main__':
    MnemuarMobileApp().run()

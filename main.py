import json, os, random
from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.graphics import Color, Rectangle, Ellipse
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.label import Label
from kivy.uix.screenmanager import ScreenManager, Screen

SAVE_FILE = "drift_save.json"
CARS = [
    {"name": "Старый Хэтч", "color": (0.2, 0.7, 1, 1), "speed": 1.0, "steer": 1.0, "price": 0},
    {"name": "Уличный Купе", "color": (0.2, 0.95, 0.3, 1), "speed": 1.2, "steer": 1.2, "price": 50},
    {"name": "Дрифт-Корч", "color": (1, 0.3, 0.2, 1), "speed": 1.4, "steer": 1.45, "price": 150},
    {"name": "Ночной Гиперкар", "color": (1, 0.85, 0.1, 1), "speed": 1.7, "steer": 1.6, "price": 350},
]

def load_data():
    if os.path.exists(SAVE_FILE):
        try:
            with open(SAVE_FILE, "r") as f: return json.load(f)
        except Exception: pass
    return {"coins": 0, "best": 0, "unlocked":, "selected": 0}

def save_data(data):
    with open(SAVE_FILE, "w") as f: json.dump(data, f)

class MenuScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        layout = BoxLayout(orientation="vertical", padding=40, spacing=20)
        title = Label(text="NIGHT DRIFT\nDELIVERY", font_size="36sp", bold=True, halign="center", color=(1, 0.8, 0.1, 1))
        self.stats = Label(text="", font_size="20sp")
        btn_play = Button(text="ВЫЕХАТЬ НА ЗАКАЗ", font_size="24sp", size_hint=(1, 0.25), background_color=(0.1, 0.75, 0.3, 1))
        btn_play.bind(on_press=lambda x: setattr(self.manager, "current", "game"))
        btn_garage = Button(text="ГАРАЖ И ТАЧКИ", font_size="22sp", size_hint=(1, 0.2), background_color=(0.2, 0.5, 0.95, 1))
        btn_garage.bind(on_press=lambda x: setattr(self.manager, "current", "garage"))
        layout.add_widget(title)
        layout.add_widget(self.stats)
        layout.add_widget(btn_play)
        layout.add_widget(btn_garage)
        self.add_widget(layout)

    def on_pre_enter(self):
        d = load_data()
        self.stats.text = f"Тачка: {CARS[d['selected']]['name']}\nРекорд: {d['best']} м | Деньги: ${d['coins']}"

class GarageScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.box = BoxLayout(orientation="vertical", padding=30, spacing=12)
        self.add_widget(self.box)

    def on_pre_enter(self):
        self.box.clear_widgets()
        d = load_data()
        self.box.add_widget(Label(text=f"ГАРАЖ (Баланс: ${d['coins']})", font_size="26sp", size_hint=(1, 0.15)))
        for idx, car in enumerate(CARS):
            if d["selected"] == idx: txt, col = f"{car['name']} [ВЫБРАНА]", (0.1, 0.8, 0.3, 1)
            elif idx in d["unlocked"]: txt, col = f"{car['name']} — Сесть", (0.2, 0.6, 1, 1)
            else: txt, col = f"{car['name']} — Купить (${car['price']})", (0.4, 0.4, 0.45, 1)
            btn = Button(text=txt, font_size="19sp", background_color=col)
            btn.bind(on_press=lambda inst, i=idx: self.action(i))
            self.box.add_widget(btn)
        back = Button(text="НАЗАД", font_size="20sp", size_hint=(1, 0.18), background_color=(0.85, 0.2, 0.2, 1))
        back.bind(on_press=lambda x: setattr(self.manager, "current", "menu"))
        self.box.add_widget(back)

    def action(self, idx):
        d = load_data()
        if idx in d["unlocked"]: d["selected"] = idx
        elif d["coins"] >= CARS[idx]["price"]:
            d["coins"] -= CARS[idx]["price"]
            d["unlocked"].append(idx)
            d["selected"] = idx
        save_data(d)
        self.on_pre_enter()

class GameScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.ui = FloatLayout()
        self.hud = Label(text="", font_size="19sp", pos_hint={"top": 0.98}, size_hint=(1, 0.1))
        self.nitro_btn = Button(text="НИТРО", font_size="20sp", bold=True, size_hint=(0.28, 0.12), pos_hint={"right": 0.96, "y": 0.04}, background_color=(1, 0.4, 0, 1))
        self.nitro_btn.bind(on_press=self.activate_nitro)
        self.ui.add_widget(self.hud)
        self.ui.add_widget(self.nitro_btn)
        self.add_widget(self.ui)
        self.event = None

    def on_enter(self):
        d = load_data()
        car = CARS[d["selected"]]
        self.car_color, self.speed_mult, self.steer_mult = car["color"], car["speed"], car["steer"]
        self.road_margin = Window.width * 0.12
        self.road_w = Window.width - self.road_margin * 2
        self.car_w = self.road_w * 0.14
        self.car_h = self.car_w * 1.7
        self.car_x = Window.width / 2 - self.car_w / 2
        self.car_y = Window.height * 0.18
        self.steer_dir, self.nitro_timer, self.distance, self.cash, self.line_offset, self.spawn_t = 0, 0, 0, 0, 0, 0
        self.base_speed = Window.height * 0.45 * self.speed_mult
        self.traffic, self.pickups, self.game_over = [], [], False
        self.event = Clock.schedule_interval(self.update, 1.0 / 60.0)

    def on_leave(self):
        if self.event: self.event.cancel()

    def activate_nitro(self, instance):
        if not self.game_over and self.nitro_timer <= 0: self.nitro_timer = 2.0

    def on_touch_down(self, touch):
        if self.game_over:
            self.manager.current = "menu"
            return True
        if self.nitro_btn.collide_point(*touch.pos): return super().on_touch_down(touch)
        self.steer_dir = -1 if touch.x < Window.width / 2 else 1
        return True

    def on_touch_up(self, touch):
        self.steer_dir = 0
        return super().on_touch_up(touch)

    def update(self, dt):
        if self.game_over: return
        cur_speed = self.base_speed * (1.7 if self.nitro_timer > 0 else 1.0)
        if self.nitro_timer > 0: self.nitro_timer -= dt
        self.base_speed += dt * 4
        self.distance += (cur_speed * dt) / 20.0
        self.line_offset = (self.line_offset - cur_speed * dt) % 120
        self.car_x = max(self.road_margin, min(Window.width - self.road_margin - self.car_w, self.car_x + self.steer_dir * Window.width * 0.75 * self.steer_mult * dt))
        self.spawn_t -= dt
        if self.spawn_t <= 0:
            self.spawn_t = random.uniform(0.75, 1.35)
            lx = random.uniform(self.road_margin + 5, Window.width - self.road_margin - self.car_w - 5)
            self.traffic.append([lx, Window.height + 50, self.car_w, self.car_h, random.choice([(0.9,0.2,0.2,1),(0.8,0.8,0.85,1),(0.6,0.2,0.9,1)])])
            if random.random() < 0.75:
                px = random.uniform(self.road_margin + 10, Window.width - self.road_margin - self.car_w - 10)
                self.pickups.append([px, Window.height + 160, self.car_w * 0.65, random.random() < 0.35])
        for t in self.traffic[:]:
            t[1] -= cur_speed * 0.75 * dt
            if t[1] + t[3] < 0: self.traffic.remove(t)
            elif self.car_x < t[0]+t[2] and self.car_x+self.car_w > t[0] and self.car_y < t[1]+t[3] and self.car_y+self.car_h > t[1]: self.crash()
        for p in self.pickups[:]:
            p[1] -= cur_speed * dt
            if p[1] + p[2] < 0: self.pickups.remove(p)
            elif self.car_x < p[0]+p[2] and self.car_x+self.car_w > p[0] and self.car_y < p[1]+p[2] and self.car_y+self.car_h > p[1]:
                self.pickups.remove(p)
                self.cash += 15 if p[3] else 5
        self.hud.text = f"{int(self.distance)} м | ${self.cash} | Нитро: {'ДА' if self.nitro_timer > 0 else 'ГОТОВО'}"
        self.draw()

    def draw(self):
        self.canvas.before.clear()
        with self.canvas.before:
            Color(0.05, 0.08, 0.06, 1); Rectangle(pos=(0, 0), size=Window.size)
            Color(0.14, 0.14, 0.17, 1); Rectangle(pos=(self.road_margin, 0), size=(self.road_w, Window.height))
            Color(0.9, 0.6, 0.1, 1); Rectangle(pos=(self.road_margin - 6, 0), size=(6, Window.height)); Rectangle(pos=(Window.width - self.road_margin, 0), size=(6, Window.height))
            Color(1, 1, 1, 0.4)
            y = self.line_offset - 120
            while y < Window.height: Rectangle(pos=(Window.width / 2 - 4, y), size=(8, 60)); y += 120
            for p in self.pickups:
                if p[3]: Color(0.1, 0.9, 0.4, 1); Rectangle(pos=(p[0], p[1]), size=(p[2], p[2]))
                else: Color(1, 0.85, 0.1, 1); Ellipse(pos=(p[0], p[1]), size=(p[2], p[2]))
            for t in self.traffic: Color(*t[4]); Rectangle(pos=(t[0], t[1]), size=(t[2], t[3]))
            if self.nitro_timer > 0: Color(0.1, 0.8, 1, 1); Rectangle(pos=(self.car_x + self.car_w * 0.25, self.car_y - 25), size=(self.car_w * 0.5, 25))
            Color(*self.car_color); Rectangle(pos=(self.car_x, self.car_y), size=(self.car_w, self.car_h))

    def crash(self):
        self.game_over = True
        d = load_data(); d["coins"] += self.cash
        if int(self.distance) > d["best"]: d["best"] = int(self.distance)
        save_data(d)
        self.hud.text = f"АВАРИЯ! {int(self.distance)} м (+${self.cash})\nНажми на экран для выхода"

class NightDriftApp(App):
    def build(self):
        sm = ScreenManager()
        sm.add_widget(MenuScreen(name="menu")); sm.add_widget(GameScreen(name="game")); sm.add_widget(GarageScreen(name="garage"))
        return sm

if __name__ == "__main__":
    NightDriftApp().run()

import tkinter as tk
import random
import heapq
import math
from collections import deque
from dataclasses import dataclass

# ==========================================
# CONFIGURATION
# ==========================================
WINDOW_WIDTH = 1200  # Wider window
WINDOW_HEIGHT = 900  # Taller window
CENTER_X = WINDOW_WIDTH // 2
CENTER_Y = WINDOW_HEIGHT // 2

# Entrance Coordinates (Top, Bottom-Left, Left)
POS_FIFO_NORTH = (CENTER_X, 100)
POS_PRIORITY_SOUTH = (300, 750)
POS_FREQUENT_WEST = (150, CENTER_Y)

# Critical Section Position (Isolated, Bottom-Right)
POS_CRITICAL_SECTION = (1050, 750)

# Room Dimensions & Settings
MAIN_ROOM_SIZE = 300
CS_CAPACITY = 3
AGING_RATE = 2
MAX_WAITING_ROOM = 50  # Soft visual limit

# ==========================================
# LOGIC & DATA STRUCTURES
# ==========================================

@dataclass
class ThreadAgent:
    id: int
    color: str
    entrance_name: str
    stake: int = 1
    visits: int = 0
    work_load: int = 100
    x: float = 0.0
    y: float = 0.0
    target_x: float = 0.0
    target_y: float = 0.0
    size: float = 10.0
    state: str = "QUEUED" # QUEUED, WAITING, PROCESSING, DONE

    def move_towards_target(self, speed=8.0):
        dx = self.target_x - self.x
        dy = self.target_y - self.y
        dist = math.hypot(dx, dy)
        if dist < speed:
            self.x = self.target_x
            self.y = self.target_y
            return True
        else:
            angle = math.atan2(dy, dx)
            self.x += math.cos(angle) * speed
            self.y += math.sin(angle) * speed
            return False

    def update_visual_size(self):
        self.size = 10 + min(30, self.stake * 0.3)

class Entrance:
    def __init__(self, name, x, y, color_theme):
        self.name = name
        self.x = x
        self.y = y
        self.color_theme = color_theme
        self.queue = deque()
        self.priority_heap = []

    def add_thread(self, t: ThreadAgent):
        t.x, t.y = self.x, self.y
        t.target_x, t.target_y = self.x, self.y
        if "Priority" in self.name:
            heapq.heappush(self.priority_heap, (-t.stake, t.id, t))
        else:
            self.queue.append(t)

    def pick_next(self):
        if "Priority" in self.name:
            if not self.priority_heap: return None
            _, _, t = heapq.heappop(self.priority_heap)
            return t
        else:
            if self.queue: return self.queue.popleft()
            return None

    def age_threads(self):
        for t in self.queue: t.stake += AGING_RATE
        if "Priority" in self.name and self.priority_heap:
            new_heap = []
            for _, _, t in self.priority_heap:
                t.stake += AGING_RATE
                new_heap.append((-t.stake, t.id, t))
            heapq.heapify(new_heap)
            self.priority_heap = new_heap

class SimulationController:
    def __init__(self):
        self.entrances = {
            "North": Entrance("FIFO (North)", POS_FIFO_NORTH[0], POS_FIFO_NORTH[1], "#3498db"),
            "South": Entrance("Stake Priority (South)", POS_PRIORITY_SOUTH[0], POS_PRIORITY_SOUTH[1], "#e74c3c"),
            "West":  Entrance("Frequent (West)", POS_FREQUENT_WEST[0], POS_FREQUENT_WEST[1], "#f1c40f"),
        }
        self.main_waiting_room = []
        self.critical_section = []
        self.thread_counter = 0

    def spawn_thread(self):
        self.thread_counter += 1
        key = random.choice(list(self.entrances.keys()))
        entrance = self.entrances[key]
        work = random.randint(80, 250)
        visits = random.choice([0, 0, 1]) if key == "West" else 0
        t = ThreadAgent(self.thread_counter, entrance.color_theme, entrance.name, work_load=work, visits=visits)
        entrance.add_thread(t)

    def tick(self):
        # 1. Aging
        for key in self.entrances: self.entrances[key].age_threads()
        for t in self.main_waiting_room: t.stake += AGING_RATE

        # 2. Entrance -> Main Room
        if len(self.main_waiting_room) < MAX_WAITING_ROOM:
            for key in self.entrances:
                if random.random() > 0.4:
                    t = self.entrances[key].pick_next()
                    if t:
                        t.state = "WAITING"
                        t.target_x = CENTER_X + random.randint(-100, 100)
                        t.target_y = CENTER_Y + random.randint(-100, 100)
                        self.main_waiting_room.append(t)

        # 3. Main Room -> Critical Section
        if len(self.critical_section) < CS_CAPACITY and self.main_waiting_room:
            self.main_waiting_room.sort(key=lambda x: x.stake, reverse=True)
            candidate = self.main_waiting_room.pop(0)
            candidate.state = "PROCESSING"
            candidate.target_x, candidate.target_y = POS_CRITICAL_SECTION
            self.critical_section.append(candidate)

        # 4. Process CS
        for t in self.critical_section[:]:
            t.work_load -= 1
            if t.work_load <= 0:
                self.critical_section.remove(t)
                t.state = "DONE"
                t.target_x = WINDOW_WIDTH + 100 # Fly off

# ==========================================
# VISUALIZATION (TKINTER)
# ==========================================

class VisualApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Clear & Isolated Concurrency Simulation")
        self.geometry(f"{WINDOW_WIDTH}x{WINDOW_HEIGHT}")
        self.configure(bg="#2c3e50")
        self.sim = SimulationController()
        self.canvas = tk.Canvas(self, width=WINDOW_WIDTH, height=WINDOW_HEIGHT, bg="#2c3e50", highlightthickness=0)
        self.canvas.pack()
        self.stats_label = tk.Label(self, text="Sim Running...", font=("Consolas", 12), bg="#2c3e50", fg="white")
        self.stats_label.place(x=20, y=20)
        self.animate()

    def draw_environment(self):
        # No canvas.delete("all") here, it's called in animate()
        
        # Draw Paths
        self.canvas.create_line(POS_FIFO_NORTH[0], POS_FIFO_NORTH[1], CENTER_X, CENTER_Y-MAIN_ROOM_SIZE//2, fill="#7f8c8d", width=4, arrow=tk.LAST)
        self.canvas.create_line(POS_PRIORITY_SOUTH[0], POS_PRIORITY_SOUTH[1], CENTER_X-MAIN_ROOM_SIZE//2, CENTER_Y+MAIN_ROOM_SIZE//2, fill="#7f8c8d", width=4, arrow=tk.LAST)
        self.canvas.create_line(POS_FREQUENT_WEST[0], POS_FREQUENT_WEST[1], CENTER_X-MAIN_ROOM_SIZE//2, CENTER_Y, fill="#7f8c8d", width=4, arrow=tk.LAST)
        self.canvas.create_line(CENTER_X+MAIN_ROOM_SIZE//2, CENTER_Y, POS_CRITICAL_SECTION[0]-70, POS_CRITICAL_SECTION[1], fill="#e74c3c", width=4, arrow=tk.LAST)

        # Draw Stations
        self.draw_station(POS_FIFO_NORTH[0], POS_FIFO_NORTH[1], "FIFO\n(North)", "#3498db")
        self.draw_station(POS_PRIORITY_SOUTH[0], POS_PRIORITY_SOUTH[1], "STAKE PRIORITY\n(South-Left)", "#e74c3c")
        self.draw_station(POS_FREQUENT_WEST[0], POS_FREQUENT_WEST[1], "FREQUENT\nFLYER (West)", "#f1c40f")

        # Draw Main Waiting Room
        self.canvas.create_rectangle(CENTER_X-MAIN_ROOM_SIZE//2, CENTER_Y-MAIN_ROOM_SIZE//2, CENTER_X+MAIN_ROOM_SIZE//2, CENTER_Y+MAIN_ROOM_SIZE//2, outline="white", width=3, dash=(5, 5))
        self.canvas.create_text(CENTER_X, CENTER_Y, text="WAITING ROOM", fill="white", font=("Arial", 12, "bold"))

        # Draw Critical Section
        self.canvas.create_oval(POS_CRITICAL_SECTION[0]-70, POS_CRITICAL_SECTION[1]-70, POS_CRITICAL_SECTION[0]+70, POS_CRITICAL_SECTION[1]+70, outline="#e74c3c", width=4)
        self.canvas.create_text(POS_CRITICAL_SECTION[0], POS_CRITICAL_SECTION[1]-90, text="CRITICAL\nSECTION", fill="#e74c3c", justify="center", font=("Arial", 14, "bold"))
        self.canvas.create_text(POS_CRITICAL_SECTION[0], POS_CRITICAL_SECTION[1]+90, text=f"Cap: {CS_CAPACITY}", fill="white")

    def draw_station(self, x, y, text, color):
        self.canvas.create_rectangle(x-70, y-40, x+70, y+40, fill=color, outline="white")
        self.canvas.create_text(x, y, text=text, fill="black", justify="center", font=("Arial", 9, "bold"))

    def draw_agent(self, t: ThreadAgent):
        t.update_visual_size()
        r = t.size
        if t.state == "PROCESSING":
            r += math.sin(self.sim.thread_counter * 0.8) * 3
        self.canvas.create_oval(t.x-r, t.y-r, t.x+r, t.y+r, fill=t.color, outline="white")
        if r > 12:
            self.canvas.create_text(t.x, t.y, text=str(t.stake), font=("Arial", 8))

    def animate(self):
        self.canvas.delete("all") # KEY FIX: Clear screen every frame
        if random.random() < 0.2: self.sim.spawn_thread()
        self.sim.tick()
        self.draw_environment()
        
        all_agents = []
        for name, entrance in self.sim.entrances.items():
            source = entrance.priority_heap if "Priority" in name else entrance.queue
            for idx, item in enumerate(source):
                t = item[2] if "Priority" in name else item
                # Stack visual logic (simplified)
                if "North" in name: t.target_y = entrance.y - 50 - idx*15; t.target_x = entrance.x
                elif "South" in name: t.target_x = entrance.x - 80 - idx*15; t.target_y = entrance.y
                elif "West" in name: t.target_x = entrance.x - 80 - idx*15; t.target_y = entrance.y
                all_agents.append(t)

        all_agents.extend(self.sim.main_waiting_room)
        all_agents.extend(self.sim.critical_section)
        
        for t in all_agents:
            t.move_towards_target()
            self.draw_agent(t)

        self.stats_label.config(text=f"Waiting: {len(self.sim.main_waiting_room)} | In Critical Section: {len(self.sim.critical_section)}/{CS_CAPACITY} | Created: {self.sim.thread_counter}")
        self.after(33, self.animate)

if __name__ == "__main__":
    app = VisualApp()
    app.mainloop()
import cv2
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from PIL import Image, ImageTk, ImageOps
import os
import time
import random
import numpy as np
from datetime import datetime

# --- CONFIGURACIÓN GLOBAL ---
class Config:
    APP_TITLE = "NEURO-VISION // TACTICAL SUITE v6.0"
    RES_WIDTH = 1280
    RES_HEIGHT = 720
    
    # Paleta de Colores "Cyber-Tactical"
    COLORS = {
        "bg_main": "#0b0c10",       # Negro azulado profundo
        "bg_panel": "#1f2833",      # Gris acero oscuro
        "primary": "#66fcf1",       # Cian neón brillante
        "secondary": "#45a29e",     # Cian apagado
        "alert": "#ff003c",         # Rojo Cyberpunk
        "warning": "#f7b731",       # Amarillo advertencia
        "text_light": "#c5c6c7",    # Gris claro
        "grid": "#2d3436"
    }
    
    FONT_MAIN = ("Consolas", 10)
    FONT_HEADER = ("Impact", 18)
    FONT_BOLD = ("Consolas", 10, "bold")

class VisionApp:
    def __init__(self, window):
        self.window = window
        self.window.title(Config.APP_TITLE)
        self.window.geometry("1400x900")
        self.window.configure(bg=Config.COLORS["bg_main"])
        
        # --- ESTADO DEL SISTEMA ---
        self.is_recording = False
        self.video_writer = None
        self.rec_start_time = 0
        self.scanner_pos = 0     # Para animación del HUD
        self.scanner_dir = 1
        self.fps_start_time = time.time()
        self.fps_counter = 0
        self.current_fps = 0
        
        # --- VARIABLES DE CONTROL (Tkinter) ---
        self.vars = {
            "face": tk.BooleanVar(value=False),
            "profile": tk.BooleanVar(value=False),
            "eyes": tk.BooleanVar(value=False),
            "hud": tk.BooleanVar(value=True),
            "night": tk.BooleanVar(value=False),
            "canny": tk.BooleanVar(value=False),
            "gray": tk.BooleanVar(value=False),
            "blur": tk.BooleanVar(value=False),
            "brightness": tk.IntVar(value=0),
            "contrast": tk.DoubleVar(value=1.0),
            "zoom": tk.DoubleVar(value=1.0)
        }
        
        self.setup_styles()
        self.init_camera()
        self.create_gui()
        
        # Iniciar bucle principal
        self.update_loop()
        self.window.protocol("WM_DELETE_WINDOW", self.on_closing)

    def setup_styles(self):
        style = ttk.Style()
        style.theme_use('clam')
        
        # Configurar colores de widgets
        bg = Config.COLORS["bg_panel"]
        fg = Config.COLORS["text_light"]
        act = Config.COLORS["primary"]
        
        style.configure("TFrame", background=bg)
        style.configure("TLabel", background=bg, foreground=fg, font=Config.FONT_MAIN)
        style.configure("TButton", font=Config.FONT_BOLD, background="#2b2b2b", foreground=fg, borderwidth=1)
        style.map("TButton", background=[('active', Config.COLORS["secondary"])], foreground=[('active', 'white')])
        
        style.configure("TCheckbutton", background=bg, foreground=fg, font=Config.FONT_MAIN)
        style.map("TCheckbutton", indicatorcolor=[('selected', act)], background=[('active', bg)])
        
        style.configure("TNotebook", background=bg, borderwidth=0)
        style.configure("TNotebook.Tab", background="#111", foreground="#777", padding=[15, 8], font=Config.FONT_BOLD)
        style.map("TNotebook.Tab", background=[("selected", bg)], foreground=[("selected", act)])
        
        # Barras de desplazamiento personalizadas
        style.configure("Vertical.TScrollbar", gripcount=0, background="#444", darkcolor="#222", lightcolor="#222", troughcolor="#111", bordercolor="#111", arrowcolor="white")

    def init_camera(self):
        # Intentar cargar clasificadores con ruta absoluta si falla cv2.data
        try:
            path = cv2.data.haarcascades
            self.classifiers = {
                "face": cv2.CascadeClassifier(path + 'haarcascade_frontalface_alt2.xml'), # Mejor que default
                "profile": cv2.CascadeClassifier(path + 'haarcascade_profileface.xml'),
                "eye": cv2.CascadeClassifier(path + 'haarcascade_eye.xml')
            }
            # Verificar carga
            if self.classifiers["face"].empty(): raise Exception("Error cargando XML")
        except Exception as e:
            messagebox.showwarning("Alerta de Sistema", f"No se pudo cargar la IA de detección.\n{e}")
            self.classifiers = {}

        self.cap = cv2.VideoCapture(0, cv2.CAP_DSHOW) # DSHOW es más rápido en Windows
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, Config.RES_WIDTH)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, Config.RES_HEIGHT)
        self.cap.set(cv2.CAP_PROP_FPS, 30)

        if not os.path.exists('evidencia'): os.makedirs('evidencia')

    def create_gui(self):
        # --- HEADER ---
        header = tk.Frame(self.window, bg="black", height=50)
        header.pack(fill=tk.X, side=tk.TOP)
        
        tk.Label(header, text=Config.APP_TITLE, font=Config.FONT_HEADER, bg="black", fg=Config.COLORS["primary"]).pack(side=tk.LEFT, padx=20)
        self.lbl_status = tk.Label(header, text="SYSTEM: ONLINE", font=("Consolas", 10), bg="black", fg=Config.COLORS["secondary"])
        self.lbl_status.pack(side=tk.RIGHT, padx=20)

        # --- CONTENEDOR PRINCIPAL ---
        main_container = tk.Frame(self.window, bg=Config.COLORS["bg_main"])
        main_container.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        # 1. VISOR DE VIDEO (Izquierda)
        self.video_frame = tk.Frame(main_container, bg="black", bd=2, relief="sunken")
        self.video_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        self.canvas = tk.Canvas(self.video_frame, bg="#050505", highlightthickness=0)
        self.canvas.pack(fill=tk.BOTH, expand=True)

        # 2. PANEL DE MANDO (Derecha)
        self.sidebar = tk.Frame(main_container, bg=Config.COLORS["bg_panel"], width=320)
        self.sidebar.pack(side=tk.RIGHT, fill=tk.Y, padx=(5, 0))
        self.sidebar.pack_propagate(False)

        # --- PESTAÑAS ---
        self.tabs = ttk.Notebook(self.sidebar)
        self.tabs.pack(fill=tk.BOTH, expand=True, pady=5)
        
        # Tab 1: Sensores (IA)
        tab_intel = ttk.Frame(self.tabs)
        self.tabs.add(tab_intel, text="INTELIGENCIA")
        self.build_intel_tab(tab_intel)
        
        # Tab 2: Óptica (Imagen)
        tab_optic = ttk.Frame(self.tabs)
        self.tabs.add(tab_optic, text="ÓPTICA")
        self.build_optic_tab(tab_optic)

        # --- SECCIÓN INFERIOR SIDEBAR ---
        # Panel de Datos
        info_frame = tk.LabelFrame(self.sidebar, text="TELEMETRÍA", bg=Config.COLORS["bg_panel"], fg="#777", font=("Consolas", 8))
        info_frame.pack(fill=tk.X, padx=10, pady=5)
        
        self.lbl_fps = tk.Label(info_frame, text="FPS: 00", fg=Config.COLORS["primary"])
        self.lbl_fps.pack(anchor="w", padx=10)
        self.lbl_objects = tk.Label(info_frame, text="OBJETIVOS: 0", fg=Config.COLORS["alert"])
        self.lbl_objects.pack(anchor="w", padx=10)

        # Botones de Acción
        btn_frame = tk.Frame(self.sidebar, bg=Config.COLORS["bg_panel"])
        btn_frame.pack(side=tk.BOTTOM, fill=tk.X, padx=10, pady=20)

        self.btn_rec = tk.Button(btn_frame, text="⚫ INICIAR GRABACIÓN", command=self.toggle_recording,
                                 bg="#333", fg=Config.COLORS["alert"], relief="flat", height=2)
        self.btn_rec.pack(fill=tk.X, pady=5)

        tk.Button(btn_frame, text="[ O ] CAPTURA RÁPIDA", command=self.snapshot,
                  bg="#333", fg=Config.COLORS["primary"], relief="flat", height=2).pack(fill=tk.X, pady=5)

    def build_intel_tab(self, parent):
        frame = tk.Frame(parent, bg=Config.COLORS["bg_panel"])
        frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        self.add_toggle(frame, "Rastreo Facial (Face ID)", "face")
        self.add_toggle(frame, "Rastreo Perfil (Side)", "profile")
        self.add_toggle(frame, "Escaneo Ocular", "eyes")
        
        ttk.Separator(frame, orient='horizontal').pack(fill='x', pady=15)
        
        self.add_toggle(frame, "Interfaz Táctica (HUD)", "hud")
        
        tk.Label(frame, text="\n[ DATA STREAM ]", fg="#444").pack()
        # Simulación de consola
        self.log_list = tk.Listbox(frame, height=10, bg="#000", fg="#0f0", font=("Consolas", 7), bd=0)
        self.log_list.pack(fill=tk.X, pady=5)
        self.log("SISTEMA INICIALIZADO...")

    def build_optic_tab(self, parent):
        frame = tk.Frame(parent, bg=Config.COLORS["bg_panel"])
        frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        self.add_toggle(frame, "Visión Nocturna (NVG)", "night")
        self.add_toggle(frame, "Detección Bordes (Canny)", "canny")
        self.add_toggle(frame, "Modo Térmico (Simulado)", "gray")
        self.add_toggle(frame, "Desenfoque Privacidad", "blur")
        
        tk.Label(frame, text="CALIBRACIÓN", fg=Config.COLORS["secondary"], pady=10).pack(anchor="w")
        
        self.add_slider(frame, "Ganancia de Luz", -100, 100, "brightness")
        self.add_slider(frame, "Contraste", 0.5, 3.0, "contrast")
        self.add_slider(frame, "Zoom Digital", 1.0, 3.0, "zoom")

    def add_toggle(self, parent, text, var_key):
        cb = ttk.Checkbutton(parent, text=text, variable=self.vars[var_key])
        cb.pack(anchor="w", pady=3)

    def add_slider(self, parent, text, min_v, max_v, var_key):
        tk.Label(parent, text=text, font=("Consolas", 8), fg="#aaa").pack(anchor="w")
        s = ttk.Scale(parent, from_=min_v, to=max_v, variable=self.vars[var_key], orient=tk.HORIZONTAL)
        s.pack(fill=tk.X, pady=(0, 10))

    def log(self, msg):
        ts = datetime.now().strftime("%H:%M:%S")
        self.log_list.insert(0, f"[{ts}] > {msg}")
        if self.log_list.size() > 50: self.log_list.delete(50, tk.END)

    # --- MOTOR DE PROCESAMIENTO ---
    def process_frame(self, frame):
        h, w = frame.shape[:2]
        
        # 1. ZOOM DIGITAL
        zoom_factor = self.vars["zoom"].get()
        if zoom_factor > 1.0:
            center_x, center_y = w // 2, h // 2
            radius_x, radius_y = int(w / (2 * zoom_factor)), int(h / (2 * zoom_factor))
            min_x, max_x = center_x - radius_x, center_x + radius_x
            min_y, max_y = center_y - radius_y, center_y + radius_y
            cropped = frame[min_y:max_y, min_x:max_x]
            frame = cv2.resize(cropped, (w, h), interpolation=cv2.INTER_LINEAR)

        # 2. BRILLO Y CONTRASTE
        alpha = self.vars["contrast"].get()
        beta = self.vars["brightness"].get()
        frame = cv2.convertScaleAbs(frame, alpha=alpha, beta=beta)
        
        # 3. FILTROS VISUALES
        if self.vars["night"].get():
            frame = self.effect_night_vision(frame)
        elif self.vars["gray"].get():
            frame = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            frame = cv2.cvtColor(frame, cv2.COLOR_GRAY2BGR) # Volver a 3 canales para compatibilidad
            frame = cv2.applyColorMap(frame, cv2.COLORMAP_JET) # Efecto térmico falso

        if self.vars["blur"].get():
            frame = cv2.GaussianBlur(frame, (25, 25), 0)

        if self.vars["canny"].get():
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            edges = cv2.Canny(gray, 50, 150)
            edges_bgr = cv2.cvtColor(edges, cv2.COLOR_GRAY2BGR)
            # Pintar bordes de verde neón
            edges_bgr *= np.array((0, 1, 0), dtype=np.uint8) # BGR: Solo canal Verde
            edges_bgr = cv2.addWeighted(edges_bgr, 2.0, np.zeros_like(edges_bgr), 0, 0)
            # Oscurecer imagen original y sumar bordes
            frame = cv2.addWeighted(frame, 0.3, edges_bgr, 1.0, 0)

        # 4. INTELIGENCIA ARTIFICIAL (Detección)
        # Convertir a gris para detección (más rápido)
        gray_detect = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        targets_found = 0
        
        if self.vars["face"].get() and "face" in self.classifiers:
            faces = self.classifiers["face"].detectMultiScale(gray_detect, 1.3, 5)
            for (x, y, w, h) in faces:
                targets_found += 1
                self.draw_bracket(frame, x, y, w, h, Config.COLORS["primary"], "ID: HUMAN")
                
                # Ojos solo dentro de la cara
                if self.vars["eyes"].get():
                    roi_gray = gray_detect[y:y+h, x:x+w]
                    roi_color = frame[y:y+h, x:x+w]
                    eyes = self.classifiers["eye"].detectMultiScale(roi_gray, 1.1, 5)
                    for (ex, ey, ew, eh) in eyes:
                        cv2.circle(roi_color, (ex + ew//2, ey + eh//2), 5, (255, 255, 0), 1)

        if self.vars["profile"].get() and "profile" in self.classifiers:
             # Perfil izquierdo
            profiles = self.classifiers["profile"].detectMultiScale(gray_detect, 1.1, 5)
            for (x, y, w, h) in profiles:
                targets_found += 1
                self.draw_bracket(frame, x, y, w, h, Config.COLORS["secondary"], "ID: PROFILE")

        self.lbl_objects.config(text=f"OBJETIVOS: {targets_found}")

        # 5. HUD FINAL
        if self.vars["hud"].get():
            frame = self.draw_hud(frame)

        return frame

    def effect_night_vision(self, frame):
        # Separar canales
        b, g, r = cv2.split(frame)
        # Visión nocturna clásica: solo verde, mucho contraste
        b = cv2.multiply(b, 0)
        r = cv2.multiply(r, 0)
        g = cv2.add(g, 60) # Aumentar brillo base
        
        # Añadir ruido aleatorio (Grano)
        noise = np.random.normal(0, 15, frame.shape[:2]).astype(np.uint8)
        g = cv2.add(g, noise)
        
        # Viñeta (bordes oscuros)
        rows, cols = g.shape
        kernel_x = cv2.getGaussianKernel(cols, cols/2.5)
        kernel_y = cv2.getGaussianKernel(rows, rows/2.5)
        kernel = kernel_y * kernel_x.T
        mask = kernel / kernel.max()
        g = g * mask
        
        return cv2.merge([b, g.astype(np.uint8), r])

    def draw_bracket(self, img, x, y, w, h, color_hex, label):
        # Convertir Hex a BGR
        c = tuple(int(color_hex.lstrip('#')[i:i+2], 16) for i in (4, 2, 0))
        
        # Dibujar esquinas futuristas
        l = int(min(w, h) / 4)
        t = 2
        # Esquinas
        pts = [((x, y), (x+l, y)), ((x, y), (x, y+l)),             # TL
               ((x+w, y), (x+w-l, y)), ((x+w, y), (x+w, y+l)),     # TR
               ((x, y+h), (x+l, y+h)), ((x, y+h), (x, y+h-l)),     # BL
               ((x+w, y+h), (x+w-l, y+h)), ((x+w, y+h), (x+w, y+h-l))] # BR
        
        for p1, p2 in pts:
            cv2.line(img, p1, p2, c, t)
            
        # Fondo etiqueta semitransparente
        sub_img = img[y-20:y, x:x+w]
        white_rect = np.ones(sub_img.shape, dtype=np.uint8) * 0
        res = cv2.addWeighted(sub_img, 0.5, white_rect, 0.5, 1.0)
        # img[y-20:y, x:x+w] = res # Descomentar para fondo negro en texto
        
        cv2.putText(img, label, (x+5, y-8), cv2.FONT_HERSHEY_SIMPLEX, 0.5, c, 1)

    def draw_hud(self, frame):
        h, w = frame.shape[:2]
        c_hud = (100, 255, 100) # Verde HUD
        
        # Línea de escáner animada
        self.scanner_pos += 5 * self.scanner_dir
        if self.scanner_pos > h or self.scanner_pos < 0: self.scanner_dir *= -1
        
        # Dibujar línea tenue
        cv2.line(frame, (0, self.scanner_pos), (w, self.scanner_pos), (0, 50, 0), 1)
        
        # Cruz central
        cx, cy = w // 2, h // 2
        cv2.line(frame, (cx-20, cy), (cx+20, cy), c_hud, 1)
        cv2.line(frame, (cx, cy-20), (cx, cy+20), c_hud, 1)
        cv2.circle(frame, (cx, cy), 180, (0, 40, 0), 1)
        
        # Data ficticia (Barras laterales)
        for i in range(10):
            val = random.randint(10, 50)
            cv2.rectangle(frame, (20, 100 + i*15), (20 + val, 100 + i*15 + 10), (0, 200, 255), -1)
            
        # Timestamp
        ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        cv2.putText(frame, f"REC: {ts}", (w - 300, h - 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, c_hud, 1)
        
        # Estado de grabación
        if self.is_recording:
            # Parpadeo rojo
            if int(time.time() * 2) % 2 == 0:
                cv2.circle(frame, (w - 40, 40), 10, (0, 0, 255), -1)
                cv2.putText(frame, "REC", (w - 90, 45), Config.FONT_BOLD, 0.8, (0, 0, 255), 2)
                
        return frame

    def update_loop(self):
        ret, frame = self.cap.read()
        if ret:
            # Espejo
            frame = cv2.flip(frame, 1)
            
            # PROCESAMIENTO
            final_frame = self.process_frame(frame)
            
            # GRABACIÓN
            if self.is_recording and self.video_writer:
                self.video_writer.write(final_frame)
            
            # CONVERSIÓN PARA TKINTER (Optimizada)
            img_rgb = cv2.cvtColor(final_frame, cv2.COLOR_BGR2RGB)
            img_pil = Image.fromarray(img_rgb)
            
            # Redimensionado inteligente (Mantiene Aspect Ratio)
            canvas_w = self.canvas.winfo_width()
            canvas_h = self.canvas.winfo_height()
            
            if canvas_w > 1 and canvas_h > 1:
                img_pil = ImageOps.pad(img_pil, (canvas_w, canvas_h), color="black", centering=(0.5, 0.5))
            
            img_tk = ImageTk.PhotoImage(image=img_pil)
            self.canvas.create_image(canvas_w//2, canvas_h//2, image=img_tk, anchor=tk.CENTER)
            self.canvas.image = img_tk # Referencia para evitar Garbage Collection
            
            # CÁLCULO FPS
            self.fps_counter += 1
            if time.time() - self.fps_start_time > 1:
                self.current_fps = self.fps_counter
                self.fps_counter = 0
                self.fps_start_time = time.time()
                self.lbl_fps.config(text=f"FPS: {self.current_fps}")

        self.window.after(10, self.update_loop)

    def toggle_recording(self):
        if not self.is_recording:
            filename = f"evidencia/MISION_{datetime.now().strftime('%Y%m%d_%H%M%S')}.avi"
            fourcc = cv2.VideoWriter_fourcc(*'XVID')
            self.video_writer = cv2.VideoWriter(filename, fourcc, 20.0, (Config.RES_WIDTH, Config.RES_HEIGHT))
            self.is_recording = True
            self.btn_rec.config(text="⏹ DETENER GRABACIÓN", bg=Config.COLORS["alert"], fg="white")
            self.log(f"GRABANDO: {filename}")
        else:
            self.is_recording = False
            if self.video_writer: self.video_writer.release()
            self.btn_rec.config(text="⚫ INICIAR GRABACIÓN", bg="#333", fg=Config.COLORS["alert"])
            self.log("GRABACIÓN FINALIZADA")
            messagebox.showinfo("Sistema", "Archivo de video guardado con éxito.")

    def snapshot(self):
        ret, frame = self.cap.read()
        if ret:
            frame = cv2.flip(frame, 1)
            frame = self.process_frame(frame) # Guardar con efectos
            filename = f"evidencia/FOTO_{datetime.now().strftime('%Y%m%d_%H%M%S')}.jpg"
            cv2.imwrite(filename, frame)
            self.log(f"FOTO GUARDADA: {filename}")
            # Efecto visual de flash en log
            self.lbl_status.config(text="EVIDENCIA CAPTURADA", fg=Config.COLORS["primary"])
            self.window.after(1000, lambda: self.lbl_status.config(text="SYSTEM: ONLINE", fg=Config.COLORS["secondary"]))

    def on_closing(self):
        if self.video_writer: self.video_writer.release()
        if self.cap: self.cap.release()
        self.window.destroy()

if __name__ == "__main__":
    root = tk.Tk()
    app = VisionApp(root)
    root.mainloop()
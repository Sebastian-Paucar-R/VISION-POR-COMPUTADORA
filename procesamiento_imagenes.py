# -*- coding: utf-8 -*-
"""
Programa de Procesamiento de Imágenes con OpenCV y Tkinter
----------------------------------------------------------
Versión con interfaz gráfica (GUI), botones para cada opción
y la capacidad de seleccionar una Región de Interés (ROI)
para aplicar los efectos.
"""
import cv2
import numpy as np
import tkinter as tk
from tkinter import filedialog, messagebox
from PIL import Image, ImageTk

# --- FUNCIONES DE PROCESAMIENTO (Operan sobre la imagen o ROI) ---
# Estas son las funciones de OpenCV que se aplicarán.

def analizar_objetos(image):
    # Esta función tiene más sentido sobre la imagen completa.
    img_analisis = image.copy()
    gray = cv2.cvtColor(img_analisis, cv2.COLOR_BGR2GRAY)
    _, thresh = cv2.threshold(gray, 127, 255, cv2.THRESH_BINARY_INV)
    contornos, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    
    info = "--- Análisis de Objetos ---\n"
    objetos_encontrados = 0
    for contorno in contornos:
        if cv2.contourArea(contorno) > 100:
            objetos_encontrados += 1
            x, y, w, h = cv2.boundingRect(contorno)
            info += f"Objeto {objetos_encontrados}: (x,y)=({x},{y}), (w,h)=({w},{h})\n"
            cv2.rectangle(img_analisis, (x, y), (x + w, y + h), (0, 255, 0), 2)
    
    if objetos_encontrados == 0:
        info += "No se encontraron objetos significativos."
    
    messagebox.showinfo("Resultado del Análisis", info)
    return img_analisis

# --- CLASE PRINCIPAL DE LA APLICACIÓN GUI ---

class ImageProcessorApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Editor de Imágenes con OpenCV")

        # Configurar ventana central y tamaño mediano (e.g., 800x600)
        screen_width = root.winfo_screenwidth()
        screen_height = root.winfo_screenheight()
        window_width = 800
        window_height = 600
        x = (screen_width - window_width) // 2
        y = (screen_height - window_height) // 2
        self.root.geometry(f"{window_width}x{window_height}+{x}+{y}")

        # Fondo pastel morado (RGB: 200, 180, 220)
        self.root.configure(bg='#C8B4DC')

        self.original_image = None
        self.processed_image = None

        # --- Creación de Widgets ---
        # Frame para los botones
        control_frame = tk.Frame(root, padx=10, pady=10, bg='#C8B4DC')
        control_frame.pack(side=tk.LEFT, fill=tk.Y)

        # Frame para la imagen
        self.image_frame = tk.Frame(root, padx=10, pady=10, bg='#C8B4DC')
        self.image_frame.pack(side=tk.RIGHT, expand=True, fill=tk.BOTH)
        self.image_label = tk.Label(self.image_frame, bg='#C8B4DC')
        self.image_label.pack()

        # --- Botones de Control ---
        tk.Button(control_frame, text="Cargar Imagen", command=self.load_image, bg='#B19CD9', fg='white', activebackground='#A084C6').pack(fill=tk.X, pady=5)
        tk.Button(control_frame, text="Guardar Imagen", command=self.save_image, bg='#B19CD9', fg='white', activebackground='#A084C6').pack(fill=tk.X, pady=5)
        tk.Button(control_frame, text="Reiniciar Cambios", command=self.reset_image, bg='#B19CD9', fg='white', activebackground='#A084C6').pack(fill=tk.X, pady=5)
        
        tk.Label(control_frame, text="-"*20, bg='#C8B4DC').pack(pady=10) # Separador

        # --- Botones de Efectos (aplican sobre ROI) ---
        tk.Button(control_frame, text="Desenfoque Gaussiano", command=lambda: self.apply_effect_on_roi('gaussian'), bg='#B19CD9', fg='white', activebackground='#A084C6').pack(fill=tk.X, pady=5)
        tk.Button(control_frame, text="Filtro Mediano", command=lambda: self.apply_effect_on_roi('median'), bg='#B19CD9', fg='white', activebackground='#A084C6').pack(fill=tk.X, pady=5)
        tk.Button(control_frame, text="Escala de Grises", command=lambda: self.apply_effect_on_roi('grayscale'), bg='#B19CD9', fg='white', activebackground='#A084C6').pack(fill=tk.X, pady=5)
        tk.Button(control_frame, text="Bordes (Canny)", command=lambda: self.apply_effect_on_roi('canny'), bg='#B19CD9', fg='white', activebackground='#A084C6').pack(fill=tk.X, pady=5)
        tk.Button(control_frame, text="Contraste (CLAHE)", command=lambda: self.apply_effect_on_roi('clahe'), bg='#B19CD9', fg='white', activebackground='#A084C6').pack(fill=tk.X, pady=5)
        
        tk.Label(control_frame, text="-"*20, bg='#C8B4DC').pack(pady=10) # Separador
        
        # --- Botones de Efectos Globales ---
        tk.Button(control_frame, text="Analizar Objetos", command=self.apply_global_effect, bg='#B19CD9', fg='white', activebackground='#A084C6').pack(fill=tk.X, pady=5)


    def load_image(self):
        """Abre un diálogo para cargar una imagen y la muestra."""
        path = filedialog.askopenfilename(filetypes=[("Archivos de Imagen", "*.jpg *.jpeg *.png *.bmp")])
        if path:
            self.original_image = cv2.imread(path)
            self.processed_image = self.original_image.copy()
            self.update_display(self.processed_image)

    def save_image(self):
        """Abre un diálogo para guardar la imagen procesada."""
        if self.processed_image is None:
            messagebox.showwarning("Advertencia", "No hay ninguna imagen para guardar.")
            return
        
        path = filedialog.asksaveasfilename(defaultextension=".png", filetypes=[("PNG", "*.png"), ("JPEG", "*.jpg"), ("BMP", "*.bmp")])
        if path:
            cv2.imwrite(path, self.processed_image)
            messagebox.showinfo("Éxito", f"Imagen guardada en:\n{path}")

    def reset_image(self):
        """Vuelve a la imagen original, descartando los cambios."""
        if self.original_image is not None:
            self.processed_image = self.original_image.copy()
            self.update_display(self.processed_image)
    
    def update_display(self, cv2_image):
        """Convierte una imagen de OpenCV a un formato que Tkinter puede mostrar."""
        b, g, r = cv2.split(cv2_image)
        img = cv2.merge((r, g, b))
        img = Image.fromarray(img)
        img_tk = ImageTk.PhotoImage(image=img)
        
        self.image_label.config(image=img_tk)
        self.image_label.image = img_tk # Guardar referencia para evitar que sea borrada por el recolector de basura

    def apply_effect_on_roi(self, effect_name):
        """Función principal para seleccionar ROI y aplicar un efecto."""
        if self.processed_image is None:
            messagebox.showwarning("Advertencia", "Primero debes cargar una imagen.")
            return

        # Ocultar la ventana principal temporalmente
        self.root.withdraw()

        # Pedir al usuario que seleccione una región
        messagebox.showinfo("Seleccionar Región", "Dibuja un rectángulo en la imagen que aparecerá y presiona ENTER o ESPACIO para confirmar, o 'c' para cancelar.")
        roi_coords = cv2.selectROI("Selecciona una region", self.processed_image, showCrosshair=True, fromCenter=False)
        cv2.destroyWindow("Selecciona una region")

        # Volver a mostrar la ventana principal
        self.root.deiconify()

        x, y, w, h = roi_coords
        if w > 0 and h > 0:
            roi = self.processed_image[y:y+h, x:x+w]
            processed_roi = None

            # Aplicar el efecto seleccionado
            if effect_name == 'gaussian':
                processed_roi = cv2.GaussianBlur(roi, (21, 21), 0)
            elif effect_name == 'median':
                processed_roi = cv2.medianBlur(roi, 21)
            elif effect_name == 'grayscale':
                gray_roi = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
                processed_roi = cv2.cvtColor(gray_roi, cv2.COLOR_GRAY2BGR) # Reconversión para mantener 3 canales
            elif effect_name == 'canny':
                gray_roi = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
                edges = cv2.Canny(gray_roi, 100, 200)
                processed_roi = cv2.cvtColor(edges, cv2.COLOR_GRAY2BGR)
            elif effect_name == 'clahe':
                gray_roi = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
                clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
                clahe_roi = clahe.apply(gray_roi)
                processed_roi = cv2.cvtColor(clahe_roi, cv2.COLOR_GRAY2BGR)

            # Colocar la ROI procesada de vuelta en la imagen
            if processed_roi is not None:
                self.processed_image[y:y+h, x:x+w] = processed_roi
                self.update_display(self.processed_image)

    def apply_global_effect(self):
        """Aplica un efecto que no tiene sentido sobre una ROI, sino sobre toda la imagen."""
        if self.processed_image is None:
            messagebox.showwarning("Advertencia", "Primero debes cargar una imagen.")
            return
        
        self.processed_image = analizar_objetos(self.processed_image)
        self.update_display(self.processed_image)


# --- INICIO DE LA APLICACIÓN ---
if __name__ == "__main__":
    root = tk.Tk()
    app = ImageProcessorApp(root)
    root.mainloop()
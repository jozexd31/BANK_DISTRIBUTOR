import os
import re
import shutil
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from PyPDF2 import PdfReader
from collections import defaultdict

class ClasificadorDocumentosApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Clasificador de Documentos B_XXXXX - Sistema Becas UCE")
        self.root.geometry("900x600")

        self.carpeta_documentos = tk.StringVar()
        self.carpeta_destino = tk.StringVar()
        self.resultados = []

        # --- Frame superior: rutas ---
        frame_top = tk.Frame(root, bg="#f0f0f0", pady=5)
        frame_top.pack(pady=10, padx=10, fill="x")

        # Carpeta con archivos B_XXXXX
        tk.Label(frame_top, text="Archivos B_XXXXX:", bg="#f0f0f0", font=("Arial", 9)).grid(
            row=0, column=0, padx=5, pady=8, sticky="e")
        tk.Entry(frame_top, textvariable=self.carpeta_documentos, width=55).grid(
            row=0, column=1, padx=5, pady=8)
        tk.Button(frame_top, text="Buscar...", command=self.seleccionar_carpeta_docs).grid(
            row=0, column=2, padx=5, pady=8)

        # Carpeta destino con subcarpetas 3_CEDULA_NOMBRE
        tk.Label(frame_top, text="Carpetas destino:", bg="#f0f0f0", font=("Arial", 9)).grid(
            row=1, column=0, padx=5, pady=8, sticky="e")
        tk.Entry(frame_top, textvariable=self.carpeta_destino, width=55).grid(
            row=1, column=1, padx=5, pady=8)
        tk.Button(frame_top, text="Buscar...", command=self.seleccionar_carpeta_destino).grid(
            row=1, column=2, padx=5, pady=8)

        # --- Frame medio: opciones y botón ---
        frame_options = tk.Frame(root)
        frame_options.pack(pady=10)

        self.var_copiar = tk.BooleanVar(value=True)
        tk.Checkbutton(frame_options, text="Copiar archivos (mantener originales)", 
                       variable=self.var_copiar, font=("Arial", 9)).pack(side="left", padx=10)

        tk.Button(frame_options, text="🚀 Clasificar y Distribuir Documentos", 
                  bg="#28a745", fg="white", font=("Arial", 10, "bold"), 
                  command=self.clasificar_documentos).pack(side="left", padx=20)

        # --- Frame resultados ---
        frame_results = tk.Frame(root)
        frame_results.pack(pady=10, padx=10, fill="both", expand=True)

        tk.Label(frame_results, text="Resultados del procesamiento:", 
                 font=("Arial", 10, "bold")).pack(anchor="w", pady=5)

        # Treeview para resultados
        columns = ("Archivo", "Cédula", "Carpeta Destino", "Estado")
        self.tree = ttk.Treeview(frame_results, columns=columns, show="headings", height=12)
        
        self.tree.heading("Archivo", text="Archivo Original")
        self.tree.heading("Cédula", text="Cédula Extraída")
        self.tree.heading("Carpeta Destino", text="Carpeta Destino")
        self.tree.heading("Estado", text="Estado")
        
        self.tree.column("Archivo", width=180)
        self.tree.column("Cédula", width=110)
        self.tree.column("Carpeta Destino", width=350)
        self.tree.column("Estado", width=120)
        
        scrollbar = ttk.Scrollbar(frame_results, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        
        self.tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        # --- Frame inferior: estadísticas y botones ---
        frame_bottom = tk.Frame(root, bg="#e9ecef", pady=8)
        frame_bottom.pack(pady=5, fill="x", padx=10)

        self.label_stats = tk.Label(frame_bottom, text="Esperando archivos...", 
                                     font=("Arial", 9, "bold"), fg="#6c757d", bg="#e9ecef")
        self.label_stats.pack(side="left", padx=15)

        tk.Button(frame_bottom, text="Exportar Log", bg="#17a2b8", fg="white",
                  command=self.exportar_log).pack(side="right", padx=5)
        tk.Button(frame_bottom, text="Limpiar", command=self.limpiar_resultados).pack(
            side="right", padx=5)

        # Progress bar
        self.progress = ttk.Progressbar(root, length=850, mode='determinate')
        self.progress.pack(pady=8, padx=10)

        self.label_progreso = tk.Label(root, text="", font=("Arial", 8), fg="gray")
        self.label_progreso.pack()

    def seleccionar_carpeta_docs(self):
        path = filedialog.askdirectory(title="Carpeta con archivos B_XXXXX")
        if path:
            self.carpeta_documentos.set(path)

    def seleccionar_carpeta_destino(self):
        path = filedialog.askdirectory(title="Carpeta raíz con subcarpetas 3_CEDULA_NOMBRE")
        if path:
            self.carpeta_destino.set(path)

    def extraer_cedula_pdf(self, pdf_path):
        """
        Extracción mejorada de cédula con múltiples patrones y búsqueda exhaustiva
        """
        try:
            reader = PdfReader(pdf_path)
            texto_completo = ""
            
            # Extraer texto de TODAS las páginas
            for page in reader.pages:
                texto = page.extract_text()
                if texto:
                    texto_completo += texto + "\n"

            # Limpiar espacios múltiples y saltos de línea
            texto_limpio = re.sub(r'\s+', ' ', texto_completo)
            
            # ==========================================
            # BÚSQUEDA EXHAUSTIVA CON MÚLTIPLES PATRONES
            # ==========================================
            
            # PATRÓN 1: "cédula de ciudadanía" seguido de "N°" y 10 dígitos
            match = re.search(r'c[eé]dula\s+de\s+ciudadan[ií]a.*?N[°º]?\s*[:\.]?\s*(\d{10})', 
                            texto_limpio, re.IGNORECASE)
            if match:
                return match.group(1)
            
            # PATRÓN 2: "portador(a) de la cédula" + cualquier variante + 10 dígitos
            match = re.search(r'portador\(a\)\s+de\s+la\s+c[eé]dula.*?(\d{10})', 
                            texto_limpio, re.IGNORECASE)
            if match:
                return match.group(1)

            # PATRÓN 3: "C.C." o "CC" seguido de 10 dígitos
            match = re.search(r'C[\.\s]*C[\.\s]*[:\.]?\s*(\d{10})', texto_limpio, re.IGNORECASE)
            if match:
                return match.group(1)

            # PATRÓN 4: "cédula No." (Banco Rumiñahui)
            match = re.search(r'c[eé]dula\s+No[\.\s]*[:\.]?\s*(\d{10})', 
                            texto_limpio, re.IGNORECASE)
            if match:
                return match.group(1)

            # PATRÓN 5: "C.I./RUC:" (Banco Pichincha)
            match = re.search(r'C[\.\s]*I[\.\s]*/\s*RUC\s*[:\.]?\s*(\d{10})', 
                            texto_limpio, re.IGNORECASE)
            if match:
                return match.group(1)

            # PATRÓN 6: Solo "cédula" + 10 dígitos (cualquier variante)
            match = re.search(r'c[eé]dula[^\d]{0,20}(\d{10})', texto_limpio, re.IGNORECASE)
            if match:
                return match.group(1)

            # PATRÓN 7: "CI" (sin puntos) + 10 dígitos
            match = re.search(r'\bCI\s*[:\.]?\s*(\d{10})', texto_limpio, re.IGNORECASE)
            if match:
                return match.group(1)

            # PATRÓN 8: "identificación" + 10 dígitos
            match = re.search(r'identificaci[oó]n[^\d]{0,20}(\d{10})', 
                            texto_limpio, re.IGNORECASE)
            if match:
                return match.group(1)

            # PATRÓN 9: Buscar en líneas separadas (por si hay saltos de línea)
            lineas = texto_completo.split('\n')
            for i, linea in enumerate(lineas):
                if re.search(r'c[eé]dula|C\.C\.|C\.I\.|RUC', linea, re.IGNORECASE):
                    # Buscar en esta línea y las 3 siguientes
                    contexto = ' '.join(lineas[i:min(i+4, len(lineas))])
                    match = re.search(r'(\d{10})', contexto)
                    if match:
                        return match.group(1)

            # PATRÓN 10: Último recurso - buscar CUALQUIER número de 10 dígitos
            # pero solo si hay palabras clave cerca
            if re.search(r'c[eé]dula|identifica|portador|cliente|socio', 
                        texto_limpio, re.IGNORECASE):
                match = re.search(r'\b(\d{10})\b', texto_limpio)
                if match:
                    return match.group(1)

            # PATRÓN 11: Buscar en nombre del archivo (como último recurso)
            nombre_archivo = os.path.basename(pdf_path)
            match = re.search(r'B_(\d{10})\.pdf', nombre_archivo, re.IGNORECASE)
            if match:
                return match.group(1)

            return None

        except Exception as e:
            print(f"Error extrayendo cédula de {pdf_path}: {e}")
            return None

    def buscar_carpeta_por_cedula(self, cedula, carpeta_raiz):
        """
        Busca recursivamente carpetas con formato 3_CEDULA_NOMBRE
        """
        patron = rf'^\d+_{cedula}_'
        
        for root_dir, dirs, files in os.walk(carpeta_raiz):
            for dir_name in dirs:
                if re.match(patron, dir_name):
                    return os.path.join(root_dir, dir_name)
        
        return None

    def clasificar_documentos(self):
        carpeta_docs = self.carpeta_documentos.get()
        carpeta_dest = self.carpeta_destino.get()

        if not os.path.isdir(carpeta_docs):
            messagebox.showerror("Error", "Selecciona la carpeta con archivos B_XXXXX")
            return

        if not os.path.isdir(carpeta_dest):
            messagebox.showerror("Error", "Selecciona la carpeta raíz de destino")
            return

        # Limpiar resultados previos
        self.limpiar_resultados()

        # Buscar todos los archivos B_*.pdf
        archivos_b = [f for f in os.listdir(carpeta_docs) 
                      if f.startswith('B_') and f.lower().endswith('.pdf')]

        if not archivos_b:
            messagebox.showwarning("Advertencia", 
                                   "No se encontraron archivos con formato B_XXXXX.pdf\n\n" +
                                   f"Carpeta: {carpeta_docs}")
            return

        total = len(archivos_b)
        self.progress['maximum'] = total
        self.progress['value'] = 0

        procesados = 0
        exitosos = 0
        sin_cedula = 0
        sin_carpeta = 0
        errores = 0

        log_resultados = []

        for idx, archivo in enumerate(archivos_b):
            self.label_progreso.config(
                text=f"Procesando {idx+1}/{total}: {archivo}",
                fg="blue")
            self.root.update_idletasks()

            ruta_archivo = os.path.join(carpeta_docs, archivo)
            
            # Extraer cédula del PDF
            cedula = self.extraer_cedula_pdf(ruta_archivo)
            
            if not cedula:
                self.tree.insert("", "end", 
                                values=(archivo, "❌ NO EXTRAÍDA", "-", "ERROR"),
                                tags=("error",))
                log_resultados.append({
                    'archivo': archivo,
                    'cedula': None,
                    'carpeta': None,
                    'estado': 'SIN_CEDULA',
                    'prioridad': 3  # Baja prioridad para ordenar al final
                })
                sin_cedula += 1
                procesados += 1
                self.progress['value'] = procesados
                continue

            # Buscar carpeta destino
            carpeta_destino_final = self.buscar_carpeta_por_cedula(cedula, carpeta_dest)

            if not carpeta_destino_final:
                self.tree.insert("", "end", 
                                values=(archivo, cedula, "❌ NO ENCONTRADA", "SIN CARPETA"),
                                tags=("warning",))
                log_resultados.append({
                    'archivo': archivo,
                    'cedula': cedula,
                    'carpeta': None,
                    'estado': 'SIN_CARPETA',
                    'prioridad': 2  # Media prioridad
                })
                sin_carpeta += 1
                procesados += 1
                self.progress['value'] = procesados
                continue

            # Copiar o mover archivo con formato B_CEDULA.pdf
            nuevo_nombre = f"B_{cedula}.pdf"
            ruta_destino = os.path.join(carpeta_destino_final, nuevo_nombre)

            try:
                if self.var_copiar.get():
                    shutil.copy2(ruta_archivo, ruta_destino)
                    accion = "COPIADO"
                else:
                    shutil.move(ruta_archivo, ruta_destino)
                    accion = "MOVIDO"

                carpeta_rel = os.path.relpath(carpeta_destino_final, carpeta_dest)
                self.tree.insert("", "end", 
                                values=(archivo, cedula, carpeta_rel, f"✓ {accion}"),
                                tags=("success",))
                log_resultados.append({
                    'archivo': archivo,
                    'cedula': cedula,
                    'carpeta': carpeta_rel,
                    'estado': accion,
                    'prioridad': 1  # Alta prioridad - exitosos primero
                })
                exitosos += 1

            except Exception as e:
                carpeta_rel = os.path.relpath(carpeta_destino_final, carpeta_dest)
                error_msg = str(e)[:50]
                self.tree.insert("", "end", 
                                values=(archivo, cedula, carpeta_rel, f"❌ ERROR IO"),
                                tags=("error",))
                log_resultados.append({
                    'archivo': archivo,
                    'cedula': cedula,
                    'carpeta': carpeta_rel,
                    'estado': f'ERROR: {error_msg}',
                    'prioridad': 3
                })
                errores += 1

            procesados += 1
            self.progress['value'] = procesados

        # Configurar colores
        self.tree.tag_configure("success", background="#d4edda", foreground="#155724")
        self.tree.tag_configure("warning", background="#fff3cd", foreground="#856404")
        self.tree.tag_configure("error", background="#f8d7da", foreground="#721c24")

        # Actualizar estadísticas
        stats = f"Total: {total} | ✓ Exitosos: {exitosos} | ⚠ Sin cédula: {sin_cedula} | ⚠ Sin carpeta: {sin_carpeta} | ❌ Errores: {errores}"
        color = "green" if exitosos == total else ("orange" if exitosos > 0 else "red")
        self.label_stats.config(text=stats, fg=color)
        self.label_progreso.config(text="✓ Proceso completado", fg="green")

        # Guardar log
        self.resultados = log_resultados

        # Mensaje final
        mensaje = f"PROCESAMIENTO COMPLETADO\n\n"
        mensaje += f"📄 Total archivos: {total}\n"
        mensaje += f"✅ Exitosos: {exitosos}\n"
        mensaje += f"⚠️  Sin cédula extraída: {sin_cedula}\n"
        mensaje += f"⚠️  Sin carpeta destino: {sin_carpeta}\n"
        mensaje += f"❌ Errores de copia: {errores}\n"
        
        if exitosos == total:
            messagebox.showinfo("✓ Éxito Total", mensaje)
        elif exitosos > 0:
            messagebox.showwarning("⚠ Completado con advertencias", mensaje)
        else:
            messagebox.showerror("❌ Error", mensaje)

    def limpiar_resultados(self):
        """Limpia todos los resultados mostrados"""
        for item in self.tree.get_children():
            self.tree.delete(item)
        self.label_stats.config(text="Esperando archivos...", fg="#6c757d")
        self.label_progreso.config(text="")
        self.progress['value'] = 0
        self.resultados = []

    def exportar_log(self):
        """Exporta log de resultados a archivo de texto - ORDENADO por estado"""
        if not self.resultados:
            messagebox.showinfo("Info", "No hay resultados para exportar.")
            return

        archivo = filedialog.asksaveasfilename(
            title="Guardar log de resultados",
            defaultextension=".txt",
            filetypes=[("Archivo de texto", "*.txt"), ("CSV", "*.csv"), ("Todos", "*.*")]
        )

        if not archivo:
            return

        try:
            # ORDENAR: Exitosos primero (prioridad 1), luego sin carpeta (2), luego sin cédula (3)
            resultados_ordenados = sorted(self.resultados, key=lambda x: x['prioridad'])
            
            with open(archivo, "w", encoding="utf-8") as f:
                f.write("=" * 120 + "\n")
                f.write("LOG DE CLASIFICACIÓN - SISTEMA BECAS UCE\n")
                f.write("=" * 120 + "\n\n")

                # Resumen general
                exitosos = sum(1 for r in self.resultados if 'COPIADO' in r['estado'] or 'MOVIDO' in r['estado'])
                sin_cedula = sum(1 for r in self.resultados if r['estado'] == 'SIN_CEDULA')
                sin_carpeta = sum(1 for r in self.resultados if r['estado'] == 'SIN_CARPETA')
                errores = len(self.resultados) - exitosos - sin_cedula - sin_carpeta
                
                f.write(f"RESUMEN GENERAL:\n")
                f.write(f"  Total procesados: {len(self.resultados)}\n")
                f.write(f"  ✅ Exitosos: {exitosos}\n")
                f.write(f"  ⚠️  Sin cédula extraída: {sin_cedula}\n")
                f.write(f"  ⚠️  Sin carpeta destino: {sin_carpeta}\n")
                f.write(f"  ❌ Errores: {errores}\n\n")

                # ==========================================
                # SECCIÓN 1: ARCHIVOS PROCESADOS EXITOSAMENTE
                # ==========================================
                exitosos_lista = [r for r in resultados_ordenados if r['prioridad'] == 1]
                if exitosos_lista:
                    f.write("=" * 120 + "\n")
                    f.write(f"✅ ARCHIVOS PROCESADOS EXITOSAMENTE ({len(exitosos_lista)})\n")
                    f.write("=" * 120 + "\n")
                    f.write(f"{'ARCHIVO':<30} {'CÉDULA':<15} {'CARPETA DESTINO':<50} {'ESTADO':<15}\n")
                    f.write("-" * 120 + "\n")
                    
                    for r in exitosos_lista:
                        archivo_name = r['archivo'][:29]
                        cedula = r['cedula'] if r['cedula'] else 'N/A'
                        carpeta = r['carpeta'][:49] if r['carpeta'] else 'N/A'
                        estado = r['estado']
                        f.write(f"{archivo_name:<30} {cedula:<15} {carpeta:<50} {estado:<15}\n")
                    f.write("\n")

                # ==========================================
                # SECCIÓN 2: SIN CARPETA DESTINO
                # ==========================================
                sin_carpeta_lista = [r for r in resultados_ordenados if r['prioridad'] == 2]
                if sin_carpeta_lista:
                    f.write("=" * 120 + "\n")
                    f.write(f"⚠️  ARCHIVOS SIN CARPETA DESTINO ({len(sin_carpeta_lista)})\n")
                    f.write("=" * 120 + "\n")
                    f.write(f"{'ARCHIVO':<30} {'CÉDULA':<15} {'OBSERVACIÓN':<70}\n")
                    f.write("-" * 120 + "\n")
                    
                    for r in sin_carpeta_lista:
                        archivo_name = r['archivo'][:29]
                        cedula = r['cedula'] if r['cedula'] else 'N/A'
                        obs = f"No existe carpeta con formato X_{cedula}_NOMBRE"
                        f.write(f"{archivo_name:<30} {cedula:<15} {obs:<70}\n")
                    f.write("\n")

                # ==========================================
                # SECCIÓN 3: SIN CÉDULA EXTRAÍDA (AL FINAL)
                # ==========================================
                sin_cedula_lista = [r for r in resultados_ordenados if r['prioridad'] == 3 and r['estado'] == 'SIN_CEDULA']
                if sin_cedula_lista:
                    f.write("=" * 120 + "\n")
                    f.write(f"❌ ARCHIVOS SIN CÉDULA EXTRAÍDA - REQUIEREN REVISIÓN MANUAL ({len(sin_cedula_lista)})\n")
                    f.write("=" * 120 + "\n")
                    f.write(f"{'ARCHIVO':<30} {'OBSERVACIÓN':<85}\n")
                    f.write("-" * 120 + "\n")
                    
                    for r in sin_cedula_lista:
                        archivo_name = r['archivo'][:29]
                        obs = "No se pudo extraer cédula del documento - Verificar manualmente"
                        f.write(f"{archivo_name:<30} {obs:<85}\n")
                    f.write("\n")

                # ==========================================
                # SECCIÓN 4: ERRORES DE PROCESAMIENTO
                # ==========================================
                errores_lista = [r for r in resultados_ordenados if r['prioridad'] == 3 and 'ERROR:' in r['estado']]
                if errores_lista:
                    f.write("=" * 120 + "\n")
                    f.write(f"❌ ERRORES DE PROCESAMIENTO ({len(errores_lista)})\n")
                    f.write("=" * 120 + "\n")
                    f.write(f"{'ARCHIVO':<30} {'CÉDULA':<15} {'ERROR':<70}\n")
                    f.write("-" * 120 + "\n")
                    
                    for r in errores_lista:
                        archivo_name = r['archivo'][:29]
                        cedula = r['cedula'] if r['cedula'] else 'N/A'
                        error = r['estado'][:69]
                        f.write(f"{archivo_name:<30} {cedula:<15} {error:<70}\n")

            messagebox.showinfo("✓ Exportado", 
                               f"Log guardado exitosamente\n\n" +
                               f"✅ Exitosos: {exitosos}\n" +
                               f"⚠️  Sin carpeta: {sin_carpeta}\n" +
                               f"❌ Sin cédula: {sin_cedula}\n\n" +
                               f"Archivo: {archivo}")

        except Exception as e:
            messagebox.showerror("Error", f"Error al exportar log:\n{str(e)}")

if __name__ == "__main__":
    root = tk.Tk()
    app = ClasificadorDocumentosApp(root)
    root.mainloop()

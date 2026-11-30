"""Interface desktop para demonstrações locais e voluntárias."""
from concurrent.futures import ThreadPoolExecutor
import tkinter as tk
from tkinter import ttk

from .camera import Camera
from .brand import install_brand, mark, about
from .theme import apply_ledger_theme
from .session import Session

BG = "#f3f1ec"
PANEL = "#faf8f3"
INK = "#283345"
MUTED = "#505e71"
ACCENT = "#53617a"


class App:
    def __init__(self, root, engine, camera_index, simulated):
        self.root = root
        self.session = Session(engine)
        self.camera = Camera(camera_index)
        self.simulated = simulated
        self.frame = None
        self.photo = None
        self.future = None
        self.executor = ThreadPoolExecutor(max_workers=1)
        self.closed = False
        self.discard_pending = False
        self.consent = tk.BooleanVar(value=False)
        self.status = tk.StringVar(value="Simulação disponível." if simulated else "Câmera desligada.")
        self.result = tk.StringVar(value="Nenhuma comparação realizada.")
        self.metrics = tk.StringVar(value="")
        root.title("Face Recognition | Studio")
        root.configure(bg=BG)
        install_brand(root)
        root.geometry("1000x690")
        root.minsize(800, 610)
        root.protocol("WM_DELETE_WINDOW", self.close)
        self.build(engine.name)
        self.refresh()
        self.tick()

    def build(self, engine_name):
        style = apply_ledger_theme(self.root)
        style.configure("TButton", font=("Arial", 11), padding=9)
        style.configure("Accent.TButton", background=ACCENT, foreground="white")
        style.map("Accent.TButton", background=[("disabled", "#637086"), ("active", "#39465c")])
        style.configure("Consent.TCheckbutton", background=PANEL, foreground=INK)
        style.map("Consent.TCheckbutton", background=[("active", PANEL)])

        header = tk.Frame(self.root, bg=BG)
        header.pack(fill="x", padx=28, pady=(24, 16))
        mark(header, self.root, BG).pack(side="left", padx=(0, 14))
        ttk.Button(header, text="Sobre", command=lambda: about(self.root)).pack(side="right")
        tk.Label(header, text="FACE RECOGNITION", bg=BG, fg="#53617a",
                 font=("Arial", 11, "bold")).pack(anchor="w")
        tk.Label(header, text="Studio de demonstração", bg=BG, fg=INK,
                 font=("Georgia", 25, "bold")).pack(anchor="w", pady=4)
        tk.Label(header, text=f"{engine_name}  •  Processamento local  •  Sessão temporária",
                 bg=BG, fg=MUTED, font=("Arial", 11)).pack(anchor="w")

        content = tk.Frame(self.root, bg=BG)
        content.pack(fill="both", expand=True, padx=28, pady=(0, 16))
        content.columnconfigure(0, weight=3)
        content.columnconfigure(1, weight=2)
        content.rowconfigure(0, weight=1)
        left = tk.Frame(content, bg=PANEL, padx=16, pady=16)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        right = tk.Frame(content, bg=PANEL, padx=18, pady=16)
        right.grid(row=0, column=1, sticky="nsew")

        tk.Label(left, text="VISUALIZAÇÃO", bg=PANEL, fg=MUTED,
                 font=("Arial", 10, "bold")).pack(anchor="w", pady=(0, 12))
        self.preview = tk.Label(left, bg="#e8ebf1", fg=MUTED,
                                text="Simulação sem câmera\n\nUse os botões para testar o fluxo." if self.simulated else "Câmera desligada",
                                font=("Arial", 14))
        self.preview.pack(fill="both", expand=True)
        if not self.simulated:
            self.camera_button = ttk.Button(left, text="Ligar câmera", command=self.toggle_camera)
            self.camera_button.pack(fill="x", pady=(12, 0))

        tk.Label(right, text="SESSÃO", bg=PANEL, fg=MUTED,
                 font=("Arial", 10, "bold")).pack(anchor="w")
        tk.Label(right, textvariable=self.metrics, bg=PANEL, fg=INK,
                 font=("Arial", 14, "bold"), justify="left").pack(anchor="w", pady=(12, 8))
        if not self.simulated:
            ttk.Checkbutton(right, text="Autorizo testar meu próprio rosto",
                            style="Consent.TCheckbutton", variable=self.consent,
                            command=self.change_consent).pack(anchor="w", pady=(0, 12))
        tk.Label(right, text="1. Crie uma referência\n2. Compare uma nova amostra\n3. Encerre a sessão",
                 bg=PANEL, fg=MUTED, justify="left", font=("Arial", 11)).pack(anchor="w", pady=(0, 12))
        self.enroll_button = ttk.Button(right, text="Criar referência", style="Accent.TButton",
                                        command=lambda: self.process("enroll", 0.0))
        self.enroll_button.pack(fill="x", pady=3)
        self.compare_button = ttk.Button(right, text="Comparar amostra" if not self.simulated else "Simular amostra próxima",
                                         command=lambda: self.process("compare", 0.2))
        self.compare_button.pack(fill="x", pady=3)
        if self.simulated:
            self.other_button = ttk.Button(right, text="Simular amostra distante",
                                           command=lambda: self.process("compare", 0.8))
            self.other_button.pack(fill="x", pady=3)
        self.clear_button = ttk.Button(right, text="Limpar sessão", command=self.clear)
        self.clear_button.pack(fill="x", pady=3)
        tk.Label(right, textvariable=self.result, bg=PANEL, fg=INK, wraplength=270,
                 justify="left", font=("Arial", 12, "bold")).pack(anchor="w", pady=(16, 6))
        tk.Label(right, textvariable=self.status, bg=PANEL, fg=MUTED, wraplength=270,
                 justify="left", font=("Arial", 10)).pack(anchor="w")
        tk.Label(self.root, text="Demonstração experimental. Não comprova identidade, presença ou autorização de acesso.",
                 bg=BG, fg=MUTED, font=("Arial", 10), wraplength=740, justify="left").pack(
                     anchor="w", padx=28, pady=(0, 18))

    def change_consent(self):
        if not self.consent.get():
            self.stop_camera()
            if self.future is None:
                self.clear()
            else:
                self.discard_pending = True
                self.status.set("Autorização retirada. A sessão será descartada.")
        self.refresh()

    def toggle_camera(self):
        if self.camera.opened:
            self.stop_camera()
        elif self.consent.get():
            try:
                self.camera.open()
                self.status.set("Câmera ligada. Posicione apenas seu rosto.")
            except Exception as exc:
                self.status.set(str(exc))
        self.refresh()

    def stop_camera(self):
        self.camera.close()
        self.frame = None
        self.photo = None
        self.preview.configure(image="", text="Câmera desligada")
        self.status.set("Câmera desligada.")
        if self.future is None:
            self.session.clear()
            self.result.set("Nenhuma comparação realizada.")
        else:
            self.discard_pending = True

    def clear(self):
        self.session.clear()
        self.result.set("Nenhuma comparação realizada.")
        self.status.set("Sessão limpa. Nenhuma amostra foi gravada.")
        self.refresh()

    def refresh(self):
        busy = self.future is not None
        allowed = self.simulated or (self.consent.get() and self.camera.opened and self.frame is not None)
        self.metrics.set(f"Referência: {'criada' if self.session.ready else 'ausente'}\nComparações: {self.session.attempts}")
        self.enroll_button.configure(state="normal" if allowed and not busy and not self.session.ready else "disabled")
        state = "normal" if allowed and not busy and self.session.ready else "disabled"
        self.compare_button.configure(state=state)
        if self.simulated:
            self.other_button.configure(state=state)
        else:
            self.camera_button.configure(
                text="Desligar câmera" if self.camera.opened else "Ligar câmera",
                state="normal" if self.consent.get() and not busy else "disabled")
        self.clear_button.configure(state="disabled" if busy else "normal")

    def process(self, action, synthetic_value):
        if self.future is not None:
            return
        if self.simulated:
            frame = synthetic_value
        else:
            if not self.consent.get() or not self.camera.opened or self.frame is None:
                return
            frame = self.frame.copy()
        operation = self.session.enroll if action == "enroll" else self.session.compare
        self.future = self.executor.submit(operation, frame)
        self.status.set("Processando amostra…")
        self.refresh()

    def poll_result(self):
        if self.future is None or not self.future.done():
            return
        future, self.future = self.future, None
        try:
            result = future.result()
            if self.discard_pending or (not self.simulated and not self.consent.get()):
                self.discard_pending = False
                self.clear()
                return
            if result is None:
                self.result.set("Referência temporária criada.")
                self.status.set("Pronto para comparar.")
            else:
                label = "Compatível" if result.compatible else "Incompatível"
                self.result.set(f"{label} na demonstração\nDistância: {result.distance:.3f}")
                self.status.set("Resultado experimental; não comprova identidade.")
        except Exception as exc:
            if self.discard_pending or (not self.simulated and not self.consent.get()):
                self.discard_pending = False
                self.clear()
            else:
                self.result.set("Amostra não processada.")
                self.status.set(str(exc))
        self.refresh()

    def tick(self):
        if self.closed:
            return
        self.poll_result()
        if self.camera.opened:
            try:
                import cv2
                from PIL import Image, ImageTk
                self.frame = self.camera.read()
                rgb = cv2.cvtColor(self.frame, cv2.COLOR_BGR2RGB)
                image = Image.fromarray(rgb)
                image.thumbnail((max(1, self.preview.winfo_width()),
                                 max(1, self.preview.winfo_height())))
                self.photo = ImageTk.PhotoImage(image)
                self.preview.configure(image=self.photo, text="")
            except Exception as exc:
                self.stop_camera()
                self.status.set(f"Falha de câmera: {exc}")
            self.refresh()
        self.tick_id = self.root.after(60, self.tick)

    def close(self):
        if self.closed:
            return
        self.closed = True
        if getattr(self, "tick_id", None) is not None:
            self.root.after_cancel(self.tick_id)
        try:
            self.camera.close()
        finally:
            # Uma operação nativa já iniciada pode precisar terminar antes de
            # o processo sair. Nenhum resultado é persistido.
            self.frame = None
            self.photo = None
            self.executor.shutdown(wait=True, cancel_futures=True)
            self.future = None
            self.session.clear()
            self.root.destroy()


def run(engine, camera_index=0, simulated=False):
    root = tk.Tk()
    app = None
    try:
        app = App(root, engine, camera_index, simulated)
        root.mainloop()
    finally:
        if app is not None and not app.closed:
            app.close()

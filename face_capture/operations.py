"""Interface administrativa e operação local em um terminal supervisionado."""
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, time, timedelta
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from .biometrics import DescriptorEngine, Gallery
from .camera import Camera
from .brand import install_brand, mark, about
from .theme import apply_ledger_theme
from .cloud import check_cloud
from .reports import export_csv, export_xlsx
from .session import CaptureError
from .storage import MAX_SAMPLES, MIN_SAMPLES, NOTICE_VERSION, Store, local_timestamp

NOTICE = """O Face Capture usa descritores faciais para testes de presença de adultos voluntários.
O processamento e armazenamento são locais. Imagens brutas não são salvas pelo aplicativo.
A biometria é opcional: existe registro manual. Cada pessoa deve autorizar seu próprio cadastro.
É possível desativar, revogar a biometria e excluir o cadastro. Relatórios exportados e backups
devem ser tratados separadamente pelo responsável. O banco não possui criptografia própria.
A distância é experimental: não comprova identidade nem autoriza abertura de portas.
Use somente em terminal supervisionado, sem vigilância ou menores, após avaliação institucional
de finalidade, base legal, retenção, segurança e direitos dos titulares."""


def date_range(start, end):
    first = date.fromisoformat(start.strip()) if start.strip() else None
    last = date.fromisoformat(end.strip()) if end.strip() else None
    if first and last and first > last:
        raise ValueError("A data inicial deve ser anterior ou igual à final.")
    return (int(datetime.combine(first, time.min).timestamp()) if first else None,
            int(datetime.combine(last + timedelta(days=1), time.min).timestamp()) if last else None)


class OperationsApp:
    def __init__(self, root, store, method="lbph", camera_index=0):
        self.root, self.store = root, store
        self.engine = DescriptorEngine(method)
        self.camera = Camera(camera_index)
        self.executor = ThreadPoolExecutor(max_workers=1)
        self.future = None
        self.cloud_executor = ThreadPoolExecutor(max_workers=1)
        self.cloud_future = None
        self.cloud_status = tk.StringVar(value='API: verificando conexão…')
        self.generation = 0
        self.mode = None
        self.frame = self.photo = None
        self.gallery = None
        self.samples = []
        self.enrollment_id = None
        self.closed = False
        self.status = tk.StringVar(value="Terminal parado. Selecione uma operação.")
        self.result = tk.StringVar(value="Aguardando registro")
        self.quality = tk.StringVar(value="Nenhuma amostra")
        self.search = tk.StringVar()
        self.code = tk.StringVar()
        self.name = tk.StringVar()
        self.role = tk.StringVar()
        self.manual = tk.StringVar()
        self.consent = tk.BooleanVar(value=False)
        self.operator_confirm = tk.BooleanVar(value=False)
        self.cooldown = tk.StringVar(value=store.setting("cooldown", "60"))
        self.start_date = tk.StringVar(value=date.today().isoformat())
        self.end_date = tk.StringVar(value=date.today().isoformat())
        self.filter_code = tk.StringVar()
        self.sample_count = tk.StringVar(value="0 amostras")
        root.title("Face Recognition Studio 0.3.2 | Presença")
        root.geometry("1170x780")
        root.minsize(960, 690)
        root.configure(bg="#f3efe4")
        install_brand(root)
        root.protocol("WM_DELETE_WINDOW", self.close)
        self.build()
        self.refresh_people()
        self.refresh_history()
        self.refresh_cloud()
        self.tick_id = root.after(80, self.tick)

    def build(self):
        style = apply_ledger_theme(self.root)
        style.configure("TButton", padding=7)
        style.configure("Treeview", rowheight=28)
        style.configure("TNotebook.Tab", padding=(16, 9))
        header = tk.Frame(self.root, bg="#f3efe4")
        header.pack(fill="x", padx=24, pady=(16, 12))
        mark(header, self.root).pack(side="left", padx=(0, 14))
        controls = tk.Frame(header, bg="#f3efe4")
        controls.pack(side="right", padx=(14, 0))
        ttk.Button(controls, text="Verificar conexão", command=self.refresh_cloud).pack(fill="x", pady=(0, 5))
        ttk.Button(controls, text="Sobre", command=lambda: about(self.root)).pack(fill="x")
        identity = tk.Frame(header, bg="#f3efe4")
        identity.pack(side="left", fill="x", expand=True)
        tk.Label(identity, text="FACE RECOGNITION  /  STUDIO", bg="#f3efe4", fg="#365d47",
                 font=("Arial", 10, "bold")).pack(anchor="w")
        tk.Label(identity, text="Central de presença", bg="#f3efe4", fg="#25352d",
                 font=("Georgia", 24, "bold")).pack(anchor="w")
        tk.Label(identity, text="Terminal local supervisionado • " + self.engine.key,
                 bg="#f3efe4", fg="#536158").pack(anchor="w", pady=(3, 0))
        tk.Label(identity, textvariable=self.cloud_status, bg="#f3efe4", fg="#536158").pack(anchor="w", pady=(3, 0))
        footer = tk.Frame(self.root, bg="#f3efe4")
        footer.pack(side="bottom", fill="x", padx=24, pady=(8, 12))
        ttk.Button(footer, text="Privacidade e uso", style="Accent.TButton",
                   command=lambda: messagebox.showinfo("Privacidade", NOTICE, parent=self.root)).pack(side="right", padx=(10, 0))
        tk.Label(footer, textvariable=self.status, bg="#f3efe4", fg="#25352d",
                 wraplength=700, justify="left").pack(side="left", fill="x", expand=True)
        self.tabs = ttk.Notebook(self.root)
        self.tabs.pack(fill="both", expand=True, padx=24)
        self.operation = ttk.Frame(self.tabs, padding=16)
        self.people_tab = ttk.Frame(self.tabs, padding=16)
        self.history_tab = ttk.Frame(self.tabs, padding=16)
        for frame, label in ((self.operation, "Operação"), (self.people_tab, "Pessoas"), (self.history_tab, "Relatórios")):
            self.tabs.add(frame, text=label)
        self.build_operation()
        self.build_people()
        self.build_history()
        self.tabs.bind("<<NotebookTabChanged>>", self.tab_changed)

    def field(self, parent, label, variable, width=24):
        ttk.Label(parent, text=label).pack(anchor="w")
        entry = ttk.Entry(parent, textvariable=variable, width=width)
        entry.pack(fill="x", pady=(2, 8))
        return entry

    def preview_label(self, parent):
        label = tk.Label(parent, text="Câmera desligada", bg="#e5e9dd", fg="#536158", font=("Arial", 13))
        label.pack(fill="both", expand=True, pady=(4, 8))
        return label

    def build_operation(self):
        left = ttk.Frame(self.operation)
        left.pack(side="left", fill="both", expand=True, padx=(0, 14))
        ttk.Label(left, text="VISUALIZAÇÃO LOCAL", font=("Arial", 10, "bold")).pack(anchor="w", pady=(0, 6))
        self.op_preview = self.preview_label(left)
        right = ttk.Frame(self.operation, width=330)
        right.pack(side="right", fill="y")
        ttk.Label(right, text="Registro contínuo", font=("Arial", 16, "bold")).pack(anchor="w", pady=(0, 12))
        ttk.Checkbutton(right, text="Terminal supervisionado e participantes autorizados",
                        variable=self.operator_confirm, command=self.operator_changed).pack(anchor="w")
        self.field(right, "Intervalo entre registros (segundos)", self.cooldown)
        ttk.Button(right, text="Iniciar câmera e operação", style="Accent.TButton", command=self.start_operation).pack(fill="x", pady=4)
        ttk.Button(right, text="Parar operação", command=self.stop).pack(fill="x", pady=4)
        ttk.Label(right, textvariable=self.result, wraplength=310, font=("Arial", 13, "bold")).pack(anchor="w", pady=14)
        ttk.Separator(right).pack(fill="x", pady=8)
        ttk.Label(right, text="Registro manual", font=("Arial", 14, "bold")).pack(anchor="w")
        self.field(right, "Matrícula", self.manual)
        ttk.Button(right, text="Confirmar presença manual", style="Accent.TButton", command=self.record_manual).pack(fill="x")
        ttk.Label(right, text="A distância exibida não representa porcentagem de confiança.",
                  wraplength=310).pack(anchor="w", pady=12)

    def tree(self, parent, columns, widths):
        holder = ttk.Frame(parent)
        holder.pack(fill="both", expand=True)
        tree = ttk.Treeview(holder, columns=columns, show="headings", selectmode="browse")
        scrollbar = ttk.Scrollbar(holder, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        tree.pack(side="left", fill="both", expand=True)
        for col, width in zip(columns, widths):
            tree.heading(col, text=col)
            tree.column(col, width=width, minwidth=65, anchor="w")
        return tree

    def build_people(self):
        left = ttk.Frame(self.people_tab)
        left.pack(side="left", fill="both", expand=True, padx=(0, 12))
        searchbar = ttk.Frame(left)
        searchbar.pack(fill="x", pady=(0, 8))
        ttk.Entry(searchbar, textvariable=self.search).pack(side="left", fill="x", expand=True)
        ttk.Button(searchbar, text="Buscar", command=self.refresh_people).pack(side="left", padx=4)
        self.people_tree = self.tree(left, ("Matrícula", "Nome", "Função/turma", "Status", "Amostras"), (100, 160, 125, 85, 65))
        self.people_tree.bind("<<TreeviewSelect>>", self.selection_changed)
        actions = ttk.Frame(left)
        actions.pack(fill="x", pady=8)
        for label, action in (("Ativar/desativar", self.toggle_person), ("Revogar biometria", self.revoke),
                              ("Excluir pessoa", self.delete)):
            ttk.Button(actions, text=label, command=action).pack(side="left", padx=(0, 4))
        # A narrow/short window must keep every enrollment action reachable.
        side = ttk.Frame(self.people_tab)
        side.pack(side="right", fill="y")
        self.people_canvas = tk.Canvas(side, width=340, highlightthickness=0, bg="#fffaf0",
                                       takefocus=False, borderwidth=0)
        scroll = ttk.Scrollbar(side, orient="vertical", command=self.people_canvas.yview)
        self.people_canvas.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        self.people_canvas.pack(side="left", fill="both", expand=True)
        right = ttk.Frame(self.people_canvas, padding=(0, 0, 5, 0))
        window = self.people_canvas.create_window((0, 0), window=right, anchor="nw")
        right.bind("<Configure>", lambda _event: self.people_canvas.configure(
            scrollregion=self.people_canvas.bbox("all")))
        self.people_canvas.bind("<Configure>", lambda event: self.people_canvas.itemconfigure(
            window, width=event.width))
        ttk.Label(right, text="Novo cadastro", font=("Arial", 15, "bold")).pack(anchor="w")
        self.field(right, "Matrícula / ID", self.code)
        self.field(right, "Nome", self.name)
        self.field(right, "Função / turma", self.role)
        ttk.Button(right, text="Salvar pessoa", style="Accent.TButton", command=self.add_person).pack(fill="x")
        ttk.Separator(right).pack(fill="x", pady=10)
        ttk.Label(right, text="Biometria da pessoa selecionada", font=("Arial", 12, "bold")).pack(anchor="w")
        ttk.Checkbutton(right, text="Adulto autorizou este cadastro específico",
                        variable=self.consent, command=self.consent_changed).pack(anchor="w")
        self.enroll_preview = tk.Label(right, text="Câmera desligada", bg="#e5e9dd", fg="#536158", height=4)
        self.enroll_preview.pack(fill="x", pady=5)
        ttk.Label(right, textvariable=self.sample_count).pack(anchor="w")
        ttk.Label(right, textvariable=self.quality, wraplength=310).pack(anchor="w")
        buttons = ttk.Frame(right)
        buttons.pack(fill="x", pady=(4, 0))
        buttons.columnconfigure(0, weight=1)
        buttons.columnconfigure(1, weight=1)
        for index, (label, command) in enumerate((("Iniciar captura", self.start_enrollment),
                               ("Capturar amostra", self.capture_sample),
                               ("Importar foto", self.upload),
                               ("Salvar biometria", self.save_enrollment),
                               ("Cancelar captura", self.stop))):
            button = ttk.Button(buttons, text=label, command=command,
                                style="Accent.TButton" if label == "Salvar biometria" else "TButton")
            button.grid(row=index // 2, column=index % 2, sticky="ew", padx=2, pady=2)
            if label == "Cancelar captura":
                self.people_last_action = button

        def reveal(event):
            # Keyboard traversal scrolls the focused field/button into view.
            canvas = self.people_canvas
            total = max(1, right.winfo_height())
            y = event.widget.winfo_rooty() - right.winfo_rooty()
            top = canvas.canvasy(0)
            bottom = top + canvas.winfo_height()
            if y < top:
                canvas.yview_moveto(max(0, y - 5) / total)
            elif y + event.widget.winfo_height() > bottom:
                canvas.yview_moveto(max(0, y + event.widget.winfo_height() - canvas.winfo_height() + 5) / total)

        def wheel(event):
            amount = -1 if getattr(event, "num", None) == 4 or event.delta > 0 else 1
            self.people_canvas.yview_scroll(amount, "units")
            return "break"

        def bind_panel(widget):
            widget.bind("<FocusIn>", reveal, add="+")
            widget.bind("<MouseWheel>", wheel, add="+")
            widget.bind("<Button-4>", wheel, add="+")
            widget.bind("<Button-5>", wheel, add="+")
            for child in widget.winfo_children():
                bind_panel(child)

        bind_panel(right)

    def build_history(self):
        filters = ttk.Frame(self.history_tab)
        filters.pack(fill="x", pady=(0, 12))
        for label, variable in (("De (AAAA-MM-DD)", self.start_date), ("Até (AAAA-MM-DD)", self.end_date), ("Matrícula (opcional)", self.filter_code)):
            item = ttk.Frame(filters)
            item.pack(side="left", padx=(0, 8))
            self.field(item, label, variable, 19)
        ttk.Button(filters, text="Filtrar", command=self.refresh_history).pack(side="left", padx=5)
        self.history_tree = self.tree(self.history_tab, ("Data/hora", "Matrícula", "Nome", "Função/turma", "Origem", "Distância"),
                                      (190, 100, 180, 130, 100, 95))
        actions = ttk.Frame(self.history_tab)
        actions.pack(fill="x", pady=8)
        ttk.Button(actions, text="Exportar CSV", command=lambda: self.export("csv")).pack(side="left", padx=4)
        ttk.Button(actions, text="Exportar Excel", command=lambda: self.export("xlsx")).pack(side="left", padx=4)
        ttk.Label(actions, text="Tela: até 500 registros recentes; exportação: todos os filtrados.").pack(side="left", padx=10)

    def selected(self):
        selection = self.people_tree.selection()
        if not selection:
            raise ValueError("Selecione uma pessoa cadastrada.")
        return int(selection[0])

    def error(self, exc):
        self.status.set(str(exc))
        messagebox.showerror("Face Capture", str(exc), parent=self.root)

    def refresh_people(self):
        current = self.people_tree.selection()
        self.people_tree.delete(*self.people_tree.get_children())
        for row in self.store.people(self.search.get()):
            self.people_tree.insert("", "end", iid=str(row["id"]), values=(row["code"], row["name"], row["role"],
                                    "Ativo" if row["active"] else "Inativo", row["sample_count"]))
        if current and self.people_tree.exists(current[0]):
            self.people_tree.selection_set(current[0])

    def add_person(self):
        try:
            self.stop()
            person_id = self.store.add_person(self.code.get(), self.name.get(), self.role.get())
            for var in (self.code, self.name, self.role, self.search):
                var.set("")
            self.refresh_people()
            self.people_tree.selection_set(str(person_id))
            self.status.set("Pessoa cadastrada. A biometria é opcional.")
        except Exception as exc:
            self.error(exc)

    def selection_changed(self, _event=None):
        if self.enrollment_id is not None and self.people_tree.selection() != (str(self.enrollment_id),):
            self.stop()

    def toggle_person(self):
        try:
            person_id = self.selected()
            self.stop()
            person = self.store.person(person_id)
            self.store.set_active(person_id, not person["active"])
            self.refresh_people()
        except Exception as exc:
            self.error(exc)

    def revoke(self):
        try:
            person_id = self.selected()
            if messagebox.askyesno("Revogar biometria", "Excluir todos os descritores desta pessoa? O histórico administrativo será mantido.", parent=self.root):
                self.stop()
                self.store.revoke_biometrics(person_id)
                self.refresh_people()
                self.status.set("Descritores excluídos do banco ativo. Revise backups e exportações.")
        except Exception as exc:
            self.error(exc)

    def delete(self):
        try:
            person_id = self.selected()
            if messagebox.askyesno("Excluir pessoa", "Excluir cadastro, descritores e histórico desta pessoa? Esta ação não pode ser desfeita.", parent=self.root):
                self.stop()
                self.store.delete_person(person_id)
                self.refresh_people()
                self.refresh_history()
                self.status.set("Cadastro e histórico excluídos do banco ativo.")
        except Exception as exc:
            self.error(exc)

    def interval(self):
        value = int(self.cooldown.get())
        if not 1 <= value <= 86400:
            raise ValueError("Informe um intervalo entre 1 e 86400 segundos.")
        self.store.set_setting("cooldown", str(value))
        return value

    def record_manual(self):
        try:
            person = self.store.by_code(self.manual.get())
            if person is None:
                raise ValueError("Matrícula não encontrada.")
            if not messagebox.askyesno("Registro manual", f'Confirmar presença de {person["name"]} ({person["code"]})?', parent=self.root):
                return
            saved = self.store.record(person["id"], self.interval())
            self.status.set("Presença manual registrada." if saved else "Registro recente; duplicata evitada.")
            self.manual.set("")
            self.refresh_history()
        except Exception as exc:
            self.error(exc)

    def filters(self):
        start, end = date_range(self.start_date.get(), self.end_date.get())
        code = self.filter_code.get().strip()
        person = self.store.by_code(code) if code else None
        if code and person is None:
            raise ValueError("Matrícula não encontrada.")
        return start, end, person["id"] if person else None

    def refresh_history(self):
        try:
            filters = self.filters()
            self.history_tree.delete(*self.history_tree.get_children())
            for row in self.store.history(*filters, limit=500):
                self.history_tree.insert("", "end", values=(local_timestamp(row["occurred_at"]), row["code"],
                    row["name"], row["role"], row["source"], "" if row["distance"] is None else f'{row["distance"]:.4f}'))
        except Exception as exc:
            self.error(exc)

    def export(self, kind):
        try:
            filters = self.filters()
            filename = filedialog.asksaveasfilename(parent=self.root, defaultextension="." + kind,
                initialfile=f"presencas-{date.today()}.{kind}", filetypes=[(kind.upper(), "*." + kind)])
            if filename:
                (export_csv if kind == "csv" else export_xlsx)(Path(filename), self.store.history(*filters))
                self.status.set("Relatório exportado. Proteja o arquivo contra acesso não autorizado.")
        except Exception as exc:
            self.error(exc)

    def tab_changed(self, _event=None):
        self.stop()
        if self.tabs.select() == str(self.history_tab):
            self.refresh_history()

    def operator_changed(self):
        if not self.operator_confirm.get():
            self.stop()

    def consent_changed(self):
        if not self.consent.get():
            self.stop()

    def start_operation(self):
        try:
            self.stop()
            if not self.operator_confirm.get():
                raise ValueError("Confirme o uso supervisionado antes de iniciar.")
            self.operation_cooldown = self.interval()
            self.gallery = Gallery(self.engine, self.store.gallery(self.engine.key))
            if not self.gallery.people:
                raise ValueError("Não há cadastros biométricos ativos para este método.")
            self.camera.open()
            self.mode = "operation"
            self.status.set("Operação iniciada. Mantenha apenas um participante autorizado no quadro.")
        except Exception as exc:
            self.stop()
            self.error(exc)

    def prepare_enrollment(self):
        person_id = self.selected()
        if not self.consent.get():
            raise ValueError("Confirme o consentimento individual antes de capturar.")
        if not self.store.person(person_id)["active"]:
            raise ValueError("Pessoa desativada.")
        if self.mode != "enroll" or self.enrollment_id != person_id:
            self.stop(preserve_consent=True)
            self.mode, self.enrollment_id = "enroll", person_id

    def start_enrollment(self):
        try:
            self.prepare_enrollment()
            self.camera.open()
            self.status.set("Capture amostras distintas, uma por vez.")
        except Exception as exc:
            self.error(exc)

    def capture_sample(self):
        try:
            self.prepare_enrollment()
            if self.frame is None:
                raise ValueError("Ligue a câmera ou importe uma foto.")
            self.submit(self.frame.copy())
        except Exception as exc:
            self.error(exc)

    def upload(self):
        try:
            self.prepare_enrollment()
            if self.future is not None:
                raise ValueError("Aguarde o processamento atual.")
            filename = filedialog.askopenfilename(parent=self.root, filetypes=[("Fotos", "*.jpg *.jpeg *.png")])
            if not filename:
                return
            from PIL import Image, ImageOps
            import numpy as np
            import cv2
            if Path(filename).stat().st_size > 12 * 1024 * 1024:
                raise ValueError("Arquivo acima de 12 MB.")
            with Image.open(filename) as image:
                if image.width * image.height > 16000000:
                    raise ValueError("Imagem acima de 16 megapixels.")
                frame = cv2.cvtColor(np.array(ImageOps.exif_transpose(image).convert("RGB")), cv2.COLOR_RGB2BGR)
            self.submit(frame)
        except Exception as exc:
            self.error(exc)

    def submit(self, frame):
        if self.future is not None:
            return
        if self.mode == "enroll" and len(self.samples) >= MAX_SAMPLES:
            raise ValueError("Limite de amostras atingido. Salve o cadastro.")
        generation, mode, gallery = self.generation, self.mode, self.gallery
        def work():
            descriptor, quality = self.engine.extract(frame)
            return (gallery.match(descriptor) if mode == "operation" else descriptor), quality
        self.future = (generation, mode, self.executor.submit(work))

    def save_enrollment(self):
        try:
            if self.mode != "enroll" or self.enrollment_id != self.selected() or not self.consent.get():
                raise ValueError("Inicie um cadastro autorizado.")
            if self.future is not None:
                raise ValueError("Aguarde o processamento atual.")
            self.store.save_samples(self.enrollment_id, self.engine.key, self.samples, consent=True)
            self.stop()
            self.refresh_people()
            self.status.set("Cadastro biométrico salvo. Nenhuma foto foi gravada.")
        except Exception as exc:
            self.error(exc)

    def poll(self):
        if self.future is None or not self.future[2].done():
            return
        generation, mode, future = self.future
        self.future = None
        if generation != self.generation or self.mode != mode:
            return
        try:
            value, quality = future.result()
            if mode == "enroll" and self.consent.get():
                if value in self.samples:
                    raise CaptureError("Amostra repetida. Capture outra imagem.")
                self.samples.append(value)
                self.sample_count.set(f"{len(self.samples)} amostras (mínimo {MIN_SAMPLES})")
                self.quality.set("Amostra aceita. " + quality.message)
            elif mode == "operation" and self.operator_confirm.get():
                if value is None:
                    self.result.set("Sem correspondência aceita pelo limiar experimental.")
                else:
                    saved = self.store.record(value.person_id, self.operation_cooldown, source="biometric", distance=value.distance, enrollment_revision=value.enrollment_revision)
                    self.result.set(f"{value.name} | {value.code}\nDistância: {value.distance:.4f}\n" + ("Presença registrada" if saved else "Registro recente"))
        except CaptureError as exc:
            if mode == "enroll":
                self.quality.set(str(exc))
            else:
                self.result.set(str(exc))
        except Exception as exc:
            self.stop()
            self.error(exc)

    def refresh_cloud(self):
        if self.cloud_future is None:
            self.cloud_status.set("API: verificando conexão…")
            self.cloud_future = self.cloud_executor.submit(check_cloud)

    def tick(self):
        if self.closed:
            return
        if self.cloud_future is not None and self.cloud_future.done():
            connected = self.cloud_future.result()
            self.cloud_future = None
            self.cloud_status.set("API: conectada | presença local" if connected else "API: indisponível | modo local")
        self.poll()
        if self.camera.opened:
            try:
                import cv2
                from PIL import Image, ImageTk
                self.frame = self.camera.read()
                label = self.op_preview if self.mode == "operation" else self.enroll_preview
                picture = Image.fromarray(cv2.cvtColor(self.frame, cv2.COLOR_BGR2RGB))
                picture.thumbnail((max(1, label.winfo_width()), max(1, label.winfo_height())))
                self.photo = ImageTk.PhotoImage(picture)
                label.configure(image=self.photo, text="")
                if self.mode == "operation":
                    self.submit(self.frame.copy())
            except Exception as exc:
                self.stop()
                self.status.set(f"Câmera interrompida: {exc}")
        self.tick_id = self.root.after(100, self.tick)

    def stop(self, preserve_consent=False):
        self.generation += 1
        self.camera.close()
        self.mode, self.frame, self.photo, self.gallery, self.enrollment_id = None, None, None, None, None
        self.samples.clear()
        if not preserve_consent:
            self.consent.set(False)
        self.sample_count.set("0 amostras")
        self.quality.set("Nenhuma amostra")
        self.result.set("Aguardando registro")
        for label in (self.op_preview, self.enroll_preview):
            label.configure(image="", text="Câmera desligada")
        self.status.set("Terminal parado.")

    def close(self):
        if self.closed:
            return
        self.closed = True
        self.root.after_cancel(self.tick_id)
        try:
            self.stop()
        finally:
            self.cloud_executor.shutdown(wait=False, cancel_futures=True)
            self.executor.shutdown(wait=True, cancel_futures=True)
            self.store.close()
            self.root.destroy()


def run_operations(method="lbph", camera_index=0, path=None):
    root = tk.Tk()
    root.withdraw()
    store = Store(path)
    app = None
    try:
        if store.setting("notice") != NOTICE_VERSION:
            if not messagebox.askokcancel("Aviso de uso e privacidade", NOTICE, parent=root):
                return
            store.set_setting("notice", NOTICE_VERSION)
        root.deiconify()
        app = OperationsApp(root, store, method, camera_index)
        root.mainloop()
    finally:
        if app is not None:
            if not app.closed:
                app.close()
        else:
            store.close()
            root.destroy()

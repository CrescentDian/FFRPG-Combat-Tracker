import tkinter as tk
from tkinter import ttk, simpledialog, messagebox, filedialog
import json
from datetime import datetime
import os

# =========================
# MODELOS
# =========================

class Combatant:

    def __init__(self, name, level, hp, mp, initiative, group):

        self.name = name
        self.level = level

        self.hp = hp
        self.max_hp = hp

        self.mp = mp
        self.max_mp = mp

        self.initiative = initiative
        self.group = group

        self.status = []
        self.conditions = []  # Lista de {"name": string, "rounds": int}

    def to_dict(self):
        return {
            "name": self.name,
            "level": self.level,
            "hp": self.hp,
            "max_hp": self.max_hp,
            "mp": self.mp,
            "max_mp": self.max_mp,
            "initiative": self.initiative,
            "group": self.group,
            "conditions": self.conditions
        }

    @staticmethod
    def from_dict(data):
        c = Combatant(data["name"], data["level"], data["max_hp"], data["max_mp"], data["initiative"], data["group"])
        c.hp = data["hp"]
        c.mp = data["mp"]
        c.conditions = data.get("conditions", [])
        return c


class CombatManager:

    def get_combatant(self, name):
        for c in self.combatants:
            if c.name == name:
                return c
        return None

    def __init__(self):
        self.combatants = []
        self.turn_index = 0
        self.round = 1
        self.log_entries = []

    def add_combatant(self, c):
        self.combatants.append(c)

    def start(self):
        self.combatants.sort(key=lambda c: c.initiative, reverse=True)

    def current(self):
        if len(self.combatants) == 0:
            return None
        return self.combatants[self.turn_index]

    def next_turn(self):

        self.turn_index += 1

        if self.turn_index >= len(self.combatants):

            self.turn_index = 0
            self.round += 1

    def add_log(self, message):
        self.log_entries.append(message)

    def to_dict(self):
        return {
            "combatants": [c.to_dict() for c in self.combatants],
            "turn_index": self.turn_index,
            "round": self.round,
            "log_entries": self.log_entries
        }

    @staticmethod
    def from_dict(data):
        manager = CombatManager()
        manager.combatants = [Combatant.from_dict(c) for c in data["combatants"]]
        manager.turn_index = data["turn_index"]
        manager.round = data["round"]
        manager.log_entries = data["log_entries"]
        return manager


# =========================
# CORES DAS BARRAS
# =========================

def hp_color(current, maximum):

    if maximum <= 0:
        return "#444444"

    ratio = current / maximum

    if ratio <= 0:
        return "#555555"

    if ratio <= 0.10:
        return "#ff0000"

    if ratio <= 0.25:
        return "#ffd000"

    return "#00cc44"


def mp_color(current, maximum):

    if maximum <= 0:
        return "#444444"

    ratio = current / maximum

    # limitar entre 0 e 1
    ratio = max(0, min(1, ratio))

    # cor inicial (ciano)
    start_r, start_g, start_b = 0, 255, 255

    # cor final (cinza escuro)
    end_r, end_g, end_b = 80, 80, 80

    r = int(start_r + (end_r - start_r) * (1 - ratio))
    g = int(start_g + (end_g - start_g) * (1 - ratio))
    b = int(start_b + (end_b - start_b) * (1 - ratio))

    return f"#{r:02x}{g:02x}{b:02x}"

# =========================
# DESENHAR BARRA
# =========================

def draw_bar(canvas, x, y, width, height, current, maximum, color):

    canvas.create_rectangle(
        x, y,
        x + width,
        y + height,
        fill="#222222",
        outline=""
    )

    if maximum <= 0:
        return

    ratio = max(0, min(1, current / maximum))
    fill = width * ratio

    canvas.create_rectangle(
        x, y,
        x + fill,
        y + height,
        fill=color,
        outline=""
    )

# =========================
# JANELA DE STARTUP
# =========================

class StartupWindow:
    def __init__(self, root):
        self.root = root
        self.result = None
        
        self.root.title("Combat Tracker - Inicializar")
        self.root.geometry("300x150")
        self.root.resizable(False, False)
        
        frame = tk.Frame(root, padx=20, pady=20)
        frame.pack(fill="both", expand=True)
        
        tk.Label(frame, text="Bem-vindo ao Combat Tracker!", font=("Arial", 12, "bold")).pack(pady=10)
        
        tk.Button(
            frame,
            text="Novo Combate",
            command=self.new_combat,
            width=20
        ).pack(pady=5)
        
        tk.Button(
            frame,
            text="Carregar Combate",
            command=self.load_combat,
            width=20
        ).pack(pady=5)
        
        tk.Button(
            frame,
            text="Sair",
            command=self.quit,
            width=20
        ).pack(pady=5)
    
    def new_combat(self):
        self.result = "new"
        self.root.destroy()
    
    def load_combat(self):
        self.result = "load"
        self.root.destroy()
    
    def quit(self):
        self.result = "quit"
        self.root.destroy()

# =========================
# JANELA DE CRIAÇÃO DE COMBATE
# =========================

class NewCombatWindow:
    def __init__(self, root, callback):
        self.root = root
        self.callback = callback
        self.combatants = []
        self.groups = []
        self.editing_index = None
        
        self.root.title("Novo Combate")
        self.root.geometry("650x700")
        
        # Frame principal
        main_frame = tk.Frame(root, padx=10, pady=10)
        main_frame.pack(fill="both", expand=True)
        
        # Seção de grupos
        tk.Label(main_frame, text="Grupos de Combate", font=("Arial", 11, "bold")).pack(anchor="w")
        
        group_frame = tk.Frame(main_frame)
        group_frame.pack(fill="x", pady=5)
        
        tk.Label(group_frame, text="Nome do Grupo:").pack(side="left", padx=5)
        self.group_var = tk.StringVar()
        tk.Entry(group_frame, textvariable=self.group_var, width=20).pack(side="left", padx=5)
        tk.Button(group_frame, text="Adicionar Grupo", command=self.add_group).pack(side="left", padx=2)
        tk.Button(group_frame, text="Renomear Grupo", command=self.rename_group).pack(side="left", padx=2)
        
        self.groups_list = tk.Listbox(main_frame, height=3)
        self.groups_list.pack(fill="x", pady=5)
        
        # Seção de combatentes
        tk.Label(main_frame, text="Combatentes", font=("Arial", 11, "bold")).pack(anchor="w", pady=(10, 0))
        
        combatant_frame = tk.Frame(main_frame)
        combatant_frame.pack(fill="x", pady=5)
        
        tk.Label(combatant_frame, text="Nome:").grid(row=0, column=0, sticky="w", padx=2)
        self.name_var = tk.StringVar()
        self.name_var.trace_add("write", lambda *args: self.update_button_state())
        tk.Entry(combatant_frame, textvariable=self.name_var, width=12).grid(row=0, column=1, padx=2)
        
        tk.Label(combatant_frame, text="HP:").grid(row=0, column=2, sticky="w", padx=2)
        self.hp_var = tk.IntVar()
        tk.Entry(combatant_frame, textvariable=self.hp_var, width=8).grid(row=0, column=3, padx=2)
        
        tk.Label(combatant_frame, text="MP:").grid(row=0, column=4, sticky="w", padx=2)
        self.mp_var = tk.IntVar()
        tk.Entry(combatant_frame, textvariable=self.mp_var, width=8).grid(row=0, column=5, padx=2)
        
        tk.Label(combatant_frame, text="Init:").grid(row=1, column=0, sticky="w", padx=2)
        self.init_var = tk.IntVar()
        tk.Entry(combatant_frame, textvariable=self.init_var, width=8).grid(row=1, column=1, padx=2)
        
        tk.Label(combatant_frame, text="Grupo:").grid(row=1, column=2, sticky="w", padx=2)
        self.group_select_var = tk.StringVar()
        self.group_select = ttk.Combobox(combatant_frame, textvariable=self.group_select_var, state="readonly", width=10)
        self.group_select.grid(row=1, column=3, padx=2)
        
        self.add_button = tk.Button(combatant_frame, text="Adicionar Combatente", command=self.add_combatant)
        self.add_button.grid(row=1, column=4, columnspan=2, padx=2)
        
        self.combatants_list = tk.Listbox(main_frame, height=10)
        self.combatants_list.pack(fill="both", expand=True, pady=5)
        self.combatants_list.bind('<<ListboxSelect>>', self.on_combatant_select)
        
        # Botões para combatentes
        combatant_buttons_frame = tk.Frame(main_frame)
        combatant_buttons_frame.pack(fill="x", pady=5)
        
        tk.Button(combatant_buttons_frame, text="Remover Combatente", command=self.remove_combatant).pack(side="left", padx=5)
        tk.Button(combatant_buttons_frame, text="Limpar Formulário", command=self.clear_form).pack(side="left", padx=5)
        
        # Botões de ação
        button_frame = tk.Frame(main_frame)
        button_frame.pack(fill="x", pady=10)
        
        tk.Button(button_frame, text="Iniciar Combate", command=self.start_combat).pack(side="left", padx=5)
        tk.Button(button_frame, text="Cancelar", command=self.cancel).pack(side="left", padx=5)
    
    def add_group(self):
        group = self.group_var.get().strip()
        if group and group not in self.groups:
            self.groups.append(group)
            self.groups_list.insert(tk.END, group)
            self.group_select['values'] = self.groups
            self.group_var.set("")
    
    def rename_group(self):
        selection = self.groups_list.curselection()
        if not selection:
            messagebox.showerror("Erro", "Selecione um grupo na lista!")
            return
        
        old_name = self.groups_list.get(selection[0])
        
        new_name = simpledialog.askstring("Renomear Grupo", f"Novo nome para '{old_name}':")
        if new_name is None:
            return
        
        new_name = new_name.strip()
        if not new_name:
            messagebox.showerror("Erro", "Nome não pode ser vazio!")
            return
        
        if new_name in self.groups:
            messagebox.showerror("Erro", "Já existe um grupo com esse nome!")
            return
        
        idx = self.groups.index(old_name)
        self.groups[idx] = new_name
        
        # Atualizar na listbox
        self.groups_list.delete(idx)
        self.groups_list.insert(idx, new_name)
        
        # Atualizar nos combatentes
        for combatant in self.combatants:
            if combatant["group"] == old_name:
                combatant["group"] = new_name
        
        # Atualizar a listbox de combatentes
        self.refresh_combatants_list()
        
        # Atualizar dropdown
        self.group_select['values'] = self.groups
    
    def on_combatant_select(self, event):
        selection = self.combatants_list.curselection()
        if selection:
            self.editing_index = selection[0]
            combatant = self.combatants[self.editing_index]
            
            self.name_var.set(combatant["name"])
            self.hp_var.set(combatant["hp"])
            self.mp_var.set(combatant["mp"])
            self.init_var.set(combatant["initiative"])
            self.group_select_var.set(combatant["group"])
            
            # Começar em modo edição, mas vai mudar se o nome for alterado
            self.update_button_state()
    
    def update_button_state(self):
        """Atualiza o estado do botão baseado se está editando ou criando"""
        if self.editing_index is None:
            self.add_button.config(text="Adicionar Combatente")
            return
        
        # Verificar se o índice ainda é válido
        if self.editing_index >= len(self.combatants):
            self.editing_index = None
            self.add_button.config(text="Adicionar Combatente")
            return
        
        # Verificar se o nome atual é igual ao nome do combatente sendo editado
        current_name = self.name_var.get().strip()
        editing_name = self.combatants[self.editing_index]["name"]
        
        if current_name == editing_name:
            self.add_button.config(text="Atualizar Combatente")
        else:
            self.add_button.config(text="Adicionar Combatente")
    
    def add_combatant(self):
        name = self.name_var.get().strip()
        group = self.group_select_var.get()
        
        if not name or not group:
            messagebox.showerror("Erro", "Preencha todos os campos!")
            return
        
        try:
            hp = self.hp_var.get()
            mp = self.mp_var.get()
            init = self.init_var.get()
            if hp <= 0 or mp < 0:
                messagebox.showerror("Erro", "HP deve ser positivo e MP não pode ser negativo!")
                return
        except tk.TclError:
            messagebox.showerror("Erro", "Valores de HP, MP e Iniciativa devem ser números inteiros!")
            return
        
        if self.editing_index is not None:
            # Verificar se o nome mudou
            original_name = self.combatants[self.editing_index]["name"]
            
            if name == original_name:
                # Modo edição: atualizar o combatente
                self.combatants[self.editing_index] = {
                    "name": name,
                    "hp": hp,
                    "mp": mp,
                    "initiative": init,
                    "group": group
                }
                self.refresh_combatants_list()
                self.clear_form()
                messagebox.showinfo("Sucesso", "Combatente atualizado!")
            else:
                # Nome mudou: adicionar como novo combatente
                self.combatants.append({
                    "name": name,
                    "hp": hp,
                    "mp": mp,
                    "initiative": init,
                    "group": group
                })
                self.refresh_combatants_list()
                self.clear_form()
        else:
            # Modo adição: novo combatente
            self.combatants.append({
                "name": name,
                "hp": hp,
                "mp": mp,
                "initiative": init,
                "group": group
            })
            self.refresh_combatants_list()
            self.clear_form()
    
    def refresh_combatants_list(self):
        self.combatants_list.delete(0, tk.END)
        for combatant in self.combatants:
            self.combatants_list.insert(
                tk.END, 
                f"{combatant['name']} ({combatant['hp']}HP, {combatant['mp']}MP, Init:{combatant['initiative']}, {combatant['group']})"
            )
    
    def remove_combatant(self):
        selection = self.combatants_list.curselection()
        if not selection:
            messagebox.showerror("Erro", "Selecione um combatente na lista para remover!")
            return
        
        if messagebox.askyesno("Confirmar", "Tem certeza que deseja remover este combatente?"):
            del self.combatants[selection[0]]
            self.refresh_combatants_list()
            self.clear_form()
    
    def clear_form(self):
        self.name_var.set("")
        self.hp_var.set(0)
        self.mp_var.set(0)
        self.init_var.set(0)
        self.group_select_var.set("")
        self.editing_index = None
        self.add_button.config(text="Adicionar Combatente")
        self.combatants_list.selection_clear(0, tk.END)
    
    def start_combat(self):
        if not self.combatants:
            messagebox.showerror("Erro", "Adicione pelo menos um combatente!")
            return
        
        self.callback(self.combatants)
        # Não destruir aqui, o callback cuida disso
    
    def cancel(self):
        self.root.destroy()

# =========================
# UI
# =========================

class CombatUI:

    def __init__(self, root, manager):

        self.root = root
        self.manager = manager
        self.group_colors = {}

        self.root.title("Combat Tracker")
        self.root.geometry("1000x650")

        # Frame principal
        self.main_frame = tk.Frame(root)
        self.main_frame.pack(fill="both", expand=True)

        # Área superior (combate)
        self.combat_frame = tk.Frame(self.main_frame)
        self.combat_frame.pack(fill="both", expand=True)

        # Área inferior (log)
        self.log_frame = tk.Frame(self.main_frame, height=180, bg="#111111")
        self.log_frame.pack(fill="x", side="bottom")

        self.build_combat_area()
        self.build_log_area()

        self.build_controls_window()

        self.history_list.insert(tk.END, "⚔ Combate iniciado")
        self.history_list.insert(tk.END, "")
        
        # Se for um novo combate (sem histórico), inicia a rodada 1
        if not self.manager.log_entries:
            msg = f"Rodada {self.manager.round}"
            self.history_list.insert(tk.END, msg)
            self.manager.add_log(msg)
            msg = "----------------------"
            self.history_list.insert(tk.END, msg)
            self.manager.add_log(msg)
        else:
            # Carregar histórico salvo se houver
            for log_entry in self.manager.log_entries:
                self.history_list.insert(tk.END, log_entry)

        self.refresh()


    # =========================
    # Botão de Dano
    # =========================

    def open_damage_window(self):

        win = tk.Toplevel(self.root)
        win.title("HP")
        win.geometry("360x330")
        win.resizable(False, False)

        frame = tk.Frame(win, padx=10, pady=10)
        frame.pack(fill="both", expand=True)

        # ======================
        # Origem
        # ======================

        tk.Label(frame, text="Origem").grid(row=0, column=0, sticky="w")

        attacker_var = tk.StringVar()

        attackers = ["Sistema"] + [c.name for c in self.manager.combatants]

        attacker_menu = ttk.Combobox(
            frame,
            textvariable=attacker_var,
            values=attackers,
            state="readonly",
            width=18
        )
        attacker_menu.grid(row=0, column=1, pady=4)

        # ======================
        # Tipo
        # ======================

        tk.Label(frame, text="Tipo").grid(row=1, column=0, sticky="w")

        effect_type = tk.StringVar(value="damage")

        tipo_frame = tk.Frame(frame)
        tipo_frame.grid(row=1, column=1, sticky="w")

        tk.Radiobutton(tipo_frame, text="Dano", variable=effect_type, value="damage").pack(side="left")
        tk.Radiobutton(tipo_frame, text="Cura", variable=effect_type, value="heal").pack(side="left")

        # ======================
        # Tipo de alvo
        # ======================

        tk.Label(frame, text="Alvo").grid(row=2, column=0, sticky="w")

        target_type = tk.StringVar(value="single")

        def update_target_fields():

            mode = target_type.get()

            target_select.config(state="disabled")
            group_select.config(state="disabled")

            target_var.set("")
            group_var.set("")

            if mode == "single":
                target_select.config(state="readonly")

            elif mode == "group":
                group_select.config(state="readonly")


        target_frame = tk.Frame(frame)
        target_frame.grid(row=2, column=1, sticky="w")

        tk.Radiobutton(target_frame, text="Self", variable=target_type, value="self",
                    command=update_target_fields).pack(side="left")

        tk.Radiobutton(target_frame, text="Single", variable=target_type, value="single",
                    command=update_target_fields).pack(side="left")

        tk.Radiobutton(target_frame, text="Group", variable=target_type, value="group",
                    command=update_target_fields).pack(side="left")

        tk.Radiobutton(target_frame, text="All", variable=target_type, value="all",
                    command=update_target_fields).pack(side="left")

        # ======================
        # Alvo único
        # ======================

        tk.Label(frame, text="Combatente").grid(row=3, column=0, sticky="w")

        target_var = tk.StringVar()

        targets = [c.name for c in self.manager.combatants]

        target_select = ttk.Combobox(
            frame,
            textvariable=target_var,
            values=targets,
            state="readonly",
            width=18
        )

        target_select.grid(row=3, column=1, pady=4)

        # ======================
        # Grupo
        # ======================

        tk.Label(frame, text="Grupo").grid(row=4, column=0, sticky="w")

        group_var = tk.StringVar()

        groups = list(set(c.group for c in self.manager.combatants))

        group_select = ttk.Combobox(
            frame,
            textvariable=group_var,
            values=groups,
            state="readonly",
            width=18
        )

        group_select.grid(row=4, column=1, pady=4)

        update_target_fields()

        # ======================
        # Quantidade
        # ======================

        tk.Label(frame, text="Quantidade").grid(row=5, column=0, sticky="w")

        amount_var = tk.IntVar()

        tk.Entry(frame, textvariable=amount_var, width=10).grid(row=5, column=1, sticky="w", pady=4)

        # ======================
        # Aplicar
        # ======================

        def apply_hp():

            attacker = attacker_var.get()
            if not attacker:
                messagebox.showerror("Erro", "Selecione a origem!")
                return
            
            try:
                amount = amount_var.get()
                if amount <= 0:
                    messagebox.showerror("Erro", "A quantidade deve ser maior que zero!")
                    return
            except tk.TclError:
                messagebox.showerror("Erro", "A quantidade deve ser um número inteiro!")
                return
            
            effect = effect_type.get()
            target = target_type.get()

            targets = []

            if target == "self":
                current = self.manager.current()
                if current is None:
                    messagebox.showerror("Erro", "Nenhum combatente no turno atual!")
                    return
                targets = [current]

            elif target == "single":
                name = target_var.get()
                if not name:
                    messagebox.showerror("Erro", "Selecione um combatente!")
                    return
                for c in self.manager.combatants:
                    if c.name == name:
                        targets = [c]
                if not targets:
                    messagebox.showerror("Erro", "Combatente não encontrado!")
                    return

            elif target == "group":
                group = group_var.get()
                if not group:
                    messagebox.showerror("Erro", "Selecione um grupo!")
                    return
                targets = [c for c in self.manager.combatants if c.group == group]
                if not targets:
                    messagebox.showerror("Erro", "Nenhum combatente encontrado no grupo!")
                    return

            elif target == "all":
                targets = list(self.manager.combatants)
                if not targets:
                    messagebox.showerror("Erro", "Não há combatentes!")
                    return

            for c in targets:

                if effect == "damage":

                    c.hp -= amount
                    c.hp = max(0, c.hp)

                    msg = f"{attacker} causou {amount} em {c.name}"
                    self.history_list.insert(tk.END, msg)
                    self.manager.add_log(msg)

                else:

                    c.hp += amount
                    c.hp = min(c.max_hp, c.hp)

                    msg = f"{attacker} curou {amount} de {c.name}"
                    self.history_list.insert(tk.END, msg)
                    self.manager.add_log(msg)

            self.history_list.yview_moveto(1)

            self.refresh()
            win.destroy()

        tk.Button(frame, text="Aplicar", command=apply_hp).grid(row=6, column=0, columnspan=2, pady=10)

    def open_mp_window(self):

        window = tk.Toplevel(self.root)
        window.title("MP")
        window.geometry("250x150")
        window.resizable(False, False)

        frame = tk.Frame(window, padx=10, pady=10)
        frame.pack()

        # =======================
        # Tipo
        # =======================

        tk.Label(frame, text="Tipo").grid(row=0, column=0, sticky="w")

        action_type = tk.StringVar(value="spend")

        type_frame = tk.Frame(frame)
        type_frame.grid(row=0, column=1, sticky="w")

        tk.Radiobutton(type_frame, text="Gastar", variable=action_type, value="spend").pack(side="left")
        tk.Radiobutton(type_frame, text="Recuperar", variable=action_type, value="recover").pack(side="left")

        # =======================
        # Combatente
        # =======================

        tk.Label(frame, text="Combatente").grid(row=1, column=0, sticky="w")

        target_var = tk.StringVar()

        targets = [c.name for c in self.manager.combatants]

        target_select = ttk.Combobox(
            frame,
            textvariable=target_var,
            values=targets,
            state="readonly",
            width=18
        )

        target_select.grid(row=1, column=1, pady=4)

        # =======================
        # Quantidade
        # =======================

        tk.Label(frame, text="Quantidade").grid(row=2, column=0, sticky="w")

        value_var = tk.IntVar()

        tk.Entry(frame, textvariable=value_var, width=10).grid(row=2, column=1, sticky="w", pady=4)

        # =======================
        # Aplicar
        # =======================

        def apply_mp():
            name = target_var.get()
            if not name:
                messagebox.showerror("Erro", "Selecione um combatente!")
                return

            try:
                value = value_var.get()
                if value <= 0:
                    messagebox.showerror("Erro", "O valor deve ser maior que zero!")
                    return
            except tk.TclError:
                messagebox.showerror("Erro", "O valor deve ser um número inteiro!")
                return

            combatant = self.manager.get_combatant(name)

            if combatant is None:
                messagebox.showerror("Erro", "Combatente não encontrado!")
                return

            if action_type.get() == "spend":

                combatant.mp -= value
                combatant.mp = max(0, combatant.mp)

                msg = f"{combatant.name} gastou {value} MP"
                self.history_list.insert(tk.END, msg)
                self.manager.add_log(msg)

            else:

                combatant.mp += value
                combatant.mp = min(combatant.max_mp, combatant.mp)

                msg = f"{combatant.name} recuperou {value} MP"
                self.history_list.insert(tk.END, msg)
                self.manager.add_log(msg)

            self.refresh()
            window.destroy()

        tk.Button(frame, text="Aplicar", command=apply_mp).grid(row=3, column=0, columnspan=2, pady=10)


    # =========================
    # Botão de Iniciativa
    # =========================

    def open_initiative_window(self):

        window = tk.Toplevel(self.root)
        window.title("Modificar Iniciativa")
        window.geometry("280x180")
        window.resizable(False, False)

        frame = tk.Frame(window, padx=10, pady=10)
        frame.pack(fill="both", expand=True)

        # =======================
        # Combatente
        # =======================

        tk.Label(frame, text="Combatente").grid(row=0, column=0, sticky="w")

        target_var = tk.StringVar()

        targets = [c.name for c in self.manager.combatants]

        target_select = ttk.Combobox(
            frame,
            textvariable=target_var,
            values=targets,
            state="readonly",
            width=18
        )

        target_select.grid(row=0, column=1, pady=4)

        # =======================
        # Valor
        # =======================

        tk.Label(frame, text="Nova Iniciativa").grid(row=1, column=0, sticky="w")

        value_var = tk.IntVar()

        tk.Entry(frame, textvariable=value_var, width=10).grid(row=1, column=1, sticky="w", pady=4)

        # =======================
        # Aplicar
        # =======================

        def apply_initiative():
            name = target_var.get()
            if not name:
                messagebox.showerror("Erro", "Selecione um combatente!")
                return

            try:
                value = value_var.get()
            except tk.TclError:
                messagebox.showerror("Erro", "O valor deve ser um número inteiro!")
                return

            combatant = self.manager.get_combatant(name)

            if combatant is None:
                messagebox.showerror("Erro", "Combatente não encontrado!")
                return

            old_value = combatant.initiative
            combatant.initiative = value

            # re-ordenar combatentes
            self.manager.combatants.sort(key=lambda c: c.initiative, reverse=True)
            
            # Resetar turn_index se estiver inválido após reordenação
            if self.manager.turn_index >= len(self.manager.combatants):
                self.manager.turn_index = 0

            msg = f"{combatant.name} iniciativa alterada de {old_value} para {value}"
            self.history_list.insert(tk.END, msg)
            self.manager.add_log(msg)

            self.history_list.yview_moveto(1)

            self.refresh()
            window.destroy()

        tk.Button(frame, text="Aplicar", command=apply_initiative).grid(row=2, column=0, columnspan=2, pady=10)

    # =========================
    # Botão de Item
    # =========================

    def open_item_window(self):

        window = tk.Toplevel(self.root)
        window.title("Usar Item")
        window.geometry("280x150")
        window.resizable(False, False)

        frame = tk.Frame(window, padx=10, pady=10)
        frame.pack(fill="both", expand=True)

        # =======================
        # Combatente
        # =======================

        tk.Label(frame, text="Combatente").grid(row=0, column=0, sticky="w")

        target_var = tk.StringVar()

        targets = [c.name for c in self.manager.combatants]

        target_select = ttk.Combobox(
            frame,
            textvariable=target_var,
            values=targets,
            state="readonly",
            width=18
        )

        target_select.grid(row=0, column=1, pady=4)

        # =======================
        # Item
        # =======================

        tk.Label(frame, text="Nome do Item").grid(row=1, column=0, sticky="w")

        item_var = tk.StringVar()

        tk.Entry(frame, textvariable=item_var, width=20).grid(row=1, column=1, pady=4)

        # =======================
        # Aplicar
        # =======================

        def apply_item():
            name = target_var.get()
            if not name:
                messagebox.showerror("Erro", "Selecione um combatente!")
                return
            
            item = item_var.get().strip()
            if not item:
                messagebox.showerror("Erro", "Insira o nome do item!")
                return

            msg = f"{name} usou item {item}"
            self.history_list.insert(tk.END, msg)
            self.manager.add_log(msg)

            self.history_list.yview_moveto(1)

            self.refresh()
            window.destroy()

        tk.Button(frame, text="Aplicar", command=apply_item).grid(row=2, column=0, columnspan=2, pady=10)

    # =========================
    # Botão de Condições
    # =========================

    def open_conditions_window(self):

        window = tk.Toplevel(self.root)
        window.title("Adicionar Condição")
        window.geometry("280x150")
        window.resizable(False, False)

        frame = tk.Frame(window, padx=10, pady=10)
        frame.pack(fill="both", expand=True)

        # =======================
        # Combatente
        # =======================

        tk.Label(frame, text="Combatente").grid(row=0, column=0, sticky="w")

        target_var = tk.StringVar()

        targets = [c.name for c in self.manager.combatants]

        target_select = ttk.Combobox(
            frame,
            textvariable=target_var,
            values=targets,
            state="readonly",
            width=18
        )

        target_select.grid(row=0, column=1, pady=4)

        # =======================
        # Condição
        # =======================

        tk.Label(frame, text="Condição").grid(row=1, column=0, sticky="w")

        condition_var = tk.StringVar()

        tk.Entry(frame, textvariable=condition_var, width=20).grid(row=1, column=1, pady=4)

        # =======================
        # Rodadas
        # =======================

        tk.Label(frame, text="Rodadas").grid(row=2, column=0, sticky="w")

        rounds_var = tk.IntVar(value=3)

        tk.Entry(frame, textvariable=rounds_var, width=10).grid(row=2, column=1, sticky="w", pady=4)

        # =======================
        # Aplicar
        # =======================

        def apply_condition():
            name = target_var.get()
            if not name:
                messagebox.showerror("Erro", "Selecione um combatente!")
                return
            
            condition = condition_var.get().strip()
            if not condition:
                messagebox.showerror("Erro", "Insira o nome da condição!")
                return
            
            try:
                rounds = rounds_var.get()
                if rounds <= 0:
                    messagebox.showerror("Erro", "As rodadas devem ser maiores que zero!")
                    return
            except tk.TclError:
                messagebox.showerror("Erro", "As rodadas devem ser um número inteiro!")
                return

            combatant = self.manager.get_combatant(name)

            if combatant is None:
                messagebox.showerror("Erro", "Combatente não encontrado!")
                return

            combatant.conditions.append({
                "name": condition,
                "rounds": rounds
            })

            msg = f"{combatant.name} foi afetado por {condition} ({rounds} rodadas)"
            self.history_list.insert(tk.END, msg)
            self.manager.add_log(msg)

            self.history_list.yview_moveto(1)

            self.refresh()
            window.destroy()

        tk.Button(frame, text="Aplicar", command=apply_condition).grid(row=3, column=0, columnspan=2, pady=10)

    # =========================
    # Botão de Novo Combatente
    # =========================

    def open_new_combatant_window(self):

        window = tk.Toplevel(self.root)
        window.title("Adicionar Novo Combatente")
        window.geometry("350x220")
        window.resizable(False, False)

        frame = tk.Frame(window, padx=10, pady=10)
        frame.pack(fill="both", expand=True)

        # =======================
        # Nome
        # =======================

        tk.Label(frame, text="Nome").grid(row=0, column=0, sticky="w")

        name_var = tk.StringVar()

        tk.Entry(frame, textvariable=name_var, width=20).grid(row=0, column=1, pady=4)

        # =======================
        # HP
        # =======================

        tk.Label(frame, text="HP").grid(row=1, column=0, sticky="w")

        hp_var = tk.IntVar(value=100)

        tk.Entry(frame, textvariable=hp_var, width=10).grid(row=1, column=1, sticky="w", pady=4)

        # =======================
        # MP
        # =======================

        tk.Label(frame, text="MP").grid(row=2, column=0, sticky="w")

        mp_var = tk.IntVar(value=50)

        tk.Entry(frame, textvariable=mp_var, width=10).grid(row=2, column=1, sticky="w", pady=4)

        # =======================
        # Iniciativa
        # =======================

        tk.Label(frame, text="Iniciativa").grid(row=3, column=0, sticky="w")

        init_var = tk.IntVar(value=10)

        tk.Entry(frame, textvariable=init_var, width=10).grid(row=3, column=1, sticky="w", pady=4)

        # =======================
        # Grupo
        # =======================

        tk.Label(frame, text="Grupo").grid(row=4, column=0, sticky="w")

        group_var = tk.StringVar()

        groups = list(set(c.group for c in self.manager.combatants))

        group_select = ttk.Combobox(
            frame,
            textvariable=group_var,
            values=groups,
            state="readonly",
            width=18
        )

        group_select.grid(row=4, column=1, pady=4)

        # =======================
        # Aplicar
        # =======================

        def apply_combatant():
            name = name_var.get().strip()
            if not name:
                messagebox.showerror("Erro", "Insira o nome!")
                return
            
            group = group_var.get()
            if not group:
                messagebox.showerror("Erro", "Selecione um grupo!")
                return
            
            try:
                hp = hp_var.get()
                mp = mp_var.get()
                init = init_var.get()
                if hp <= 0:
                    messagebox.showerror("Erro", "HP deve ser maior que zero!")
                    return
                if mp < 0:
                    messagebox.showerror("Erro", "MP não pode ser negativo!")
                    return
            except tk.TclError:
                messagebox.showerror("Erro", "HP, MP e Iniciativa devem ser números inteiros!")
                return

            # Criar novo combatente
            new_combatant = Combatant(name, 1, hp, mp, init, group)
            self.manager.add_combatant(new_combatant)

            # Re-ordenar segundo iniciativa
            self.manager.combatants.sort(key=lambda c: c.initiative, reverse=True)

            msg = f"{name} juntou-se ao {group}"
            self.history_list.insert(tk.END, msg)
            self.manager.add_log(msg)

            self.history_list.yview_moveto(1)

            self.refresh()
            window.destroy()

        tk.Button(frame, text="Adicionar", command=apply_combatant).grid(row=5, column=0, columnspan=2, pady=10)

    # =========================

    def build_combat_area(self):

        main_frame = tk.Frame(self.combat_frame)
        main_frame.pack(fill="both", expand=True)

        # Frame esquerdo com scroll horizontal
        left_container = tk.Frame(main_frame)
        left_container.pack(side="left", fill="both", expand=True)

        # Canvas para scroll horizontal
        self.combat_canvas = tk.Canvas(left_container, bg="#f0f0f0", highlightthickness=0)
        scrollbar_x = tk.Scrollbar(left_container, orient="horizontal", command=self.combat_canvas.xview)
        
        self.combat_canvas.configure(xscrollcommand=scrollbar_x.set)
        self.combat_canvas.pack(fill="both", expand=True)
        scrollbar_x.pack(fill="x")

        # Frame interno do canvas onde os grupos serão adicionados
        self.left_frame = tk.Frame(self.combat_canvas, bg="#f0f0f0")
        self.canvas_window = self.combat_canvas.create_window((0, 0), window=self.left_frame, anchor="nw")
        
        # Bind para atualizar scrollregion quando a janela é redimensionada
        self.combat_canvas.bind("<Configure>", self._on_canvas_configure)
        
        # Forçar inicialização
        self.combat_canvas.update_idletasks()
        self.combat_canvas.config(scrollregion=self.combat_canvas.bbox("all"))

        # Frame direito (Iniciativa)
        self.right_frame = tk.Frame(main_frame, width=200, bg="#ECECEC")
        self.right_frame.pack(side="right", fill="y")
        self.right_frame.pack_propagate(False)

        tk.Label(
            self.right_frame,
            text="Iniciativa",
            font=("Arial", 12, "bold"),
            bg="#dddddd"
        ).pack(pady=5)

        self.order_list = tk.Listbox(self.right_frame)
        self.order_list.pack(fill="both", expand=True, padx=5, pady=5)

    def _on_canvas_configure(self, event):
        """Atualiza o scrollregion quando o canvas é redimensionado"""
        self.left_frame.update_idletasks()
        bbox = self.combat_canvas.bbox("all")
        if bbox:
            self.combat_canvas.config(scrollregion=bbox)

    # =========================

    def build_log_area(self):

        tk.Label(
            self.log_frame,
            text="Histórico de Combate",
            bg="#272727",
            fg="white",
            font=("Arial", 10, "bold")
        ).pack(anchor="w", padx=10, pady=5)

        log_container = tk.Frame(self.log_frame)
        log_container.pack(fill="both", expand=True, padx=10, pady=5)

        self.history_list = tk.Listbox(
            log_container,
            font=("Consolas", 10),
            bg="#525252",
            fg="#dddddd"
        )

        scrollbar = tk.Scrollbar(log_container)

        self.history_list.config(yscrollcommand=scrollbar.set)
        scrollbar.config(command=self.history_list.yview)

        self.history_list.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

    # =========================

    def build_controls_window(self):
        """Cria uma janela flutuante com os controles (não-fechável)"""
        controls_window = tk.Toplevel(self.root)
        controls_window.title("Controles de Combate")
        controls_window.geometry("450x200")
        controls_window.resizable(True, False)
        
        # Impedir que a janela seja fechada
        controls_window.protocol("WM_DELETE_WINDOW", lambda: None)
        
        frame = tk.Frame(controls_window, padx=10, pady=10)
        frame.pack(fill="both", expand=True)

        tk.Button(
            frame,
            text="HP!",
            command=self.open_damage_window,
            width=12
        ).grid(row=0, column=0, padx=5, pady=5)

        tk.Button(
            frame,
            text="MP!",
            command=self.open_mp_window,
            width=12
        ).grid(row=0, column=1, padx=5, pady=5)

        tk.Button(
            frame,
            text="Iniciativa",
            command=self.open_initiative_window,
            width=12
        ).grid(row=0, column=2, padx=5, pady=5)

        tk.Button(
            frame,
            text="Item",
            command=self.open_item_window,
            width=12
        ).grid(row=1, column=0, padx=5, pady=5)

        tk.Button(
            frame,
            text="Condição",
            command=self.open_conditions_window,
            width=12
        ).grid(row=1, column=1, padx=5, pady=5)

        tk.Button(
            frame,
            text="Novo Combatente",
            command=self.open_new_combatant_window,
            width=12
        ).grid(row=1, column=2, padx=5, pady=5)

        tk.Button(
            frame,
            text="Passar Turno",
            command=self.next_turn,
            width=12,
            bg="#90EE90"
        ).grid(row=2, column=0, padx=5, pady=5)

        tk.Button(
            frame,
            text="Salvar Combate",
            command=self.save_combat,
            width=12,
            bg="#87CEEB"
        ).grid(row=2, column=1, padx=5, pady=5)

        tk.Button(
            frame,
            text="Finalizar Combate",
            command=self.end_combat,
            width=12,
            bg="#FFB6C6"
        ).grid(row=2, column=2, padx=5, pady=5)

    # =========================

    def refresh(self):
        try:
            self.refresh_combatants()
            self.refresh_order()
        except Exception as e:
            messagebox.showerror("Erro na Atualização", f"Erro ao atualizar UI: {str(e)}")

    # =========================

    def refresh_combatants(self):

        for widget in self.left_frame.winfo_children():
            widget.destroy()

        # organizar combatentes por grupo
        groups = {}

        for c in self.manager.combatants:
            groups.setdefault(c.group, []).append(c)

        # Criar colunas usando grid em vez de pack(side="left")
        col = 0
        for group_name, members in groups.items():

            group_frame = tk.Frame(self.left_frame, bg="#e7e7e7", pady=4, width=380)
            group_frame.grid(row=0, column=col, sticky="nse", padx=6, pady=4)
            group_frame.grid_propagate(False)  # Travar largura

            total_hp = sum(c.hp for c in members)
            total_max_hp = sum(c.max_hp for c in members)

            tk.Label(
                group_frame,
                text=f"{group_name} ({total_hp}/{total_max_hp})",
                font=("Arial", 11, "bold"),
                bg="#e9e9e9",
                fg="black",
                wraplength=360
            ).pack(anchor="w", padx=6, pady=2)

            # barra de HP do grupo
            canvas = tk.Canvas(group_frame, width=360, height=14, bg="#ebebeb", highlightthickness=0)
            canvas.pack(padx=6, pady=2)

            draw_bar(canvas, 0, 0, 360, 10, total_hp, total_max_hp, hp_color(total_hp, total_max_hp))

            # Container scrollável para combatentes
            combatants_container = tk.Frame(group_frame, bg="#e7e7e7")
            combatants_container.pack(fill="both", expand=True, padx=0, pady=0)

            # Canvas com scrollbar para combatentes
            combatants_canvas = tk.Canvas(combatants_container, bg="#e7e7e7", highlightthickness=0, height=350)
            scrollbar = tk.Scrollbar(combatants_container, orient="vertical", command=combatants_canvas.yview)
            combatants_canvas.configure(yscrollcommand=scrollbar.set)
            
            combatants_canvas.pack(side="left", fill="both", expand=True)
            scrollbar.pack(side="right", fill="y")

            # Frame interno do canvas
            inner_frame = tk.Frame(combatants_canvas, bg="#e7e7e7")
            combatants_canvas.create_window((0, 0), window=inner_frame, anchor="nw")

            # combatentes
            for c in members:

                bg = "#a3a6d1" if c.group == "Players" else "#e2aaaa"

                frame = tk.Frame(inner_frame, bg=bg)
                frame.pack(fill="x", padx=4, pady=2)

                # Nome com conditions
                conditions_text = ""
                if c.conditions:
                    conditions_text = " - " + ", ".join([f"{cond['name']} ({cond['rounds']})" for cond in c.conditions])

                tk.Label(
                    frame,
                    text=c.name + conditions_text,
                    font=("Arial", 9, "bold"),
                    bg=bg,
                    fg="black",
                    wraplength=340
                ).pack(anchor="w", padx=4, pady=(2, 0))

                # HP bar
                hp_frame = tk.Frame(frame, bg=bg)
                hp_frame.pack(fill="x", padx=4, pady=(0, 1))
                
                hp_canvas = tk.Canvas(hp_frame, width=220, height=10, bg=bg, highlightthickness=0)
                hp_canvas.pack(side="left", padx=(0, 4))
                draw_bar(hp_canvas, 0, 0, 200, 10, c.hp, c.max_hp, hp_color(c.hp, c.max_hp))
                
                tk.Label(hp_frame, text=f"HP: {c.hp}/{c.max_hp}", font=("Arial", 8), bg=bg, fg="black").pack(side="left")

                # MP bar
                mp_frame = tk.Frame(frame, bg=bg)
                mp_frame.pack(fill="x", padx=4, pady=(0, 2))
                
                mp_canvas = tk.Canvas(mp_frame, width=220, height=10, bg=bg, highlightthickness=0)
                mp_canvas.pack(side="left", padx=(0, 4))
                draw_bar(mp_canvas, 0, 0, 200, 10, c.mp, c.max_mp, mp_color(c.mp, c.max_mp))
                
                tk.Label(mp_frame, text=f"MP: {c.mp}/{c.max_mp}", font=("Arial", 8), bg=bg, fg="black").pack(side="left")

            # Atualizar scroll region do canvas de combatentes
            inner_frame.update_idletasks()
            bbox_inner = combatants_canvas.bbox("all")
            if bbox_inner:
                combatants_canvas.config(scrollregion=bbox_inner)
            else:
                combatants_canvas.config(scrollregion=(0, 0, 350, 350))
            
            col += 1

        # Forçar atualização do canvas principal
        self.left_frame.update_idletasks()
        self.combat_canvas.configure(scrollregion=self.combat_canvas.bbox("all"))

    # =========================

    def refresh_order(self):

        self.order_list.delete(0, tk.END)

        rounds_to_show = 25
        current_round = self.manager.round
        order = self.manager.combatants
        current_turn = self.manager.turn_index

        for r in range(rounds_to_show):

            round_number = current_round + r

            self.order_list.insert(tk.END, "")
            self.order_list.insert(tk.END, f"Rodada {round_number}")
            self.order_list.insert(tk.END, "----------------------")

            for i, c in enumerate(order):

                marker = ""

                # marcar turno atual apenas na rodada atual
                if r == 0 and i == current_turn:
                    marker = "▶"

                self.order_list.insert(
                    tk.END,
                    f"{marker} {c.name} ({c.initiative})"
                )
    # =========================

    def next_turn(self):
        if not self.manager.combatants:
            messagebox.showerror("Erro", "Não há combatentes no combate!")
            return
            
        current = self.manager.current()
        
        if current is None:
            messagebox.showerror("Erro", "Não há combatentes no combate!")
            return

        # log do turno
        msg = f"{current.name} passou o turno"
        self.history_list.insert(tk.END, msg)
        self.manager.add_log(msg)

        self.manager.next_turn()

        # Se voltou para o início da rodada (turn_index == 0), é uma nova rodada
        if self.manager.turn_index == 0:
            # Decrementar condições de todos os combatentes
            for combatant in self.manager.combatants:
                conditions_to_remove = []
                for i, condition in enumerate(combatant.conditions):
                    condition['rounds'] -= 1
                    if condition['rounds'] <= 0:
                        conditions_to_remove.append(i)
                
                # Remover condições que expiraram (em ordem reversa para não bagunçar índices)
                for i in reversed(conditions_to_remove):
                    removed_condition = combatant.conditions.pop(i)
                    msg = f"{combatant.name} - {removed_condition['name']} expirou"
                    self.history_list.insert(tk.END, msg)
                    self.manager.add_log(msg)
            
            msg = ""
            self.history_list.insert(tk.END, msg)
            self.manager.add_log(msg)
            msg = f"Rodada {self.manager.round}"
            self.history_list.insert(tk.END, msg)
            self.manager.add_log(msg)
            msg = "----------------------"
            self.history_list.insert(tk.END, msg)
            self.manager.add_log(msg)

        self.history_list.yview_moveto(1)

        self.refresh()

    # =========================

    def save_combat(self):
        file_path = filedialog.asksaveasfilename(
            defaultextension=".json",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")],
            initialfile=f"combate_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        )

        if not file_path:
            return

        try:
            data = self.manager.to_dict()
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            messagebox.showinfo("Sucesso", "Combate salvo com sucesso!")
        except Exception as e:
            messagebox.showerror("Erro", f"Erro ao salvar: {str(e)}")

    def end_combat(self):
        if messagebox.askyesno("Finalizar Combate", "Salvar o log do combate em arquivo de texto?"):
            file_path = filedialog.asksaveasfilename(
                defaultextension=".txt",
                filetypes=[("Text files", "*.txt"), ("All files", "*.*")],
                initialfile=f"log_combate_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
            )

            if file_path:
                try:
                    with open(file_path, 'w', encoding='utf-8') as f:
                        f.write("=== LOG DE COMBATE ===\n")
                        f.write(f"Data: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}\n")
                        f.write("=" * 50 + "\n\n")

                        if not self.manager.log_entries:
                            f.write("[Log vazio]\n")
                        else:
                            for entry in self.manager.log_entries:
                                f.write(entry + "\n")

                    messagebox.showinfo("Sucesso", "Log salvo com sucesso!")
                except Exception as e:
                    messagebox.showerror("Erro", f"Erro ao salvar: {str(e)}")
                    return

        self.root.destroy()


# =========================
# MAIN
# =========================

def main():
    # Criar janela de startup
    startup = tk.Tk()
    startup_window = StartupWindow(startup)
    startup.mainloop()
    
    if startup_window.result == "quit":
        return
    
    if startup_window.result == "new":
        # Criar novo combate
        new_combat = tk.Tk()
        new_combat_window = NewCombatWindow(new_combat, lambda combatants: create_combat_from_data(combatants, new_combat))
        new_combat.mainloop()
    
    elif startup_window.result == "load":
        # Carregar combate antigo
        file_path = filedialog.askopenfilename(
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
        )

        if not file_path:
            return

        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            manager = CombatManager.from_dict(data)
            
            root = tk.Tk()
            ui = CombatUI(root, manager)
            root.mainloop()
        except Exception as e:
            messagebox.showerror("Erro", f"Erro ao carregar: {str(e)}")

def create_combat_from_data(combatants_data, window_to_close):
    window_to_close.destroy()
    
    manager = CombatManager()
    
    for data in combatants_data:
        c = Combatant(
            data["name"],
            1,
            data["hp"],
            data["mp"],
            data["initiative"],
            data["group"]
        )
        manager.add_combatant(c)
    
    manager.start()
    
    root = tk.Tk()
    ui = CombatUI(root, manager)
    root.mainloop()

if __name__ == "__main__":
    main()
"""
Лабораторна робота 05 -- Графічний інтерфейс (GUI) для системи моделювання
"Розумний будинок" (tkinter / ttk).

Варіант 2: експорт та імпорт парку сенсорів.
  * кнопки "Експорт списку" / "Імпорт списку" у блоці "Перелік сенсорів";
  * формати .csv та .ini (вибір файлу -- tkinter.filedialog);
  * перед імпортом messagebox.askyesno: очистити таблицю чи додати до існуючих.

Запуск: python main_gui.py
"""

import tkinter as tk
from datetime import datetime
from tkinter import ttk, messagebox, filedialog

# Імпорт логіки бекенду та візуалізації
from sensor_simulation import Environment, create_sensor, clear_sensor_data, simulate
from sensor_plot import plot_results
from sensor_io import (SensorRecord, SensorFileError, VALID_TYPES, make_record,
                       export_sensors, import_sensors)

FILE_TYPES = [("CSV-файл", "*.csv"), ("INI-файл", "*.ini"), ("Усі файли", "*.*")]

# Стартовий парк сенсорів -- 8 сенсорів варіанту 2 з ЛР4
DEFAULT_SENSORS = [
    SensorRecord("LivingRoom", 50.4501, 30.5234, "standard"),
    SensorRecord("Bedroom", 50.4512, 30.5201, "air_quality"),
    SensorRecord("Kitchen", 50.4490, 30.5240, "smart"),
    SensorRecord("Bathroom", 50.4505, 30.5250, "smart"),
    SensorRecord("Office", 50.4520, 30.5265, "air_quality"),
    SensorRecord("Garage", 50.4475, 30.5210, "standard"),
    SensorRecord("KidsRoom", 50.4462, 30.5225, "air_quality"),
    SensorRecord("Hallway", 50.4530, 30.5270, "standard"),
]


class SmartHomeApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Система моделювання 'Розумний будинок'")
        self.root.geometry("820x680")
        self.root.minsize(820, 680)

        # id сенсора -> назва (для підписів у легенді графіків)
        self.sensor_names: dict[str, str] = {}

        self.create_environment_frame()
        self.create_simulation_frame()
        self.create_sensors_frame()
        self.create_control_frame()

    # ------------------------------------------------------------ Розмітка

    def create_environment_frame(self):
        env_frame = ttk.LabelFrame(self.root, text="Параметри середовища")
        env_frame.pack(fill=tk.X, padx=10, pady=5)

        ttk.Label(env_frame, text="Базова температура (°C):").grid(
            row=0, column=0, padx=5, pady=5, sticky=tk.W)
        self.temp_var = tk.StringVar(value="21.0")
        ttk.Entry(env_frame, textvariable=self.temp_var, width=10).grid(
            row=0, column=1, padx=5, pady=5)

        ttk.Label(env_frame, text="Базова вологість (%):").grid(
            row=0, column=2, padx=5, pady=5, sticky=tk.W)
        self.hum_var = tk.StringVar(value="48")
        ttk.Entry(env_frame, textvariable=self.hum_var, width=10).grid(
            row=0, column=3, padx=5, pady=5)

        ttk.Label(env_frame, text="Базовий тиск (Па):").grid(
            row=0, column=4, padx=5, pady=5, sticky=tk.W)
        self.press_var = tk.StringVar(value="101200")
        ttk.Entry(env_frame, textvariable=self.press_var, width=15).grid(
            row=0, column=5, padx=5, pady=5)

    def create_simulation_frame(self):
        sim_frame = ttk.LabelFrame(self.root, text="Параметри симуляції")
        sim_frame.pack(fill=tk.X, padx=10, pady=5)

        ttk.Label(sim_frame, text="Початок (YYYY-MM-DDTHH:MM):").grid(
            row=0, column=0, padx=5, pady=5, sticky=tk.W)
        self.start_var = tk.StringVar(value="2025-11-01T00:00")
        ttk.Entry(sim_frame, textvariable=self.start_var, width=20).grid(
            row=0, column=1, padx=5, pady=5)

        ttk.Label(sim_frame, text="Кінець:").grid(
            row=0, column=2, padx=5, pady=5, sticky=tk.W)
        self.end_var = tk.StringVar(value="2025-11-01T23:00")
        ttk.Entry(sim_frame, textvariable=self.end_var, width=20).grid(
            row=0, column=3, padx=5, pady=5)

        ttk.Label(sim_frame, text="Частота (разів/год):").grid(
            row=1, column=0, padx=5, pady=5, sticky=tk.W)
        self.freq_var = tk.StringVar(value="2")
        ttk.Spinbox(sim_frame, from_=1, to=60, textvariable=self.freq_var, width=8).grid(
            row=1, column=1, padx=5, pady=5, sticky=tk.W)

    def create_sensors_frame(self):
        sens_frame = ttk.LabelFrame(self.root, text="Перелік сенсорів")
        sens_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

        # Кнопки пакуємо ЗНИЗУ першими, щоб таблиця не витіснила їх
        btn_frame = ttk.Frame(sens_frame)
        btn_frame.pack(fill=tk.X, padx=5, pady=5, side=tk.BOTTOM)

        ttk.Button(btn_frame, text="Додати сенсор",
                   command=self.open_add_sensor_dialog).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="Видалити обраний",
                   command=self.delete_selected_sensor).pack(side=tk.LEFT, padx=5)

        # [Варіант 2] Експорт / імпорт переліку сенсорів
        ttk.Button(btn_frame, text="Імпорт списку",
                   command=self.import_sensor_list).pack(side=tk.RIGHT, padx=5)
        ttk.Button(btn_frame, text="Експорт списку",
                   command=self.export_sensor_list).pack(side=tk.RIGHT, padx=5)

        self.count_var = tk.StringVar()
        ttk.Label(btn_frame, textvariable=self.count_var).pack(side=tk.LEFT, padx=15)

        tree_frame = ttk.Frame(sens_frame)
        tree_frame.pack(side=tk.TOP, fill=tk.BOTH, expand=True)

        columns = ("id", "name", "lat", "lon", "type")
        self.tree = ttk.Treeview(tree_frame, columns=columns, show="headings", height=10)

        self.tree.heading("id", text="ID")
        self.tree.heading("name", text="Назва")
        self.tree.heading("lat", text="Широта")
        self.tree.heading("lon", text="Довгота")
        self.tree.heading("type", text="Тип сенсора")

        self.tree.column("id", width=110)
        self.tree.column("name", width=170)
        self.tree.column("lat", width=110)
        self.tree.column("lon", width=110)
        self.tree.column("type", width=120)

        scrollbar = ttk.Scrollbar(tree_frame, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)

        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5, pady=5)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y, pady=5)

        for rec in DEFAULT_SENSORS:
            self.add_sensor_row(rec)

    def create_control_frame(self):
        ctrl_frame = ttk.Frame(self.root)
        ctrl_frame.pack(fill=tk.X, padx=10, pady=10)

        ttk.Button(ctrl_frame, text="Згенерувати дані",
                   command=self.run_simulation).pack(side=tk.LEFT, padx=10,
                                                     expand=True, fill=tk.X)
        ttk.Button(ctrl_frame, text="Показати графіки",
                   command=self.show_plots).pack(side=tk.RIGHT, padx=10,
                                                 expand=True, fill=tk.X)

    # ------------------------------------------------------------ Робота з таблицею

    def add_sensor_row(self, rec: SensorRecord):
        self.tree.insert("", tk.END, values=("-", rec.name, f"{rec.lat:.4f}",
                                             f"{rec.lon:.4f}", rec.type))
        self.update_count()

    def get_records(self) -> list[SensorRecord]:
        """Перетворює рядки Treeview у список SensorRecord."""
        records = []
        for child in self.tree.get_children():
            _, name, lat, lon, s_type = self.tree.item(child, "values")
            records.append(make_record(name, lat, lon, s_type))
        return records

    def update_count(self):
        self.count_var.set(f"Усього сенсорів: {len(self.tree.get_children())}")

    def open_add_sensor_dialog(self):
        dialog = tk.Toplevel(self.root)
        dialog.title("Додати сенсор")
        dialog.geometry("300x210")
        dialog.minsize(300, 210)
        # Модальне вікно: прив'язуємо до головного та перехоплюємо введення
        dialog.transient(self.root)
        dialog.grab_set()
        dialog.configure(bg=ttk.Style().lookup("TFrame", "background"))

        ttk.Label(dialog, text="Назва:").grid(row=0, column=0, padx=10, pady=10, sticky=tk.W)
        name_entry = ttk.Entry(dialog)
        name_entry.grid(row=0, column=1, padx=10, pady=10)
        name_entry.focus_set()

        ttk.Label(dialog, text="Широта:").grid(row=1, column=0, padx=10, pady=5, sticky=tk.W)
        lat_entry = ttk.Entry(dialog)
        lat_entry.grid(row=1, column=1, padx=10, pady=5)
        lat_entry.insert(0, "50.4500")

        ttk.Label(dialog, text="Довгота:").grid(row=2, column=0, padx=10, pady=5, sticky=tk.W)
        lon_entry = ttk.Entry(dialog)
        lon_entry.grid(row=2, column=1, padx=10, pady=5)
        lon_entry.insert(0, "30.5200")

        ttk.Label(dialog, text="Тип:").grid(row=3, column=0, padx=10, pady=10, sticky=tk.W)
        type_cb = ttk.Combobox(dialog, values=list(VALID_TYPES), state="readonly")
        type_cb.grid(row=3, column=1, padx=10, pady=10)
        type_cb.set("standard")

        def save_sensor():
            try:
                rec = make_record(name_entry.get(), lat_entry.get(),
                                  lon_entry.get(), type_cb.get())
            except ValueError as e:
                messagebox.showerror("Помилка", f"Некоректні дані: {e}.", parent=dialog)
                return
            self.add_sensor_row(rec)
            dialog.destroy()

        btn_frame = ttk.Frame(dialog)
        btn_frame.grid(row=4, column=0, columnspan=2, pady=10)
        ttk.Button(btn_frame, text="Зберегти", command=save_sensor).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="Скасувати", command=dialog.destroy).pack(side=tk.LEFT, padx=5)
        dialog.bind("<Return>", lambda _e: save_sensor())
        dialog.bind("<Escape>", lambda _e: dialog.destroy())

    def delete_selected_sensor(self):
        selected_items = self.tree.selection()
        if not selected_items:
            messagebox.showwarning("Увага", "Оберіть сенсор.")
            return
        for item in selected_items:
            self.tree.delete(item)
        self.update_count()

    # ------------------------------------------------------------ [Варіант 2] Експорт / імпорт

    def export_sensor_list(self):
        if not self.tree.get_children():
            messagebox.showwarning("Увага", "Таблиця порожня -- немає що експортувати.")
            return
        path = filedialog.asksaveasfilename(
            parent=self.root, title="Експорт переліку сенсорів",
            defaultextension=".csv", initialfile="sensors.csv", filetypes=FILE_TYPES)
        if not path:  # користувач натиснув "Скасувати"
            return
        try:
            count = export_sensors(path, self.get_records())
        except (OSError, ValueError) as e:
            messagebox.showerror("Помилка", f"Не вдалося зберегти файл:\n{e}")
            return
        messagebox.showinfo("Експорт", f"Експортовано сенсорів: {count}\nФайл: {path}")

    def import_sensor_list(self):
        path = filedialog.askopenfilename(
            parent=self.root, title="Імпорт переліку сенсорів", filetypes=FILE_TYPES)
        if not path:
            return
        try:
            records, errors = import_sensors(path)
        except (OSError, UnicodeDecodeError, SensorFileError) as e:
            messagebox.showerror("Помилка імпорту", str(e))
            return
        if not records:
            details = "\n".join(errors[:10])
            messagebox.showerror("Помилка імпорту",
                                 "У файлі не знайдено коректних сенсорів.\n" + details)
            return

        clear_table = False
        if self.tree.get_children():
            clear_table = messagebox.askyesno(
                "Імпорт списку",
                f"У файлі знайдено сенсорів: {len(records)}.\n\n"
                "Очистити поточну таблицю перед завантаженням?\n\n"
                "Так -- замінити поточний перелік\n"
                "Ні -- додати до існуючих сенсорів")

        added, duplicates = self.load_records(records, clear_table)

        message = f"Завантажено сенсорів: {added}"
        if duplicates:
            message += f"\nПропущено дублікатів: {duplicates}"
        if errors:
            message += f"\nПропущено некоректних записів: {len(errors)}\n" + "\n".join(errors[:10])
        messagebox.showinfo("Імпорт", message)

    def load_records(self, records: list[SensorRecord], clear_table: bool) -> tuple[int, int]:
        """
        Додає записи в таблицю. Якщо clear_table -- спершу очищує її.
        Сенсори, що вже є в таблиці (однакові назва, координати і тип), пропускаються.
        Повертає (кількість доданих, кількість дублікатів).
        """
        if clear_table:
            self.tree.delete(*self.tree.get_children())

        existing = {(r.name, round(r.lat, 4), round(r.lon, 4), r.type)
                    for r in self.get_records()}
        added = duplicates = 0
        for rec in records:
            key = (rec.name, round(rec.lat, 4), round(rec.lon, 4), rec.type)
            if key in existing:
                duplicates += 1
                continue
            existing.add(key)
            self.add_sensor_row(rec)
            added += 1
        self.update_count()
        return added, duplicates

    # ------------------------------------------------------------ Симуляція та графіки

    def run_simulation(self):
        try:
            env = Environment(
                base_temp=float(self.temp_var.get()),
                base_hum=int(self.hum_var.get()),
                base_pres=int(self.press_var.get())
            )
            start_dt = datetime.fromisoformat(self.start_var.get().strip())
            end_dt = datetime.fromisoformat(self.end_var.get().strip())
            if end_dt < start_dt:
                raise ValueError("час завершення раніше за час початку")
            freq = int(self.freq_var.get())
            if not 1 <= freq <= 60:
                raise ValueError("частота має бути від 1 до 60 разів на годину")
            step_minutes = 60 // freq

            if not self.tree.get_children():
                messagebox.showwarning("Увага", "Додайте сенсори!")
                return

            clear_sensor_data()  # видаляємо CSV попереднього запуску
            self.sensor_names.clear()
            sensors_list = []
            for child in self.tree.get_children():
                _, name, lat, lon, s_type = self.tree.item(child, "values")
                sensor_obj = create_sensor(s_type, float(lat), float(lon), name, env)
                sensors_list.append(sensor_obj)
                self.sensor_names[sensor_obj.id] = name
                self.tree.item(child, values=(sensor_obj.id, name, lat, lon, s_type))

            steps = simulate(sensors_list, start_dt, end_dt, step_minutes)
            messagebox.showinfo(
                "Успіх",
                f"Згенеровано дані для {len(sensors_list)} сенсорів.\n"
                f"Кроків моделювання: {steps} (крок {step_minutes} хв).")
        except ValueError as e:
            messagebox.showerror("Помилка вводу", f"Невірний формат: {e}")
        except Exception as e:
            messagebox.showerror("Помилка", f"Сталася помилка:\n{e}")

    def show_plots(self):
        try:
            if not plot_results(labels=self.sensor_names):
                messagebox.showwarning("Увага", "Не знайдено даних. Запустіть симуляцію.")
        except Exception as e:
            messagebox.showerror("Помилка", f"Помилка при побудові графіків:\n{e}")


def main():
    root = tk.Tk()
    style = ttk.Style(root)
    if "clam" in style.theme_names():
        style.theme_use("clam")
    # Синхронізуємо колір фону головного вікна з кольором теми ttk
    root.configure(bg=style.lookup("TFrame", "background"))

    SmartHomeApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()

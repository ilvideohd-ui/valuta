import tkinter as tk
from tkinter import ttk, messagebox
import requests
import json
import threading

# --- Настройки ---
API_URL = "https://api.exchangerate-api.com/v4/latest/USD"  # Базовая валюта по умолчанию
HISTORY_FILE = "history.json"


# --- Классы и функции ---

class CurrencyConverterApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Currency Converter")
        self.root.geometry("600x450")
        self.root.resizable(False, False)

        # Данные
        self.rates = {}
        self.currencies = ["USD", "EUR", "GBP", "JPY", "CNY", "RUB", "CHF"]
        self.history = self.load_history()

        # Создание виджетов
        self.create_widgets()
        self.update_rates()  # Загрузка курсов при старте

    def create_widgets(self):
        # Рамка для ввода
        frame_input = ttk.LabelFrame(self.root, text="Конвертация", padding=(10, 5))
        frame_input.pack(pady=10, padx=10, fill="x")

        # Валюта "Из"
        ttk.Label(frame_input, text="Из:").grid(row=0, column=0, sticky="e", padx=5)
        self.from_var = tk.StringVar(value="USD")
        self.from_combo = ttk.Combobox(frame_input, textvariable=self.from_var,
                                       values=self.currencies, state="readonly", width=5)
        self.from_combo.grid(row=0, column=1, sticky="w")

        # Валюта "В"
        ttk.Label(frame_input, text="В:").grid(row=0, column=2, sticky="e", padx=(20, 5))
        self.to_var = tk.StringVar(value="RUB")
        self.to_combo = ttk.Combobox(frame_input, textvariable=self.to_var,
                                     values=self.currencies, state="readonly", width=5)
        self.to_combo.grid(row=0, column=3, sticky="w")

        # Сумма
        ttk.Label(frame_input, text="Сумма:").grid(row=1, column=0, sticky="e", padx=5)
        self.amount_entry = ttk.Entry(frame_input)
        self.amount_entry.grid(row=1, column=1, columnspan=3, sticky="ew", padx=5)

        # Кнопка Конвертировать
        self.convert_btn = ttk.Button(frame_input, text="Конвертировать", command=self.start_conversion_thread)
        self.convert_btn.grid(row=2, column=0, columnspan=4, pady=10)

        # Таблица истории
        self.create_history_table()

    def create_history_table(self):
        frame_table = ttk.Frame(self.root)
        frame_table.pack(pady=(0, 10), padx=10, fill="both", expand=True)

        columns = ("date_time", "from_cur", "to_cur", "amount", "result")
        self.tree = ttk.Treeview(frame_table, columns=columns, show="headings")

        self.tree.heading("date_time", text="Время")
        self.tree.heading("from_cur", text="Из")
        self.tree.heading("to_cur", text="В")
        self.tree.heading("amount", text="Сумма")
        self.tree.heading("result", text="Результат")

        self.tree.column("date_time", width=120)
        self.tree.column("from_cur", width=60)
        self.tree.column("to_cur", width=60)
        self.tree.column("amount", width=80)
        self.tree.column("result", width=80)

        self.tree.pack(fill="both", expand=True)

    def update_rates(self):
        """Загружает курсы валют в отдельном потоке"""
        threading.Thread(target=self._fetch_rates).start()

    def _fetch_rates(self):
        try:
            response = requests.get(API_URL)
            response.raise_for_status()
            data = response.json()
            if data.get('result') == 'success':
                self.rates = data['rates']
                self.currencies = sorted(list(self.rates.keys()))  # Обновляем список валют

                # Обновляем Combobox в главном потоке
                self.root.after(0, self._update_ui_rates)
            else:
                messagebox.showerror("Ошибка API", "Не удалось получить данные о курсах.")
                self.root.after(0, self._disable_controls)

        except Exception as e:
            messagebox.showerror("Ошибка сети", str(e))
            self.root.after(0, self._disable_controls)

    def _update_ui_rates(self):
        """Обновляет выпадающие списки валют"""
        self.from_combo['values'] = self.currencies
        self.to_combo['values'] = self.currencies

    def _disable_controls(self):
        self.convert_btn.config(state="disabled")
        self.amount_entry.config(state="disabled")
        self.from_combo.config(state="disabled")
        self.to_combo.config(state="disabled")

    def is_valid_amount(self):
        value = self.amount_entry.get()
        try:
            amount = float(value)
            return amount > 0
        except ValueError:
            return False

    def start_conversion_thread(self):
        """Запускает конвертацию в отдельном потоке"""
        if not self.is_valid_amount():
            messagebox.showwarning("Ошибка ввода", "Пожалуйста, введите положительное число в поле суммы.")
            return

        if not self.rates:
            messagebox.showwarning("Нет данных", "Курсы валют еще не загружены. Пожалуйста, подождите.")
            return

            # Блокируем кнопку во время вычислений
        self.convert_btn.config(state="disabled")
        threading.Thread(target=self.perform_conversion).start()


def perform_conversion(self):
    """Основная логика конвертации"""

    from_cur = self.from_var.get()
    to_cur = self.to_var.get()

    # Получаем курс. Если базовая валюта не USD (как в API), нужно пересчитать.
    rate_from = 1.0 if from_cur == 'USD' else 1 / self.rates[from_cur]
    rate_to = 1.0 if to_cur == 'USD' else 1 / self.rates[to_cur]

    exchange_rate = rate_to / rate_from

    amount = float(self.amount_entry.get())
    result = round(amount * exchange_rate, 2)

    entry = {
        "date_time": tk.datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "from": from_cur,
        "to": to_cur,
        "amount": amount,
        "result": result,
        "rate": exchange_rate
    }

    self.history.append(entry)
    self.save_history()

    # Обновляем таблицу в главном потоке (thread-safe)
    self.root.after(0, lambda: self.update_history_table(entry))

    # Разблокируем кнопку
    self.root.after(0, lambda: self.convert_btn.config(state="normal"))


def update_history_table(self, entry):
    """Добавляет строку в таблицу истории"""
    self.tree.insert("", tk.END, values=(
        entry["date_time"],
        entry["from"],
        entry["to"],
        entry["amount"],
        entry["result"]
    ))
    # Прокручиваем таблицу вниз к новой записи
    self.tree.yview_moveto(1.0)


def load_history(self):
    """Загружает историю из файла JSON"""
    try:
        with open(HISTORY_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return []


def save_history(self):
    """Сохраняет историю в файл JSON"""
    with open(HISTORY_FILE, 'w', encoding='utf-8') as f:
        json.dump(self.history, f, ensure_ascii=False, indent=4)


# --- Запуск приложения ---
if __name__ == "__main__":
    root = tk.Tk()
    app = CurrencyConverterApp(root)
    root.mainloop()
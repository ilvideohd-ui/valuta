Структура файлов
main.py — основной файл с кодом программы.
history.json — файл для хранения истории операций (создается автоматически).
Файл main.py
Важно: Перед запуском убедитесь, что у вас установлены необходимые библиотеки. Выполните в терминале:
pip install requests

import tkinter as tk
from tkinter import ttk, messagebox
import requests
import json
import threading
import datetime

# --- Настройки приложения ---
API_URL = "https://api.exchangerate-api.com/v4/latest/USD"  # Базовая валюта API
HISTORY_FILE = "history.json"

class CurrencyConverterApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Конвертер валют")
        self.root.geometry("650x500")
        self.root.resizable(False, False)

        # Данные приложения
        self.rates = {}
        self.currencies = ["USD", "EUR", "GBP", "JPY", "CNY", "RUB", "CHF"]
        self.history = self.load_history()

        # Создаем интерфейс
        self.create_widgets()
        
        # Загружаем курсы валют при запуске в отдельном потоке
        threading.Thread(target=self.fetch_rates, daemon=True).start()

    def create_widgets(self):
        # --- Рамка для ввода данных ---
        input_frame = ttk.LabelFrame(self.root, text="Конвертация", padding=(10, 5))
        input_frame.pack(pady=10, padx=10, fill="x")

        # Валюта "Из"
        ttk.Label(input_frame, text="Из:").grid(row=0, column=0, sticky="e", padx=5)
        self.from_var = tk.StringVar(value="USD")
        self.from_combo = ttk.Combobox(input_frame, textvariable=self.from_var, 
                                       values=self.currencies, state="readonly", width=6)
        self.from_combo.grid(row=0, column=1, sticky="w")

        # Валюта "В"
        ttk.Label(input_frame, text="В:").grid(row=0, column=2, sticky="e", padx=(20, 5))
        self.to_var = tk.StringVar(value="RUB")
        self.to_combo = ttk.Combobox(input_frame, textvariable=self.to_var,
                                     values=self.currencies, state="readonly", width=6)
        self.to_combo.grid(row=0, column=3, sticky="w")

        # Поле для суммы
        ttk.Label(input_frame, text="Сумма:").grid(row=1, column=0, sticky="e", padx=5)
        self.amount_entry = ttk.Entry(input_frame)
        self.amount_entry.grid(row=1, column=1, columnspan=3, sticky="ew", padx=5)

        # Кнопка конвертации
        self.convert_btn = ttk.Button(input_frame, text="Конвертировать", command=self.start_conversion)
        self.convert_btn.grid(row=2, column=0, columnspan=4, pady=10)

        # --- Таблица истории ---
        history_frame = ttk.Frame(self.root)
        history_frame.pack(pady=(0, 10), padx=10, fill="both", expand=True)

        columns = ("date_time", "from_cur", "to_cur", "amount", "result")
        self.tree = ttk.Treeview(history_frame, columns=columns, show="headings")
        
        self.tree.heading("date_time", text="Время")
        self.tree.heading("from_cur", text="Из")
        self.tree.heading("to_cur", text="В")
        self.tree.heading("amount", text="Сумма")
        self.tree.heading("result", text="Результат")

        self.tree.column("date_time", width=150)
        self.tree.column("from_cur", width=70)
        self.tree.column("to_cur", width=70)
        self.tree.column("amount", width=80)
        self.tree.column("result", width=80)
        
        self.tree.pack(fill="both", expand=True)
        
    def fetch_rates(self):
        """Получает актуальные курсы валют с API."""
        try:
            response = requests.get(API_URL)
            response.raise_for_status()
            data = response.json()
            
            if data.get('result') == 'success':
                self.rates = data['rates']
                # Обновляем список валют (на случай изменений в API)
                self.currencies = sorted(list(self.rates.keys()))
                
                # Обновляем виджеты в главном потоке Tkinter
                self.root.after(0, self.update_currency_lists)
            else:
                self.root.after(0, lambda: messagebox.showerror("Ошибка API", "Не удалось получить данные о курсах."))
                
            # Загружаем историю в таблицу после получения курсов (если они есть)
            if self.history:
                self.root.after(0, self.load_history_to_table)
                
            # Разблокируем кнопку после загрузки данных (если она была заблокирована)
            self.root.after(0, lambda: self.convert_btn.config(state="normal"))
                
            
        except requests.RequestException as e:
            self.root.after(0, lambda: messagebox.showerror("Ошибка сети", f"Проверьте подключение к интернету.\n{str(e)}"))
            self.root.after(0, lambda: self.convert_btn.config(state="disabled"))

    def update_currency_lists(self):
        """Обновляет выпадающие списки валют."""
        self.from_combo['values'] = self.currencies
        self.to_combo['values'] = self.currencies

    def is_valid_amount(self):
        """Проверяет, является ли введенная сумма положительным числом."""
        value = self.amount_entry.get()
        try:
            amount = float(value)
            return amount > 0
        except ValueError:
            return False

    def start_conversion(self):
        """Запускает процесс конвертации с проверкой ввода."""
        
        if not self.is_valid_amount():
            messagebox.showwarning("Ошибка ввода", "Пожалуйста, введите положительное число.")
            return

         # Блокируем кнопку во время вычислений и запроса к API/файлу
         self.convert_btn.config(state="disabled") 
         
         # Запускаем вычисления в отдельном потоке, чтобы не "зависал" интерфейс
         threading.Thread(target=self.perform_conversion).start()
         
    def perform_conversion(self):
       """Выполняет расчет конвертации и сохраняет результат."""
       
       from_cur = self.from_var.get()
       to_cur = self.to_var.get()
       amount = float(self.amount_entry.get())
       
       # Расчет курса (API возвращает курсы относительно USD)
       rate_from_usd = 1.0 if from_cur == 'USD' else 1 / self.rates[from_cur]
       rate_to_usd   = 1.0 if to_cur == 'USD' else 1 / self.rates[to_cur]
       
       exchange_rate = rate_to_usd / rate_from_usd
       result = round(amount * exchange_rate, 2)
       
       entry = {
           "date_time": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
           "from": from_cur,
           "to": to_cur,
           "amount": amount,
           "result": result,
           "rate": exchange_rate
       }
       
       # Добавляем в историю и сохраняем в файл
       self.history.append(entry)
       self.save_history()
       
       # Обновляем таблицу в главном потоке Tkinter (это безопасно)
       self.root.after(0, lambda: self.update_history_table(entry))
       
       # Разблокируем кнопку после завершения операции
       self.root.after(0, lambda: self.convert_btn.config(state="normal"))
       
    def update_history_table(self, entry):
       """Добавляет новую строку в таблицу истории."""
       self.tree.insert("", tk.END, values=(
           entry["date_time"],
           entry["from"],
           entry["to"],
           entry["amount"],
           entry["result"]
       ))
       # Прокручиваем таблицу вниз к последней записи
       self.tree.yview_moveto(1.0)
       
    def load_history(self):
       """Загружает историю из файла JSON при запуске программы."""
       try:
           with open(HISTORY_FILE, 'r', encoding='utf-8') as f:
               return json.load(f)
       except (FileNotFoundError, json.JSONDecodeError):
           return []
       
    def load_history_to_table(self):
       """Загружает существующую историю в таблицу при старте."""
       for entry in reversed(self.history): # Показываем последние операции сверху
           self.update_history_table(entry)
           
    def save_history(self):
       """Сохраняет историю в файл JSON."""
       with open(HISTORY_FILE, 'w', encoding='utf-8') as f:
           json.dump(self.history, f, ensure_ascii=False, indent=4)


if __name__ == "__main__":
    root = tk.Tk()
    app = CurrencyConverterApp(root)
    root.mainloop()
Файл history.json
Этот файл должен находиться в той же папке.
Оставьте его пустым. Программа создаст его сама при первом сохранении истории.

[]
Инструкция по запуску и использованию Git
Установка зависимостей:
Откройте терминал/командную строку в папке проекта и введите:
pip install requests
Запуск приложения:
Введите команду:
python main.py
Использование Git:
Чтобы отслеживать изменения в коде с помощью Git:
Инициализируйте репозиторий в папке проекта:
 git init
Добавьте файлы в отслеживание и сделайте первый коммит:
git add .
git commit -m "Initial commit of Currency Converter app"
Создайте новый репозиторий на GitHub/GitLab и подключите его:
git remote add origin <ссылка_на_ваш_репозиторий>
git push -u origin master # или main (зависит от настроек сервиса)
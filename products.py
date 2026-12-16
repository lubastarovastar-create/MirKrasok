import tkinter as tk
from tkinter import ttk, messagebox
from pathlib import Path
from database import get_connection
from style import *

PROJECT_DIR = Path(__file__).resolve().parent
IMAGE_DIR = PROJECT_DIR / "resources" / "operational" / "Images"

class ProductsWindow:
    def __init__(self, parent, user):
        self.user = user
        self.win = tk.Toplevel(parent)
        self.win.title("Каталог товаров")
        self.win.geometry("1080x620")
        configure_window(self.win)

        toolbar = tk.Frame(self.win, bg=WHITE)
        toolbar.pack(fill="x", padx=10, pady=8)
        tk.Label(toolbar, text="Поиск:").pack(side="left")
        self.search = tk.Entry(toolbar, width=28)
        self.search.pack(side="left", padx=5)
        self.search.bind("<Return>", lambda _e: self.load())
        tk.Button(toolbar, text="Найти", command=self.load).pack(side="left")
        tk.Button(toolbar, text="Сброс", command=self.reset).pack(side="left", padx=5)
        tk.Label(toolbar, text="Категория:").pack(side="left", padx=(15, 4))
        self.category = ttk.Combobox(toolbar, state="readonly", width=25)
        self.category.pack(side="left")
        self.category.bind("<<ComboboxSelected>>", lambda _e: self.load())

        cols = ("id", "category", "name", "production", "variant", "qty", "price", "image")
        self.tree = ttk.Treeview(self.win, columns=cols, show="headings")
        labels = {"id":"ID позиции", "category":"Категория", "name":"Наименование",
                  "production":"Производство", "variant":"Вариант упаковки",
                  "qty":"Остаток", "price":"Цена, ₽", "image":"Файл изображения"}
        widths = {"id":70, "category":150, "name":190, "production":125,
                  "variant":125, "qty":75, "price":90, "image":210}
        for col in cols:
            self.tree.heading(col, text=labels[col])
            self.tree.column(col, width=widths[col], anchor="center")
        style = ttk.Style()
        style.configure("Treeview", font=(FONT, 10), rowheight=27, background=WHITE, fieldbackground=WHITE, foreground=BLACK)
        style.configure("Treeview.Heading", font=(FONT, 10, "bold"))
        self.tree.pack(fill="both", expand=True, padx=10, pady=8)
        self.tree.bind("<Double-1>", self.show_image)

        footer = tk.Frame(self.win, bg=WHITE)
        footer.pack(fill="x", padx=10, pady=8)
        tk.Button(footer, text="Просмотреть изображение", command=self.show_image).pack(side="left")
        if user["role"] in ("Администратор", "Менеджер"):
            tk.Button(footer, text="Добавить модель/позицию", command=self.add).pack(side="left", padx=5)
            tk.Button(footer, text="Редактировать остаток и цену", command=self.edit).pack(side="left", padx=5)
        tk.Label(footer, text="Двойной щелчок по строке — просмотр фото. Остатки 0/2/3/4 подсвечиваются.",
                 fg="#555").pack(side="right")
        self.load()

    def reset(self):
        self.search.delete(0, "end")
        self.category.set("")
        self.load()

    def load(self):
        for item in self.tree.get_children():
            self.tree.delete(item)
        with get_connection() as c:
            cats = [r[0] for r in c.execute("SELECT DISTINCT category FROM models ORDER BY category")]
            self.category["values"] = [""] + cats
            sql = """SELECT s.id,m.category,m.product_name,m.production,v.variant_name,
                     s.available_quantity,s.variant_price,m.image_path
                     FROM stock_items s JOIN models m ON m.id=s.model_id
                     JOIN variants v ON v.id=s.variant_id
                     WHERE (m.product_name LIKE ? OR m.production LIKE ? OR m.category LIKE ?)"""
            args = [f"%{self.search.get().strip()}%"] * 3
            if self.category.get():
                sql += " AND m.category=?"
                args.append(self.category.get())
            sql += " ORDER BY m.category,m.product_name,v.variant_name"
            rows = c.execute(sql, args).fetchall()
        for r in rows:
            display = list(r)
            display[6] = money(display[6])
            item = self.tree.insert("", "end", values=tuple(display))
            if r["available_quantity"] == 0:
                self.tree.item(item, tags=("zero",))
            elif r["available_quantity"] <= 4:
                self.tree.item(item, tags=("low",))
        self.tree.tag_configure("zero", background="#FFD8D8")
        self.tree.tag_configure("low", background="#FFF0C2")

    def show_image(self, _event=None):
        selection = self.tree.selection()
        if not selection:
            messagebox.showinfo("Просмотр изображения", "Сначала выберите товар.", parent=self.win)
            return
        values = self.tree.item(selection[0])["values"]
        product_name, production, variant, image_path = values[2], values[3], values[4], values[7]
        window = tk.Toplevel(self.win)
        window.title(f"Изображение — {product_name}")
        window.geometry("640x560")
        window.minsize(420, 400)
        tk.Label(window, text=f"{product_name}\nПроизводство: {production}\nУпаковка: {variant}",
                 font=("Arial", 11, "bold"), justify="center").pack(pady=10)
        image_label = tk.Label(window, text="Загрузка изображения…", width=50, height=20, bg=WHITE, fg=BLACK, font=(FONT, 11))
        image_label.pack(fill="both", expand=True, padx=12, pady=8)

        if not image_path:
            image_label.config(text="Для этого товара изображение не указано.", fg="#777")
            return
        # Resolve stored relative paths from the project directory.
        path = Path(str(image_path))
        if not path.is_absolute():
            path = PROJECT_DIR / path
        if not path.exists():
            # Some source rows contain only the image filename.
            candidate = IMAGE_DIR / path.name
            if candidate.exists():
                path = candidate
            else:
                image_label.config(text=f"Файл изображения не найден:\n{path}", fg="#A33")
                return

        try:
            suffix = path.suffix.lower()
            if suffix == ".png":
                photo = tk.PhotoImage(file=str(path))
                # Downscale large PNGs using Tk's integer subsampling.
                factor = max(1, (max(photo.width(), photo.height()) + 500 - 1) // 500)
                if factor > 1:
                    photo = photo.subsample(factor, factor)
                image_label.config(image=photo, text="")
                image_label.image = photo  # keep reference alive
            elif suffix == ".svg":
                try:
                    import cairosvg
                    from io import BytesIO
                    png_data = cairosvg.svg2png(url=str(path), output_width=500, output_height=500)
                    photo = tk.PhotoImage(data=png_data)
                    image_label.config(image=photo, text="")
                    image_label.image = photo
                except ImportError:
                    image_label.config(text="Изображение SVG.\nДля просмотра установите cairosvg:\n\npython -m pip install cairosvg",
                                       fg="#777")
            else:
                image_label.config(text=f"Формат {suffix or 'неизвестен'} не поддерживается.", fg="#777")
        except Exception as exc:
            image_label.config(text=f"Не удалось открыть изображение:\n{exc}", fg="#A33")

    def add(self):
        w = tk.Toplevel(self.win)
        w.title("Добавить модель и позицию")
        w.geometry("420x500")
        specs = [("Категория","category"),("Подкатегория","subcategory"),
                 ("Наименование товара","name"),("Производство","production"),
                 ("Описание","description"),("Состав","composition"),
                 ("Изображение (имя файла)","image"),("Вариант упаковки","variant"),
                 ("Количество","qty"),("Цена варианта","price")]
        entries = {}
        for label, key in specs:
            tk.Label(w, text=label).pack(anchor="w", padx=12, pady=(5,0))
            e = tk.Entry(w)
            e.pack(fill="x", padx=12)
            entries[key] = e

        def save():
            v = {k:e.get().strip() for k,e in entries.items()}
            if not all(v[k] for k in ("category","name","production","variant","qty","price")):
                messagebox.showerror("Проверка","Заполните обязательные поля.",parent=w)
                return
            try:
                q = int(v["qty"]); p = float(v["price"].replace(",", "."))
                assert q >= 0 and p >= 0
            except Exception:
                messagebox.showerror("Проверка","Количество/цена должны быть неотрицательными числами.",parent=w)
                return
            image_path = ("resources/operational/Images/" + v["image"]) if v["image"] else ""
            with get_connection() as c:
                c.execute("""INSERT OR IGNORE INTO models(category,subcategory,image_path,product_name,
                         production,description,composition,base_price) VALUES(?,?,?,?,?,?,?,?)""",
                          (v["category"],v["subcategory"],image_path,v["name"],v["production"],
                           v["description"],v["composition"],p))
                model = c.execute("SELECT id FROM models WHERE product_name=? AND production=?",
                                  (v["name"],v["production"])).fetchone()
                c.execute("INSERT OR IGNORE INTO variants(variant_name) VALUES(?)",(v["variant"],))
                variant = c.execute("SELECT id FROM variants WHERE variant_name=?",(v["variant"],)).fetchone()
                c.execute("""INSERT INTO stock_items(model_id,variant_id,available_quantity,variant_price)
                         VALUES(?,?,?,?) ON CONFLICT(model_id,variant_id) DO UPDATE SET
                         available_quantity=excluded.available_quantity,variant_price=excluded.variant_price""",
                          (model["id"],variant["id"],q,p))
            w.destroy()
            self.load()
        tk.Button(w,text="Сохранить",bg="#287A4B",fg="white",command=save).pack(pady=12)

    def edit(self):
        selection = self.tree.selection()
        if not selection:
            messagebox.showwarning("Выбор","Выберите позицию.")
            return
        r = self.tree.item(selection[0])["values"]
        w = tk.Toplevel(self.win)
        w.title("Редактирование позиции")
        w.geometry("310x210")
        tk.Label(w,text=f"{r[2]} / {r[4]}").pack(pady=8)
        tk.Label(w,text="Доступное количество").pack()
        qty = tk.Entry(w); qty.insert(0,str(r[5])); qty.pack()
        tk.Label(w,text="Цена варианта").pack()
        price = tk.Entry(w); price.insert(0,str(r[6])); price.pack()
        def save():
            try:
                q = int(qty.get()); p = float(price.get().replace(" ₽","").replace(",", "."))
                assert q >= 0 and p >= 0
            except Exception:
                messagebox.showerror("Ошибка","Введите корректные неотрицательные значения.",parent=w)
                return
            with get_connection() as c:
                c.execute("UPDATE stock_items SET available_quantity=?,variant_price=? WHERE id=?",
                          (q,p,r[0]))
            w.destroy()
            self.load()
        tk.Button(w,text="Сохранить",command=save).pack(pady=10)

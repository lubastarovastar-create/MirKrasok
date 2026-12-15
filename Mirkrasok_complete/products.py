import tkinter as tk
from tkinter import ttk,messagebox
from database import get_connection

class ProductsWindow:
    def __init__(self,parent,user):
        self.user=user; self.win=tk.Toplevel(parent); self.win.title('Каталог товаров'); self.win.geometry('1080x590')
        toolbar=tk.Frame(self.win); toolbar.pack(fill='x',padx=10,pady=8)
        tk.Label(toolbar,text='Поиск:').pack(side='left')
        self.search=tk.Entry(toolbar,width=28); self.search.pack(side='left',padx=5); self.search.bind('<Return>',lambda _e:self.load())
        tk.Button(toolbar,text='Найти',command=self.load).pack(side='left')
        tk.Button(toolbar,text='Сброс',command=self.reset).pack(side='left',padx=5)
        tk.Label(toolbar,text='Категория:').pack(side='left',padx=(15,4))
        self.category=ttk.Combobox(toolbar,state='readonly',width=25); self.category.pack(side='left'); self.category.bind('<<ComboboxSelected>>',lambda _e:self.load())
        cols=('id','category','name','production','variant','qty','price','image')
        self.tree=ttk.Treeview(self.win,columns=cols,show='headings')
        labels={'id':'ID позиции','category':'Категория','name':'Наименование','production':'Производство','variant':'Вариант упаковки','qty':'Остаток','price':'Цена, ₽','image':'Файл изображения'}
        widths={'id':70,'category':160,'name':190,'production':130,'variant':120,'qty':75,'price':90,'image':190}
        for col in cols:self.tree.heading(col,text=labels[col]);self.tree.column(col,width=widths[col],anchor='center')
        self.tree.pack(fill='both',expand=True,padx=10,pady=8)
        footer=tk.Frame(self.win);footer.pack(fill='x',padx=10,pady=8)
        if user['role'] in ('Администратор','Менеджер'):
            tk.Button(footer,text='Добавить модель/позицию',command=self.add).pack(side='left')
            tk.Button(footer,text='Редактировать остаток и цену',command=self.edit).pack(side='left',padx=5)
        tk.Label(footer,text='Остатки 0/2/3/4 подсвечиваются в таблице.',fg='#555').pack(side='right')
        self.load()
    def reset(self): self.search.delete(0,'end'); self.category.set(''); self.load()
    def load(self):
        for item in self.tree.get_children():self.tree.delete(item)
        with get_connection() as c:
            cats=[r[0] for r in c.execute('SELECT DISTINCT category FROM models ORDER BY category')]
            self.category['values']=['']+cats
            sql='''SELECT s.id,m.category,m.product_name,m.production,v.variant_name,s.available_quantity,s.variant_price,m.image_path
                   FROM stock_items s JOIN models m ON m.id=s.model_id JOIN variants v ON v.id=s.variant_id
                   WHERE (m.product_name LIKE ? OR m.production LIKE ? OR m.category LIKE ?)'''
            args=[f'%{self.search.get().strip()}%']*3
            if self.category.get():sql+=' AND m.category=?';args.append(self.category.get())
            sql+=' ORDER BY m.category,m.product_name,v.variant_name'
            rows=c.execute(sql,args).fetchall()
        for r in rows:
            item=self.tree.insert('','end',values=tuple(r))
            if r['available_quantity']==0:self.tree.item(item,tags=('zero',))
            elif r['available_quantity']<=4:self.tree.item(item,tags=('low',))
        self.tree.tag_configure('zero',background='#FFD8D8');self.tree.tag_configure('low',background='#FFF0C2')
    def add(self):
        w=tk.Toplevel(self.win);w.title('Добавить модель и позицию');w.geometry('420x500')
        specs=[('Категория','category'),('Подкатегория','subcategory'),('Наименование товара','name'),('Производство','production'),('Описание','description'),('Состав','composition'),('Изображение (имя файла)','image'),('Вариант упаковки','variant'),('Количество','qty'),('Цена варианта','price')]
        entries={}
        for label,key in specs:
            tk.Label(w,text=label).pack(anchor='w',padx=12,pady=(5,0));e=tk.Entry(w);e.pack(fill='x',padx=12);entries[key]=e
        def save():
            v={k:e.get().strip() for k,e in entries.items()}
            if not all(v[k] for k in ('category','name','production','variant','qty','price')):messagebox.showerror('Проверка','Заполните обязательные поля.',parent=w);return
            try:q=int(v['qty']);p=float(v['price'].replace(',','.'));assert q>=0 and p>=0
            except:messagebox.showerror('Проверка','Количество/цена должны быть неотрицательными числами.',parent=w);return
            image_path=('resources/operational/Images/'+v['image']) if v['image'] else ''
            with get_connection() as c:
                c.execute('INSERT OR IGNORE INTO models(category,subcategory,image_path,product_name,production,description,composition,base_price) VALUES(?,?,?,?,?,?,?,?)',(v['category'],v['subcategory'],image_path,v['name'],v['production'],v['description'],v['composition'],p))
                model=c.execute('SELECT id FROM models WHERE product_name=? AND production=?',(v['name'],v['production'])).fetchone()
                c.execute('INSERT OR IGNORE INTO variants(variant_name) VALUES(?)',(v['variant'],));variant=c.execute('SELECT id FROM variants WHERE variant_name=?',(v['variant'],)).fetchone()
                c.execute('INSERT INTO stock_items(model_id,variant_id,available_quantity,variant_price) VALUES(?,?,?,?) ON CONFLICT(model_id,variant_id) DO UPDATE SET available_quantity=excluded.available_quantity,variant_price=excluded.variant_price',(model['id'],variant['id'],q,p))
            w.destroy();self.load()
        tk.Button(w,text='Сохранить',bg='#287A4B',fg='white',command=save).pack(pady=12)
    def edit(self):
        sel=self.tree.selection()
        if not sel:messagebox.showwarning('Выбор','Выберите позицию.');return
        r=self.tree.item(sel[0])['values'];w=tk.Toplevel(self.win);w.title('Редактирование позиции');w.geometry('310x210')
        tk.Label(w,text=f'{r[2]} / {r[4]}').pack(pady=8);tk.Label(w,text='Доступное количество').pack();qty=tk.Entry(w);qty.insert(0,str(r[5]));qty.pack()
        tk.Label(w,text='Цена варианта').pack();price=tk.Entry(w);price.insert(0,str(r[6]));price.pack()
        def save():
            try:q=int(qty.get());p=float(price.get().replace(',','.'));assert q>=0 and p>=0
            except:messagebox.showerror('Ошибка','Введите корректные неотрицательные значения.',parent=w);return
            with get_connection() as c:c.execute('UPDATE stock_items SET available_quantity=?,variant_price=? WHERE id=?',(q,p,r[0]))
            w.destroy();self.load()
        tk.Button(w,text='Сохранить',command=save).pack(pady=10)

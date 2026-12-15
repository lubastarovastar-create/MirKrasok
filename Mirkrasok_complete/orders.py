import tkinter as tk
from tkinter import ttk,messagebox
from datetime import datetime
from database import get_connection

class OrdersWindow:
    def __init__(self,parent,user):
        self.user=user;self.win=tk.Toplevel(parent);self.win.title('Заказы');self.win.geometry('900x520')
        bar=tk.Frame(self.win);bar.pack(fill='x',padx=10,pady=8)
        tk.Button(bar,text='Обновить',command=self.load).pack(side='left')
        tk.Button(bar,text='Состав заказа',command=self.details).pack(side='left',padx=5)
        tk.Button(bar,text='Новый заказ',command=self.create).pack(side='left',padx=5)
        if user['role'] in ('Администратор','Менеджер'):tk.Button(bar,text='Отменить заказ',command=self.cancel).pack(side='left',padx=5)
        cols=('id','client','date','total','status');self.tree=ttk.Treeview(self.win,columns=cols,show='headings')
        heads={'id':'№','client':'Клиент','date':'Дата заказа','total':'Сумма, ₽','status':'Статус'};widths={'id':70,'client':260,'date':170,'total':130,'status':170}
        for col in cols:self.tree.heading(col,text=heads[col]);self.tree.column(col,width=widths[col],anchor='center')
        self.tree.pack(fill='both',expand=True,padx=10,pady=8);self.load()
    def load(self):
        for x in self.tree.get_children():self.tree.delete(x)
        with get_connection() as c:
            if self.user['role']=='Клиент':rows=c.execute('SELECT o.id,u.full_name,o.order_date,o.total,o.status FROM orders o JOIN users u ON u.id=o.user_id WHERE o.user_id=? ORDER BY o.id DESC',(self.user['id'],)).fetchall()
            else:rows=c.execute('SELECT o.id,u.full_name,o.order_date,o.total,o.status FROM orders o JOIN users u ON u.id=o.user_id ORDER BY o.id DESC').fetchall()
        for r in rows:self.tree.insert('','end',values=tuple(r))
    def selected_id(self):
        s=self.tree.selection()
        if not s:messagebox.showwarning('Выбор','Выберите заказ.');return None
        return self.tree.item(s[0])['values'][0]
    def details(self):
        oid=self.selected_id()
        if oid is None:return
        w=tk.Toplevel(self.win);w.title(f'Состав заказа №{oid}');w.geometry('750x350')
        cols=('name','maker','variant','qty','price','sum');t=ttk.Treeview(w,columns=cols,show='headings')
        labels={'name':'Товар','maker':'Производство','variant':'Упаковка','qty':'Кол-во','price':'Цена за единицу','sum':'Сумма'}
        for col in cols:t.heading(col,text=labels[col]);t.column(col,width=120)
        t.pack(fill='both',expand=True,padx=10,pady=10)
        with get_connection() as c:rows=c.execute('''SELECT m.product_name,m.production,v.variant_name,oi.quantity,oi.unit_price,oi.quantity*oi.unit_price
          FROM order_items oi JOIN stock_items s ON s.id=oi.stock_item_id JOIN models m ON m.id=s.model_id JOIN variants v ON v.id=s.variant_id WHERE oi.order_id=?''',(oid,)).fetchall()
        for r in rows:t.insert('','end',values=tuple(r))
    def create(self):
        w=tk.Toplevel(self.win);w.title('Оформление заказа');w.geometry('480x370')
        with get_connection() as c:
            clients=c.execute("SELECT id,login,full_name FROM users WHERE role IN ('Клиент','Авторизованный пользователь') ORDER BY login").fetchall()
            stocks=c.execute('''SELECT s.id,m.product_name,m.production,v.variant_name,s.available_quantity,s.variant_price FROM stock_items s JOIN models m ON m.id=s.model_id JOIN variants v ON v.id=s.variant_id WHERE s.available_quantity>0 ORDER BY m.product_name,v.variant_name''').fetchall()
        if not stocks:messagebox.showwarning('Каталог','Нет позиций с положительным остатком.',parent=w);w.destroy();return
        tk.Label(w,text='Клиент').pack(pady=(12,0))
        if self.user['role']=='Клиент':
            client_id=self.user['id'];tk.Label(w,text=f'{self.user["full_name"]}').pack(pady=5)
        else:
            cb=ttk.Combobox(w,state='readonly',width=52,values=[f'{r["id"]} | {r["login"]} | {r["full_name"]}' for r in clients]);cb.pack(pady=5)
            if clients:cb.current(0)
        tk.Label(w,text='Товар / упаковка / остаток / цена').pack(pady=(8,0))
        itemcb=ttk.Combobox(w,state='readonly',width=60,values=[f'{r["id"]} | {r["product_name"]} | {r["variant_name"]} | остаток {r["available_quantity"]} | {r["variant_price"]:.2f} ₽' for r in stocks]);itemcb.pack(pady=5);itemcb.current(0)
        tk.Label(w,text='Количество упаковок').pack();qty=tk.Entry(w);qty.insert(0,'1');qty.pack(pady=5)
        def submit():
            try:q=int(qty.get());assert q>0
            except:messagebox.showerror('Количество','Введите целое число больше нуля.',parent=w);return
            stock=stocks[itemcb.current()]
            if q>stock['available_quantity']:messagebox.showerror('Остаток',f'Доступно: {stock["available_quantity"]}.',parent=w);return
            if self.user['role']=='Клиент':uid=client_id
            else:
                if not clients or cb.current()<0:messagebox.showerror('Клиент','Выберите клиента.',parent=w);return
                uid=clients[cb.current()]['id']
            total=q*stock['variant_price'];date=datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            with get_connection() as c:
                cur=c.execute("INSERT INTO orders(user_id,order_date,total,status) VALUES(?,?,?,'Оформлен')",(uid,date,total));oid=cur.lastrowid
                c.execute('INSERT INTO order_items(order_id,stock_item_id,quantity,unit_price) VALUES(?,?,?,?)',(oid,stock['id'],q,stock['variant_price']))
                c.execute('UPDATE stock_items SET available_quantity=available_quantity-? WHERE id=?',(q,stock['id']))
            w.destroy();self.load();messagebox.showinfo('Заказ',f'Заказ №{oid} оформлен. Сумма: {total:.2f} ₽')
        tk.Button(w,text='Оформить заказ',bg='#287A4B',fg='white',command=submit).pack(pady=15)
    def cancel(self):
        oid=self.selected_id()
        if oid is None:return
        with get_connection() as c:order=c.execute('SELECT status,external_order_no FROM orders WHERE id=?',(oid,)).fetchone()
        if not order or order['external_order_no'] is not None or order['status']!='Оформлен':
            messagebox.showwarning('Отмена','Импортированный/уже обработанный заказ нельзя отменить через эту операцию.');return
        if not messagebox.askyesno('Подтверждение','Отменить заказ и вернуть товары на остаток?'):return
        with get_connection() as c:
            rows=c.execute('SELECT stock_item_id,quantity FROM order_items WHERE order_id=?',(oid,)).fetchall()
            for r in rows:c.execute('UPDATE stock_items SET available_quantity=available_quantity+? WHERE id=?',(r['quantity'],r['stock_item_id']))
            c.execute("UPDATE orders SET status='Отменён' WHERE id=?",(oid,))
        self.load()

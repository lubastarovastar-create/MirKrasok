import tkinter as tk
from tkinter import ttk,messagebox
from database import get_connection

class UsersWindow:
    def __init__(self,parent,user):
        self.win=tk.Toplevel(parent);self.win.title('Пользователи');self.win.geometry('760x480')
        bar=tk.Frame(self.win);bar.pack(fill='x',padx=10,pady=8)
        tk.Button(bar,text='Добавить пользователя',command=self.add).pack(side='left')
        tk.Button(bar,text='Изменить',command=self.edit).pack(side='left',padx=5)
        tk.Button(bar,text='Удалить',command=self.delete).pack(side='left',padx=5)
        cols=('id','login','full_name','role');self.tree=ttk.Treeview(self.win,columns=cols,show='headings')
        heads={'id':'ID','login':'Логин','full_name':'ФИО','role':'Роль'};widths={'id':60,'login':150,'full_name':330,'role':180}
        for col in cols:self.tree.heading(col,text=heads[col]);self.tree.column(col,width=widths[col])
        self.tree.pack(fill='both',expand=True,padx=10,pady=8);self.load()
    def load(self):
        for i in self.tree.get_children():self.tree.delete(i)
        with get_connection() as c:rows=c.execute('SELECT id,login,full_name,role FROM users ORDER BY id').fetchall()
        for r in rows:self.tree.insert('','end',values=tuple(r))
    def form(self,title,row=None):
        w=tk.Toplevel(self.win);w.title(title);w.geometry('350x270')
        tk.Label(w,text='Логин').pack(pady=(12,0));login=tk.Entry(w);login.pack()
        tk.Label(w,text='ФИО').pack(pady=(10,0));name=tk.Entry(w);name.pack()
        tk.Label(w,text='Роль').pack(pady=(10,0));role=ttk.Combobox(w,state='readonly',values=['Администратор','Менеджер','Клиент']);role.pack()
        if row:login.insert(0,row[1]);name.insert(0,row[2]);role.set(row[3])
        else:role.set('Клиент')
        def save():
            l=login.get().strip();n=name.get().strip();r=role.get()
            if not l or not n or not r:messagebox.showerror('Проверка','Заполните все поля.',parent=w);return
            try:
                with get_connection() as c:
                    if row:c.execute('UPDATE users SET login=?,full_name=?,role=? WHERE id=?',(l,n,r,row[0]))
                    else:c.execute('INSERT INTO users(login,full_name,role) VALUES(?,?,?)',(l,n,r))
            except Exception as e:messagebox.showerror('Ошибка базы данных',str(e),parent=w);return
            w.destroy();self.load()
        tk.Button(w,text='Сохранить',command=save).pack(pady=15)
    def add(self):self.form('Новый пользователь')
    def edit(self):
        s=self.tree.selection()
        if not s:messagebox.showwarning('Выбор','Выберите пользователя.');return
        self.form('Изменение пользователя',self.tree.item(s[0])['values'])
    def delete(self):
        s=self.tree.selection()
        if not s:messagebox.showwarning('Выбор','Выберите пользователя.');return
        row=self.tree.item(s[0])['values']
        if row[1]=='admin':messagebox.showwarning('Запрет','Нельзя удалять учетную запись admin.');return
        if not messagebox.askyesno('Удаление',f'Удалить пользователя {row[1]}?'):return
        try:
            with get_connection() as c:c.execute('DELETE FROM users WHERE id=?',(row[0],))
        except Exception as e:messagebox.showerror('Удаление невозможно',f'Возможно, у пользователя есть заказы.\n{e}');return
        self.load()

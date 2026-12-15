import tkinter as tk
from tkinter import messagebox
from database import get_connection

class AuthWindow:
    def __init__(self,root,callback):
        self.root=root; self.callback=callback
        self.win=tk.Toplevel(root); self.win.title('Вход — Мир красок'); self.win.geometry('390x270'); self.win.resizable(False,False)
        self.win.protocol('WM_DELETE_WINDOW',root.destroy)
        tk.Label(self.win,text='МИР КРАСОК',font=('Arial',21,'bold'),fg='#263238').pack(pady=(22,8))
        tk.Label(self.win,text='Введите логин (пароль не предусмотрен ресурсами):').pack()
        self.entry=tk.Entry(self.win,font=('Arial',13),width=28); self.entry.pack(pady=12)
        tk.Button(self.win,text='Войти',width=16,bg='#287A4B',fg='white',command=self.login).pack(pady=8)
        tk.Label(self.win,text='Примеры: admin, manager1, client01',fg='#666').pack(pady=4)
        self.entry.bind('<Return>',lambda _e:self.login()); self.entry.focus_set()
    def login(self):
        login=self.entry.get().strip()
        with get_connection() as c: row=c.execute('SELECT id,login,full_name,role FROM users WHERE login=?',(login,)).fetchone()
        if not row: messagebox.showerror('Вход','Неизвестный логин.',parent=self.win); return
        self.win.destroy(); self.callback(dict(row))

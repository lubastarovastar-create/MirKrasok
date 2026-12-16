import tkinter as tk
from tkinter import messagebox
from database import get_connection
from style import *

class AuthWindow:
    def __init__(self,root,callback):
        self.root=root; self.callback=callback
        self.win=tk.Toplevel(root); self.win.title("Вход — Мир красок"); self.win.geometry("430x300"); self.win.resizable(False,False); configure_window(self.win)
        self.win.protocol("WM_DELETE_WINDOW",root.destroy)
        tk.Label(self.win,text="Вход в учётную запись",font=(FONT,17,"bold"),bg=WHITE,fg=BLACK).pack(pady=(22,14))
        tk.Label(self.win,text="Введите логин:",font=(FONT,11),bg=WHITE,fg=BLACK).pack()
        self.entry=tk.Entry(self.win,font=(FONT,13),width=28); self.entry.pack(pady=12)
        b=tk.Button(self.win,text="Войти",width=16,command=self.login); style_button(b,True); b.pack(pady=8)
        tk.Label(self.win,text="Примеры: admin, manager1, client01",font=(FONT,10),bg=WHITE,fg=BLACK).pack(pady=4)
        self.entry.bind("<Return>",lambda _e:self.login()); self.entry.focus_set()
    def login(self):
        login=self.entry.get().strip()
        with get_connection() as c: row=c.execute("SELECT id,login,full_name,role FROM users WHERE login=?",(login,)).fetchone()
        if not row:
            messagebox.showerror("Ошибка входа","Такой логин не найден. Проверьте ввод и попробуйте ещё раз.",parent=self.win); return
        self.win.destroy(); self.callback(dict(row))

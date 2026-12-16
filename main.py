import tkinter as tk
from tkinter import messagebox
from database import init_db,get_connection
from import_data import import_operational,import_analytics
from auth import AuthWindow
from products import ProductsWindow
from orders import OrdersWindow
from users import UsersWindow
from analytics import AnalyticsWindow
from style import *

class PaintShopApp:
    def __init__(self,root):
        self.root=root; self.user=None
        root.title("Мир красок"); root.geometry("940x650"); configure_window(root); root.withdraw()
        init_db()
        try:
            with get_connection() as c:
                op=c.execute("SELECT 1 FROM import_log WHERE source='operational'").fetchone()
                an=c.execute("SELECT 1 FROM import_log WHERE source='analytics'").fetchone()
            if not op: import_operational()
            if not an: import_analytics()
        except Exception as e:
            messagebox.showerror("Ошибка импорта",f"Не удалось импортировать ресурсы.\n{e}\n\nПроверьте папку resources.",parent=root)
        AuthWindow(root,self.on_login)
    def on_login(self,user):
        self.user=user; self.root.deiconify(); self.root.title(f"Мир красок — {user['role']}: {user['login']}")
        for x in self.root.winfo_children(): x.destroy()
        head=tk.Frame(self.root,bg=PALE); head.pack(fill="x")
        logo_path=ASSETS/"Мир красок.png"
        if logo_path.exists():
            try:
                self.logo=tk.PhotoImage(file=str(logo_path))
                factor=max(1,(max(self.logo.width(),self.logo.height())+360-1)//360)
                if factor>1: self.logo=self.logo.subsample(factor,factor)
                tk.Label(head,image=self.logo,bg=PALE).pack(pady=8)
            except Exception:
                tk.Label(head,text="МИР КРАСОК",font=(FONT,24,"bold"),bg=PALE,fg=BLACK).pack(pady=18)
        else:
            tk.Label(head,text="МИР КРАСОК",font=(FONT,24,"bold"),bg=PALE,fg=BLACK).pack(pady=18)
        tk.Label(self.root,text=f"Пользователь: {user['full_name']}   |   Роль: {user['role']}",
                 font=(FONT,12),bg=WHITE,fg=BLACK).pack(pady=10)
        panel=tk.Frame(self.root,bg=WHITE); panel.pack(pady=14)
        buttons=[("Каталог товаров",lambda:ProductsWindow(self.root,user)),
                 ("Заказы",lambda:OrdersWindow(self.root,user))]
        if user["role"]=="Администратор": buttons.append(("Пользователи",lambda:UsersWindow(self.root,user)))
        buttons.append(("Аналитика сайта",lambda:AnalyticsWindow(self.root)))
        if user["role"]=="Администратор": buttons.append(("Импорт / обновление ресурсов",self.reimport))
        for i,(label,cmd) in enumerate(buttons):
            b=tk.Button(panel,text=label,width=25,height=2,command=cmd); style_button(b,primary=(i==0)); b.grid(row=i//2,column=i%2,padx=8,pady=8)
        tk.Label(self.root,text="Каталог, упаковки, складские остатки и история заказов",
                 font=(FONT,14),bg=PALE,fg=BLACK,width=65,height=4).pack(pady=22)
        b=tk.Button(self.root,text="Выход из учётной записи",command=self.logout); style_button(b); b.pack(pady=8)
    def logout(self):
        self.user=None
        for x in self.root.winfo_children(): x.destroy()
        self.root.withdraw()
        AuthWindow(self.root,self.on_login)
    def reimport(self):
        if not messagebox.askyesno("Подтверждение","Повторно импортировать оперативные данные и аналитику?\nИмпортированные записи будут заменены.",parent=self.root): return
        try:
            msg1=import_operational(force=True); msg2=import_analytics(force=True)
            messagebox.showinfo("Информация",msg1+"\n"+msg2,parent=self.root)
        except Exception as e: messagebox.showerror("Ошибка импорта",str(e),parent=self.root)
if __name__=="__main__":
    root=tk.Tk(); PaintShopApp(root); root.mainloop()

import tkinter as tk
from tkinter import messagebox
from database import init_db,get_connection
from import_data import import_operational,import_analytics
from auth import AuthWindow
from products import ProductsWindow
from orders import OrdersWindow
from users import UsersWindow
from analytics import AnalyticsWindow

class PaintShopApp:
    def __init__(self,root):
        self.root=root;self.user=None
        root.title('Мир красок');root.geometry('940x600');root.configure(bg='#F1F3F5');root.withdraw()
        init_db()
        # First-run auto import; data is repeatable and has an explicit force-import action below.
        try:
            with get_connection() as c:
                op=c.execute("SELECT 1 FROM import_log WHERE source='operational'").fetchone()
                an=c.execute("SELECT 1 FROM import_log WHERE source='analytics'").fetchone()
            if not op: import_operational()
            if not an: import_analytics()
        except Exception as e:
            messagebox.showerror('Импорт ресурсов',f'Не удалось импортировать ресурсы.\n{e}\n\nПроверьте папку resources.',parent=root)
        AuthWindow(root,self.on_login)
    def on_login(self,user):
        self.user=user;self.root.deiconify();self.root.title(f'Мир красок — {user["role"]}: {user["login"]}')
        for x in self.root.winfo_children():x.destroy()
        head=tk.Frame(self.root,bg='#263238');head.pack(fill='x')
        tk.Label(head,text='МИР КРАСОК',font=('Arial',25,'bold'),bg='#263238',fg='white').pack(pady=18)
        tk.Label(self.root,text=f'Пользователь: {user["full_name"]}   |   Роль: {user["role"]}',font=('Arial',12),bg='#F1F3F5').pack(pady=10)
        panel=tk.Frame(self.root,bg='#F1F3F5');panel.pack(pady=14)
        tk.Button(panel,text='Каталог товаров',width=20,height=2,command=lambda:ProductsWindow(self.root,user)).grid(row=0,column=0,padx=8,pady=8)
        tk.Button(panel,text='Заказы',width=20,height=2,command=lambda:OrdersWindow(self.root,user)).grid(row=0,column=1,padx=8,pady=8)
        if user['role']=='Администратор':tk.Button(panel,text='Пользователи',width=20,height=2,command=lambda:UsersWindow(self.root,user)).grid(row=0,column=2,padx=8,pady=8)
        tk.Button(panel,text='Аналитика сайта',width=20,height=2,command=lambda:AnalyticsWindow(self.root)).grid(row=1,column=0,padx=8,pady=8)
        if user['role']=='Администратор':tk.Button(panel,text='Импорт / обновление ресурсов',width=28,height=2,command=self.reimport).grid(row=1,column=1,padx=8,pady=8)
        tk.Label(self.root,text='Каталог, упаковки, складские остатки и история заказов',font=('Arial',15),bg='white',width=65,height=5).pack(pady=22)
        tk.Button(self.root,text='Выход из программы',bg='#B3261E',fg='white',command=self.root.destroy).pack(pady=8)
    def reimport(self):
        if not messagebox.askyesno('Обновить данные','Повторно импортировать оперативные данные и аналитику?\nЭто заменит импортированные записи. Остатки исходного набора не будут списаны заказами повторно.',parent=self.root):return
        try:
            msg1=import_operational(force=True);msg2=import_analytics(force=True)
            messagebox.showinfo('Импорт завершён',msg1+'\n'+msg2,parent=self.root)
        except Exception as e:messagebox.showerror('Ошибка импорта',str(e),parent=self.root)
if __name__=='__main__':
    root=tk.Tk();app=PaintShopApp(root);root.mainloop()

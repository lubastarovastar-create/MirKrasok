import tkinter as tk
from tkinter import ttk,messagebox
from database import get_connection
from import_data import import_analytics

class AnalyticsWindow:
    def __init__(self,parent):
        self.win=tk.Toplevel(parent);self.win.title('Аналитика сайта (январь–март 2026)');self.win.geometry('980x620')
        tk.Label(self.win,text='Отдельный исторический набор Приложения 4 — оперативные заказы не объединяются',fg='#555').pack(pady=8)
        bar=tk.Frame(self.win);bar.pack(fill='x',padx=10)
        tk.Button(bar,text='Пересчитать / обновить',command=self.refresh).pack(side='left')
        self.tabs=ttk.Notebook(self.win);self.tabs.pack(fill='both',expand=True,padx=10,pady=10)
        self.summary=tk.Text(self.tabs,wrap='word',font=('Arial',11));self.tabs.add(self.summary,text='Обзор')
        self.device=ttk.Treeview(self.tabs,columns=('device','visitors','buyers','conversion'),show='headings')
        for c,h,w in [('device','Устройство',180),('visitors','Уникальные посетители',220),('buyers','Покупатели completed',220),('conversion','Конверсия, %',160)]:self.device.heading(c,text=h);self.device.column(c,width=w,anchor='center')
        self.tabs.add(self.device,text='Конверсия по устройствам')
        self.categories=ttk.Treeview(self.tabs,columns=('category','qty'),show='headings');self.categories.heading('category',text='Категория');self.categories.heading('qty',text='Количество');self.categories.column('category',width=500);self.categories.column('qty',width=180,anchor='center');self.tabs.add(self.categories,text='Категории')
        self.refresh()
    def refresh(self):
        with get_connection() as c:
            orders=c.execute("SELECT order_id,user_id,session_id,order_date,discount_percent FROM analytics_orders WHERE status='completed' AND order_date>='2026-01-01' AND order_date<'2026-04-01'").fetchall()
            sessions=c.execute("SELECT * FROM analytics_sessions WHERE session_start>='2026-01-01' AND session_start<'2026-04-01'").fetchall()
            itemrows=c.execute('SELECT oi.*,o.discount_percent,o.status,m.category FROM analytics_order_items oi JOIN analytics_orders o ON o.order_id=oi.order_id JOIN analytics_models m ON m.model_id=oi.model_id WHERE o.status=\'completed\' AND o.order_date>=\'2026-01-01\' AND o.order_date<\'2026-04-01\'').fetchall()
            allorderitems=c.execute("SELECT oi.order_id,oi.quantity,oi.unit_price,o.discount_percent,o.status FROM analytics_order_items oi JOIN analytics_orders o ON o.order_id=oi.order_id WHERE o.order_date>='2026-01-01' AND o.order_date<'2026-04-01'").fetchall()
        session_by_id={s['session_id']:s for s in sessions}
        devices={}
        for s in sessions:devices.setdefault(s['device_type'],set()).add(s['user_id'])
        purchasers_by_device={}
        for o in orders:
            sess=session_by_id.get(o['session_id'])
            if sess:purchasers_by_device.setdefault(sess['device_type'],set()).add(o['user_id'])
        for x in self.device.get_children():self.device.delete(x)
        for device,vis in sorted(devices.items()):
            buyers=purchasers_by_device.get(device,set());pct=(100*len(buyers)/len(vis)) if vis else 0
            self.device.insert('','end',values=(device,len(vis),len(buyers),f'{pct:.2f}'))
        # order value after discount for outlier fence using linear-interpolated quartiles
        amounts={}
        for r in allorderitems:
            if r['status']!='completed':continue
            amounts[r['order_id']]=amounts.get(r['order_id'],0)+r['quantity']*r['unit_price']*(1-r['discount_percent']/100)
        def quantile(data,p):
            data=sorted(data)
            if not data:return 0
            pos=(len(data)-1)*p;lo=int(pos);hi=min(lo+1,len(data)-1);return data[lo]+(data[hi]-data[lo])*(pos-lo)
        vals=list(amounts.values());q1=quantile(vals,.25);q3=quantile(vals,.75);iqr=q3-q1;low=q1-1.5*iqr;high=q3+1.5*iqr
        outliers=[(oid,amt) for oid,amt in amounts.items() if amt<low or amt>high]
        # category leading by quantity across completed orders
        sums={}
        for r in itemrows:sums[r['category']]=sums.get(r['category'],0)+r['quantity']
        for x in self.categories.get_children():self.categories.delete(x)
        for category,qty in sorted(sums.items(),key=lambda x:x[1],reverse=True):self.categories.insert('','end',values=(category,qty))
        # first visit -> first completed order within 7 days inclusive
        first_sess={}
        for s in sessions:
            if s['user_id'] not in first_sess or s['session_start']<first_sess[s['user_id']]['session_start']:first_sess[s['user_id']]=s
        first_order={}
        for o in orders:
            if o['user_id'] not in first_order or o['order_date']<first_order[o['user_id']]['order_date']:first_order[o['user_id']]=o
        within=0;latencies=[]
        for uid,s in first_sess.items():
            o=first_order.get(uid)
            if o and o['order_date']>=s['session_start']:
                # datetime formats both YYYY-MM-DD HH:MM:SS
                from datetime import datetime
                delta=(datetime.fromisoformat(o['order_date'])-datetime.fromisoformat(s['session_start'])).total_seconds()/86400
                if 0<=delta<=7:within+=1;latencies.append(delta)
        avg_latency=(sum(latencies)/len(latencies)) if latencies else 0
        # February retention of January cohort by first session traffic source
        jan_cohort={uid:s for uid,s in first_sess.items() if s['session_start'][:7]=='2026-01'}
        retained={}
        for s in sessions:
            if s['session_start'][:7]=='2026-02' and s['user_id'] in jan_cohort:
                source=jan_cohort[s['user_id']]['traffic_source'];retained.setdefault(source,set()).add(s['user_id'])
        retention_lines=[]
        for source,cohort_users in sorted({s['traffic_source'] for s in jan_cohort.values()} and {src:{uid for uid,s in jan_cohort.items() if s['traffic_source']==src} for src in set(s['traffic_source'] for s in jan_cohort.values())}.items()):
            nret=len(retained.get(source,set()) & cohort_users);retention_lines.append(f'  {source}: {nret}/{len(cohort_users)} ({(100*nret/len(cohort_users)) if cohort_users else 0:.2f}%)')
        text=(f'Период: 01.01.2026–31.03.2026\n\n'
              f'Сессий в периоде: {len(sessions)}\nУникальных посетителей: {len(set(s["user_id"] for s in sessions))}\n'
              f'Завершённых заказов: {len(orders)}\nСумма completed заказов с учетом скидки: {sum(vals):,.2f} ₽\n\n'
              f'Первая покупка в пределах 7 суток от первой сессии: {within} пользователей\nСреднее время среди уложившихся в 7 суток: {avg_latency:.2f} суток\n\n'
              f'Выбросы стоимости completed заказа (Q1−1.5×IQR … Q3+1.5×IQR; линейная интерполяция):\n'
              f'Q1={q1:.2f} ₽; Q3={q3:.2f} ₽; IQR={iqr:.2f} ₽; границы [{low:.2f}; {high:.2f}] ₽\n'
              f'Выбросов: {len(outliers)}'+(' — '+', '.join(f'№{oid} ({amt:.2f} ₽)' for oid,amt in outliers) if outliers else '')+'\n\n'
              f'Удержание февраля для январской когорты по каналу первой сессии:\n'+('\n'.join(retention_lines) if retention_lines else 'Нет данных')+'\n\n'
              f'Категория-лидер по суммарному количеству: '+(f'{max(sums,key=sums.get)} ({max(sums.values())} шт.)' if sums else 'Нет данных'))
        self.summary.delete('1.0','end');self.summary.insert('1.0',text)

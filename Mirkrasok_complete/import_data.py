"""Idempotent CSV import for supplied task resources. Run from app or: python import_data.py"""
import csv
from pathlib import Path
from datetime import datetime
from database import get_connection, init_db

ROOT=Path(__file__).resolve().parent
OPS=ROOT/'resources'/'operational'
ANA=ROOT/'resources'/'analytics'

def read_csv(path):
    with open(path,'r',encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f))
def stamp(): return datetime.now().isoformat(timespec='seconds')
def logged(conn,source):
    return conn.execute('SELECT 1 FROM import_log WHERE source=?',(source,)).fetchone() is not None
def mark(conn,source,details):
    conn.execute('INSERT OR REPLACE INTO import_log(source,imported_at,details) VALUES(?,?,?)',(source,stamp(),details))
def import_operational(force=False):
    init_db()
    with get_connection() as c:
        if logged(c,'operational') and not force: return 'Оперативные данные уже импортированы.'
        if force:
            c.execute('DELETE FROM order_items'); c.execute('DELETE FROM orders'); c.execute('DELETE FROM stock_items'); c.execute('DELETE FROM variants'); c.execute('DELETE FROM models'); c.execute('DELETE FROM users'); c.execute("DELETE FROM import_log WHERE source='operational'")
        users=read_csv(OPS/'Users_import.csv')
        for r in users:
            full=' '.join(x.strip() for x in (r.get('Фамилия',''),r.get('Имя',''),r.get('Отчество','')) if x.strip())
            role=r['Роль'].strip()
            if role=='Авторизованный пользователь': role='Клиент'
            c.execute('INSERT OR REPLACE INTO users(login,full_name,role) VALUES(?,?,?)',(r['Логин'].strip(),full,role))
        products=read_csv(OPS/'Products_import.csv')
        for r in products:
            img=r.get('Изображение','').strip()
            image_path=str(Path('resources/operational/Images')/img) if img else ''
            c.execute('''INSERT OR REPLACE INTO models(category,subcategory,image_path,product_name,production,description,composition,base_price)
                        VALUES(?,?,?,?,?,?,?,?)''',(r['Категория'],r.get('Подкатегория',''),image_path,r['Наименование товара'],r['Производство'],r.get('Описание',''),r.get('Состав',''),float(r.get('Цена',0) or 0)))
        for r in read_csv(OPS/'Variants_import.csv'):
            c.execute('INSERT OR IGNORE INTO variants(variant_name) VALUES(?)',(r['Вариант исполнения'].strip(),))
        for r in read_csv(OPS/'Stock_Items_import.csv'):
            model=c.execute('SELECT id FROM models WHERE product_name=? AND production=?',(r['Наименование товара'],r['Производство'])).fetchone()
            variant=c.execute('SELECT id FROM variants WHERE variant_name=?',(r['Вариант исполнения'].strip(),)).fetchone()
            if model and variant:
                c.execute('''INSERT OR REPLACE INTO stock_items(model_id,variant_id,available_quantity,variant_price)
                             VALUES(?,?,?,?)''',(model['id'],variant['id'],int(r['Количество доступное для заказа']),float(r['Цена варианта'])))
        # Group order lines by order number. Keep provided historical unit prices; do NOT decrement imported stock.
        order_rows=read_csv(OPS/'Orders_import.csv')
        groups={}
        for r in order_rows: groups.setdefault(int(r['Номер заказа']),[]).append(r)
        for order_no,lines in groups.items():
            first=lines[0]
            fullname=first['ФИО'].strip()
            user=c.execute('SELECT id FROM users WHERE full_name=?',(fullname,)).fetchone()
            if not user: raise ValueError(f'Пользователь не найден по ФИО в заказе {order_no}: {fullname}')
            total=sum(int(x['Количество'])*float(x['Цена за единицу']) for x in lines)
            c.execute('INSERT OR REPLACE INTO orders(external_order_no,user_id,order_date,total,status) VALUES(?,?,?,?,?)',
                      (order_no,user['id'],first['Дата заказа'],total,'Импортирован'))
            order=c.execute('SELECT id FROM orders WHERE external_order_no=?',(order_no,)).fetchone()
            c.execute('DELETE FROM order_items WHERE order_id=?',(order['id'],))
            for line in lines:
                model=c.execute('SELECT id FROM models WHERE product_name=? AND production=?',(line['Наименование товара'],line['Производство'])).fetchone()
                variant=c.execute('SELECT id FROM variants WHERE variant_name=?',(line['Вариант исполнения'].strip(),)).fetchone()
                stock=c.execute('SELECT id FROM stock_items WHERE model_id=? AND variant_id=?',(model['id'],variant['id'])).fetchone() if model and variant else None
                if not stock: raise ValueError(f"Не найдена складская позиция для заказа {order_no}")
                c.execute('INSERT INTO order_items(order_id,stock_item_id,quantity,unit_price) VALUES(?,?,?,?)',
                          (order['id'],stock['id'],int(line['Количество']),float(line['Цена за единицу'])))
        mark(c,'operational',f"users={len(users)}, models={len(products)}, stock=93, orders={len(groups)}, lines={len(order_rows)}")
        return f"Импортировано: {len(users)} пользователей, {len(products)} моделей, {len(groups)} заказов, {len(order_rows)} строк состава. Остатки не списывались повторно."
def import_analytics(force=False):
    init_db()
    with get_connection() as c:
        if logged(c,'analytics') and not force: return 'Аналитические данные уже импортированы.'
        if force:
            for table in ('analytics_order_items','analytics_orders','analytics_sessions','analytics_models'): c.execute(f'DELETE FROM {table}')
            c.execute("DELETE FROM import_log WHERE source='analytics'")
        def bulk(filename,table,cols):
            rows=read_csv(ANA/filename)
            c.executemany(f"INSERT OR REPLACE INTO {table}({','.join(cols)}) VALUES({','.join('?' for _ in cols)})",[tuple(r[k] for k in cols) for r in rows])
            return len(rows)
        nmodels=bulk('Models_analytics.csv','analytics_models',['model_id','model_name','category'])
        nsess=bulk('Sessions_analytics.csv','analytics_sessions',['session_id','user_id','session_start','device_type','traffic_source'])
        norders=bulk('Orders_analytics.csv','analytics_orders',['order_id','user_id','session_id','order_date','status','discount_percent'])
        nitems=bulk('Order_items_analytics.csv','analytics_order_items',['order_item_id','order_id','model_id','quantity','unit_price'])
        mark(c,'analytics',f'models={nmodels}, sessions={nsess}, orders={norders}, items={nitems}')
        return f'Импортирована аналитика: {nmodels} моделей, {nsess} сессий, {norders} заказов, {nitems} строк.'
if __name__=='__main__':
    print(import_operational(force=True))
    print(import_analytics(force=True))

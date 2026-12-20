#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ИС «Компьютерный магазин» — приложение-клиент (Python 3, tkinter, СУБД Firebird).

Запуск:      python3 shop_client.py
Демо-режим:  python3 shop_client.py --demo   (автоматическая съёмка экрана)
"""
import os
import sys
import tkinter as tk
from tkinter import ttk, messagebox

import fdb

# База ищется рядом с программой или уровнем выше; переменная SHOP_DB имеет приоритет.
_HERE = os.path.dirname(os.path.abspath(__file__))
_DB_NEAR = os.path.join(_HERE, 'COMPUTER_SHOP.FDB')
_DB_UP = os.path.join(os.path.dirname(_HERE), 'COMPUTER_SHOP.FDB')
DB_PATH = os.environ.get('SHOP_DB') or (_DB_NEAR if os.path.exists(_DB_NEAR) else _DB_UP)
DB_USER = 'SYSDBA'
DB_PASSWORD = '262d8434'
SCREEN_DIR = os.environ.get('SHOP_SHOTS', os.path.join(os.path.dirname(DB_PATH), 'screens'))

# (заголовок раздела, таблица БД, [(столбец, подпись, тип, редактируемый)])
# типы: int, str, num, date, enum|Значение1|Значение2...
TABLES = [
    ('Покупатели', 'BUYERS', [
        ('ID', '№', 'int', False),
        ('FULL_NAME', 'ФИО', 'str', True),
        ('EMAIL', 'E-mail', 'str', True),
        ('PHONE', 'Телефон', 'str', True),
        ('ADDRESS', 'Адрес', 'str', True)]),
    ('Сотрудники', 'EMPLOYEES', [
        ('ID', '№', 'int', False),
        ('FULL_NAME', 'ФИО', 'str', True),
        ('JOB_TITLE', 'Должность', 'str', True),
        ('PHONE', 'Телефон', 'str', True)]),
    ('Поставщики', 'SUPPLIERS', [
        ('ID', '№', 'int', False),
        ('NAME', 'Организация', 'str', True),
        ('CONTACT_PERSON', 'Контактное лицо', 'str', True),
        ('PHONE', 'Телефон', 'str', True),
        ('CITY', 'Город', 'str', True)]),
    ('Категории', 'CATEGORIES', [
        ('ID', '№', 'int', False),
        ('NAME', 'Название', 'str', True),
        ('DESCRIPTION', 'Описание', 'str', True)]),
    ('Товары', 'PRODUCTS', [
        ('ID', '№', 'int', False),
        ('NAME', 'Наименование', 'str', True),
        ('MODEL', 'Модель', 'str', True),
        ('CATEGORY_ID', 'Категория (№)', 'int', True),
        ('BRAND', 'Бренд', 'str', True),
        ('PRICE', 'Цена, руб.', 'num', True),
        ('WARRANTY_MONTHS', 'Гарантия, мес.', 'int', True)]),
    ('Остатки', 'STOCK', [
        ('ID', '№', 'int', False),
        ('PRODUCT_ID', 'Товар (№)', 'int', True),
        ('QUANTITY', 'Количество', 'int', True),
        ('LOCATION', 'Место хранения', 'str', True)]),
    ('Поставки', 'SUPPLIES', [
        ('ID', '№', 'int', False),
        ('SUPPLIER_ID', 'Поставщик (№)', 'int', True),
        ('EMPLOYEE_ID', 'Сотрудник (№)', 'int', True),
        ('SUPPLY_DATE', 'Дата поставки', 'date', True)]),
    ('Позиции поставки', 'SUPPLY_ITEMS', [
        ('ID', '№', 'int', False),
        ('SUPPLY_ID', 'Поставка (№)', 'int', True),
        ('PRODUCT_ID', 'Товар (№)', 'int', True),
        ('QUANTITY', 'Количество', 'int', True),
        ('PURCHASE_PRICE', 'Закуп. цена, руб.', 'num', True)]),
    ('Заказы', 'ORDERS', [
        ('ID', '№', 'int', False),
        ('BUYER_ID', 'Покупатель (№)', 'int', True),
        ('EMPLOYEE_ID', 'Сотрудник (№)', 'int', True),
        ('ORDER_DATE', 'Дата заказа', 'date', True),
        ('STATUS', 'Статус', 'enum|Новый|Оплачен|Доставлен|Отменён', True),
        ('DELIVERY_METHOD', 'Доставка', 'enum|Самовывоз|Доставка', True)]),
    ('Позиции заказа', 'ORDER_ITEMS', [
        ('ID', '№', 'int', False),
        ('ORDER_ID', 'Заказ (№)', 'int', True),
        ('PRODUCT_ID', 'Товар (№)', 'int', True),
        ('QUANTITY', 'Количество', 'int', True),
        ('SALE_PRICE', 'Цена продажи, руб.', 'num', True)]),
    ('Оплаты', 'PAYMENTS', [
        ('ID', '№', 'int', False),
        ('ORDER_ID', 'Заказ (№)', 'int', True),
        ('PAY_DATE', 'Дата оплаты', 'date', True),
        ('AMOUNT', 'Сумма, руб.', 'num', True),
        ('METHOD', 'Способ', 'enum|Наличные|Карта|Перевод', True)]),
    ('Доставки', 'DELIVERIES', [
        ('ID', '№', 'int', False),
        ('ORDER_ID', 'Заказ (№)', 'int', True),
        ('PLAN_DATE', 'Плановая дата', 'date', True),
        ('FACT_DATE', 'Фактическая дата', 'date', True),
        ('ADDRESS', 'Адрес', 'str', True),
        ('STATUS', 'Статус', 'enum|Ожидает|В пути|Доставлен', True)]),
]


class ShopClient(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title('ИС «Компьютерный магазин» — учёт продаж и склада')
        self.geometry('1280x800')
        self.minsize(1100, 700)
        self.con = fdb.connect(dsn=DB_PATH, user=DB_USER, password=DB_PASSWORD)
        self.current = 4  # раздел «Товары» по умолчанию
        self._build()

    # ---------- интерфейс ----------
    def _build(self):
        style = ttk.Style(self)
        style.theme_use('clam')
        style.configure('Treeview', rowheight=26, font=('DejaVu Sans', 10))
        style.configure('Treeview.Heading', font=('DejaVu Sans', 10, 'bold'))

        sidebar = tk.Frame(self, bg='#2b2f36', width=260)
        sidebar.pack(side=tk.LEFT, fill=tk.Y)
        sidebar.pack_propagate(False)
        tk.Label(sidebar, text='Разделы', bg='#2b2f36', fg='white',
                 font=('DejaVu Sans', 13, 'bold'), pady=12).pack(fill=tk.X)
        self.btns = []
        for i, (title, _t, _c) in enumerate(TABLES):
            b = tk.Button(sidebar, text=title, anchor='w', bd=0, pady=8, padx=16,
                          bg='#2b2f36', fg='#d6d8da', activebackground='#3d6ea5',
                          activeforeground='white', font=('DejaVu Sans', 11),
                          command=lambda i=i: self.show_table(i))
            b.pack(fill=tk.X)
            self.btns.append(b)

        top = tk.Frame(self, pady=8, padx=12)
        top.pack(side=tk.TOP, fill=tk.X)
        self.section_label = tk.Label(top, text='', font=('DejaVu Sans', 14, 'bold'))
        self.section_label.pack(side=tk.LEFT)
        for text, cmd in [('Обновить', self.refresh),
                          ('Удалить', self.delete_row),
                          ('Изменить…', self.edit_row),
                          ('Добавить…', self.add_row),
                          ('Найти…', self.search_rows)]:
            tk.Button(top, text=text, command=cmd, padx=12, pady=4,
                      font=('DejaVu Sans', 10)).pack(side=tk.RIGHT, padx=4)

        wrap = tk.Frame(self, padx=12, pady=4)
        wrap.pack(fill=tk.BOTH, expand=True)
        self.tree = ttk.Treeview(wrap, show='headings', selectmode='browse')
        vsb = ttk.Scrollbar(wrap, orient='vertical', command=self.tree.yview)
        self.tree.configure(yscrollcommand=vsb.set)
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        vsb.pack(side=tk.RIGHT, fill=tk.Y)

        self.status = tk.Label(self, anchor='w', bd=1, relief=tk.SUNKEN,
                               padx=8, font=('DejaVu Sans', 9))
        self.status.pack(side=tk.BOTTOM, fill=tk.X)
        self.show_table(self.current)

    def _table(self):
        return TABLES[self.current]

    def refresh(self):
        self.show_table(self.current)

    def show_table(self, idx, where=None, params=()):
        self.current = idx
        title, table, cols = self._table()
        self.section_label.config(text=title)
        for i, b in enumerate(self.btns):
            b.config(bg='#3d6ea5' if i == idx else '#2b2f36',
                     fg='white' if i == idx else '#d6d8da')
        for c in self.tree.get_children():
            self.tree.delete(c)
        self.tree['columns'] = [c[0] for c in cols]
        for col, label, _k, _e in cols:
            self.tree.heading(col, text=label)
            self.tree.column(col, width=max(90, 120), anchor='w')
        sql = f"SELECT {', '.join(c[0] for c in cols)} FROM {table}"
        if where:
            sql += ' WHERE ' + where
        sql += ' ORDER BY ID'
        cur = self.con.cursor()
        cur.execute(sql, params)
        rows = cur.fetchall()
        for r in rows:
            self.tree.insert('', tk.END, values=['' if v is None else v for v in r])
        self.status.config(text=f'Записей: {len(rows)}   |   БД: {os.path.basename(DB_PATH)}   '
                                f'({DB_USER}, транзакция Read Committed)')

    def _selected_id(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showinfo('ИС «Компьютерный магазин»', 'Выберите строку в таблице')
            return None
        return self.tree.item(sel[0])['values'][0]

    # ---------- формы ----------
    def _form(self, mode, values=None):
        title, table, cols = self._table()
        dlg = tk.Toplevel(self)
        win_title = {'add': 'Добавление записи', 'edit': 'Изменение записи'}[mode]
        dlg.title(win_title)
        h = 130 + 42 * len(cols)
        dlg.geometry('460x%d+%d+%d' % (h, (1280 - 460) // 2, max(20, (800 - h) // 2)))
        dlg.resizable(False, False)
        dlg.transient(self)
        dlg.grab_set()
        head = tk.Label(dlg, text=win_title, bg='#2b2f36', fg='white',
                        font=('DejaVu Sans', 11, 'bold'), pady=8)
        head.grid(row=0, column=0, columnspan=2, sticky='we')
        entries = {}
        for row, (col, label, kind, editable) in enumerate(cols, start=1):
            tk.Label(dlg, text=label + ':', anchor='w').grid(
                row=row, column=0, padx=12, pady=6, sticky='w')
            if not editable or (mode == 'edit' and col == 'ID'):
                w = tk.Entry(dlg, state='disabled')
                w.insert(0, '' if values is None else values[row])
            elif kind.startswith('enum'):
                w = ttk.Combobox(dlg, values=kind.split('|')[1:], state='readonly')
                if values is not None:
                    w.set(values[row])
            else:
                w = tk.Entry(dlg)
                if values is not None:
                    w.insert(0, '' if values[row] is None else values[row])
            w.grid(row=row, column=1, padx=12, pady=6, sticky='we')
            entries[col] = (w, kind)

        def save():
            data = {}
            for col, (w, kind) in entries.items():
                raw = w.get().strip() if w['state'] != 'disabled' else None
                if col == 'ID':
                    continue
                if raw in ('', None):
                    data[col] = None
                elif kind == 'int':
                    data[col] = int(raw)
                elif kind == 'num':
                    data[col] = float(raw.replace(',', '.'))
                else:
                    data[col] = raw
            cur = self.con.cursor()
            try:
                if mode == 'add':
                    cur.execute(f"SELECT COALESCE(MAX(ID),0)+1 FROM {table}")
                    new_id = cur.fetchone()[0]
                    cols_sql = ', '.join(['ID'] + list(data))
                    mask = ', '.join(['?'] * (len(data) + 1))
                    cur.execute(f"INSERT INTO {table} ({cols_sql}) VALUES ({mask})",
                                [new_id] + list(data.values()))
                else:
                    rec_id = values[0]
                    sets = ', '.join(f'{c} = ?' for c in data)
                    cur.execute(f"UPDATE {table} SET {sets} WHERE ID = ?",
                                list(data.values()) + [rec_id])
                self.con.commit()
            except Exception as e:
                self.con.rollback()
                messagebox.showerror('Ошибка', str(e))
                return
            dlg.destroy()
            self.refresh()

        tk.Button(dlg, text='Сохранить', command=save, padx=16, pady=4).grid(
            row=len(cols) + 1, column=0, columnspan=2, pady=12)

    def add_row(self):
        self._form('add')

    def edit_row(self):
        rid = self._selected_id()
        if rid is None:
            return
        sel = self.tree.selection()[0]
        self._form('edit', self.tree.item(sel)['values'])

    def delete_row(self):
        rid = self._selected_id()
        if rid is None:
            return
        if not messagebox.askyesno('Подтверждение',
                                   f'Удалить запись № {rid}?'):
            return
        title, table, cols = self._table()
        cur = self.con.cursor()
        try:
            cur.execute(f'DELETE FROM {table} WHERE ID = ?', (rid,))
            self.con.commit()
        except Exception as e:
            self.con.rollback()
            messagebox.showerror('Ошибка удаления', str(e))
            return
        self.refresh()

    def search_rows(self):
        title, table, cols = self._table()
        dlg = tk.Toplevel(self)
        dlg.title('Поиск записей')
        dlg.geometry('520x230+380+285')
        dlg.resizable(False, False)
        dlg.transient(self)
        dlg.grab_set()
        tk.Label(dlg, text='Поиск записей', bg='#2b2f36', fg='white',
                 font=('DejaVu Sans', 11, 'bold'), pady=8).pack(fill=tk.X)
        tk.Label(dlg, text='Найти запись, где:',
                 font=('DejaVu Sans', 11)).place(x=20, y=64)
        col_cb = ttk.Combobox(dlg, values=[c[1] for c in cols], state='readonly', width=18)
        col_cb.set(cols[1][1])
        col_cb.place(x=160, y=66)
        op_cb = ttk.Combobox(dlg, values=['содержит', 'равно', 'больше', 'меньше'],
                             state='readonly', width=10)
        op_cb.set('содержит')
        op_cb.place(x=352, y=66)
        val_entry = tk.Entry(dlg, width=30)
        val_entry.place(x=160, y=106)
        tk.Label(dlg, text='Значение:').place(x=20, y=104)

        def do_search():
            label = col_cb.get()
            col = next(c[0] for c in cols if c[1] == label)
            val = val_entry.get().strip()
            op = op_cb.get()
            if not val:
                self.refresh()
                dlg.destroy()
                return
            if op == 'содержит':
                where, params = f'{col} CONTAINING ?', (val,)
            elif op == 'равно':
                where, params = f'{col} = ?', (val,)
            elif op == 'больше':
                where, params = f'{col} > ?', (val,)
            else:
                where, params = f'{col} < ?', (val,)
            self.show_table(self.current, where, params)
            dlg.destroy()

        tk.Button(dlg, text='Найти', command=do_search, padx=16, pady=4).place(x=150, y=165)
        tk.Button(dlg, text='Показать все', command=lambda: (self.refresh(), dlg.destroy()),
                  padx=16, pady=4).place(x=280, y=165)

    # ---------- демо-режим (съёмка экрана) ----------
    def demo(self):
        os.makedirs(SCREEN_DIR, exist_ok=True)

        def shot(name):
            self.update_idletasks()
            self.update()
            os.system(f'scrot -o "{SCREEN_DIR}/{name}"')

        def step2():
            self.show_table(8)  # Заказы
            shot('shot_orders.png')

        def step3():
            self.search_rows()
            self.after(400, lambda: shot('shot_search.png'))

        def step4():
            for w in self.winfo_children():
                if isinstance(w, tk.Toplevel):
                    w.destroy()
            self.show_table(5)  # Остатки
            shot('shot_stock.png')

        def step5():
            self.show_table(10)  # Оплаты
            shot('shot_payments.png')

        def finish():
            self.destroy()

        self.after(600, lambda: shot('shot_products.png'))
        self.after(1400, lambda: (self.add_row(), self.after(400, lambda: shot('shot_add.png'))))
        self.after(2600, lambda: (self.destroy_toplevels(), step2()))
        self.after(3600, step3)
        self.after(4800, step4)
        self.after(5800, step5)
        self.after(6800, finish)

    def destroy_toplevels(self):
        for w in self.winfo_children():
            if isinstance(w, tk.Toplevel):
                w.destroy()


if __name__ == '__main__':
    app = ShopClient()
    if '--demo' in sys.argv:
        app.demo()
    app.mainloop()

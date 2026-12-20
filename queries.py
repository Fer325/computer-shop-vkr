#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Демонстрация запросов Q1–Q4 к базе COMPUTER_SHOP.FDB (как в §3.5 курсовой).

Запуск:  python3 queries.py
Те же SQL-запросы, что в Листингах 2–5 курсовой работы.
"""
import os
import fdb

# База ищется рядом со скриптом или уровнем выше; переменная SHOP_DB имеет приоритет.
_HERE = os.path.dirname(os.path.abspath(__file__))
_DB_NEAR = os.path.join(_HERE, 'COMPUTER_SHOP.FDB')
_DB_UP = os.path.join(os.path.dirname(_HERE), 'COMPUTER_SHOP.FDB')
DB_PATH = os.environ.get('SHOP_DB') or (_DB_NEAR if os.path.exists(_DB_NEAR) else _DB_UP)
DB_USER = 'SYSDBA'
DB_PASSWORD = '262d8434'

QUERIES = [
    ('Запрос 1 (JOIN) — заказы с покупателями и сотрудниками', '''
SELECT o.ID, b.FULL_NAME, e.FULL_NAME, o.ORDER_DATE, o.STATUS
FROM ORDERS o
JOIN BUYERS b ON b.ID = o.BUYER_ID
JOIN EMPLOYEES e ON e.ID = o.EMPLOYEE_ID
ORDER BY o.ID'''),
    ('Запрос 2 (GROUP BY) — выручка по категориям товаров', '''
SELECT c.NAME, COUNT(DISTINCT p.ID),
       CAST(SUM(oi.QUANTITY * oi.SALE_PRICE) AS DOUBLE PRECISION)
FROM CATEGORIES c
JOIN PRODUCTS p ON p.CATEGORY_ID = c.ID
JOIN ORDER_ITEMS oi ON oi.PRODUCT_ID = p.ID
GROUP BY c.NAME ORDER BY 3 DESC'''),
    ('Запрос 3 (подзапрос) — товары дороже средней цены', '''
SELECT NAME, PRICE FROM PRODUCTS
WHERE PRICE > (SELECT AVG(PRICE) FROM PRODUCTS)
ORDER BY PRICE DESC'''),
    ('Запрос 4 (HAVING) — постоянные покупатели (от 2 заказов)', '''
SELECT b.FULL_NAME, COUNT(o.ID) FROM BUYERS b
JOIN ORDERS o ON o.BUYER_ID = b.ID
GROUP BY b.FULL_NAME HAVING COUNT(o.ID) >= 2
ORDER BY 2 DESC'''),
]


def main():
    con = fdb.connect(dsn=DB_PATH, user=DB_USER, password=DB_PASSWORD)
    # В библиотеке fdb константа исторически пишется с одной «t»:
    con.begin(fdb.ISOLATION_LEVEL_READ_COMMITED)
    cur = con.cursor()
    for title, sql in QUERIES:
        print('=' * 70)
        print(title)
        print('-' * 70)
        cur.execute(sql)
        rows = cur.fetchall()
        for r in rows:
            print(' | '.join('' if v is None else str(v) for v in r))
        print(f'[{len(rows)} строк(и)]')
    con.rollback()
    print('=' * 70)
    print('Все запросы выполнены к', os.path.basename(DB_PATH))


if __name__ == '__main__':
    main()

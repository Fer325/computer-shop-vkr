#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Пересоздание базы COMPUTER_SHOP.FDB из скриптов 01_create.sql и 02_data.sql.

Использование:
    python load_db.py [путь_к_базе]

Скрипты должны лежать рядом с этим файлом. База создаётся заново
(существующий файл удаляется). Соединение — в кодировке UTF8, поэтому
кириллица сохраняется корректно (в отличие от пакетного режима isql
в окружении без UTF-8 локали).
"""
import os
import sys

import fdb

DB_USER = 'SYSDBA'
DB_PASSWORD = '262d8434'

HERE = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.abspath(sys.argv[1] if len(sys.argv) > 1
                          else os.path.join(HERE, '..', 'COMPUTER_SHOP.FDB'))


def read_statements(path):
    """Разбирает SQL-файл на операторы с учётом SET TERM (isql-стиль)."""
    with open(path, encoding='utf-8') as f:
        text = f.read()
    term = ';'
    stmts, buf = [], []
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.upper().startswith('--'):
            continue
        up = stripped.upper()
        if up.startswith('SET TERM'):
            # SET TERM <новый> <старый>
            parts = stripped.split()
            if buf:
                stmts.append('\n'.join(buf))
                buf = []
            term = parts[2]
            continue
        buf.append(line)
        joined = '\n'.join(buf)
        if joined.strip().endswith(term):
            stmts.append(joined.strip()[:-len(term)])
            buf = []
    if buf and '\n'.join(buf).strip():
        stmts.append('\n'.join(buf).strip())
    return [s for s in stmts if s.strip()]


def main():
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)
        print('Удалён старый файл:', DB_PATH)

    ddl = read_statements(os.path.join(HERE, '01_create.sql'))
    # CREATE DATABASE выполняется отдельно (fdb.create_database не нужен:
    # достаточно isql-совместимого DDL через обычное подключение нельзя,
    # поэтому создаём файл базы служебным API Firebird)
    def quiet_close(connection):
        try:
            connection.close()
        except Exception:
            # безвредная особенность fdb при закрытии в autocommit-режиме
            pass

    quiet_close(fdb.create_database(
        "CREATE DATABASE '%s' USER '%s' PASSWORD '%s' DEFAULT CHARACTER SET UTF8"
        % (DB_PATH, DB_USER, DB_PASSWORD)))
    print('Создана база:', DB_PATH)

    con = fdb.connect(dsn=DB_PATH, user=DB_USER, password=DB_PASSWORD,
                      charset='UTF8')
    cur = con.cursor()
    # Особенность fdb: DDL-операторы коммитятся автоматически (по одному),
    # а для DML обязателен con.commit() после пачки операторов.
    create_db_stmts = [s for s in ddl if s.strip().upper().startswith('CREATE DATABASE')]
    for stmt in ddl:
        if stmt in create_db_stmts:
            continue
        cur.execute(stmt)
    print('Схема создана: %d операторов' % (len(ddl) - len(create_db_stmts)))
    # После DDL соединение fdb приходит в неустойчивое состояние,
    # поэтому данные грузим через новое соединение.
    quiet_close(con)
    con = fdb.connect(dsn=DB_PATH, user=DB_USER, password=DB_PASSWORD,
                      charset='UTF8')
    cur = con.cursor()

    dml = read_statements(os.path.join(HERE, '02_data.sql'))
    n = 0
    for stmt in dml:
        if stmt.strip().upper().startswith('COMMIT'):
            continue
        try:
            cur.execute(stmt)
        except Exception as exc:
            print('ОШИБКА в операторе:', stmt.strip()[:80])
            print('  ->', str(exc)[:300])
            sys.exit(1)
        n += 1
    con.commit()
    print('Данные загружены: %d операторов' % n)

    cur.execute('SELECT COUNT(*) FROM BUYERS')
    print('Контроль: BUYERS =', cur.fetchone()[0])
    quiet_close(con)
    print('Готово.')


if __name__ == '__main__':
    main()

import sqlite3
import pandas as pd

# DBに接続（ファイルがなければ自動作成）
conn = sqlite3.connect('data/rentacar.db')
cursor = conn.cursor()

# テーブルを作る
cursor.executescript('''
    -- 既存テーブルがあれば削除（初期化）
    DROP TABLE IF EXISTS reservations;
    DROP TABLE IF EXISTS cars;
    DROP TABLE IF EXISTS customers;

    -- 車テーブル
    CREATE TABLE cars (
        id          INTEGER PRIMARY KEY,
        name        TEXT,
        category    TEXT,
        daily_rate  INTEGER
    );

    -- 顧客テーブル
    CREATE TABLE customers (
        id          INTEGER PRIMARY KEY,
        name        TEXT,
        age         INTEGER,
        prefecture  TEXT
    );

    -- 予約テーブル
    CREATE TABLE reservations (
        id          INTEGER PRIMARY KEY,
        car_id      INTEGER,
        customer_id INTEGER,
        start_date  TEXT,
        end_date    TEXT,
        amount      INTEGER,
        FOREIGN KEY (car_id)      REFERENCES cars(id),
        FOREIGN KEY (customer_id) REFERENCES customers(id)
    );
''')

# CSVからデータを読み込んでDBに入れる
cars_df         = pd.read_csv('data/cars.csv')
customers_df    = pd.read_csv('data/customers.csv')
reservations_df = pd.read_csv('data/reservations.csv')

cars_df.to_sql('cars',         conn, if_exists='replace', index=False)
customers_df.to_sql('customers',    conn, if_exists='replace', index=False)
reservations_df.to_sql('reservations', conn, if_exists='replace', index=False)

# 確認
print("=== DBに入ったデータを確認 ===")
print("\n【cars】")
print(pd.read_sql('SELECT * FROM cars', conn))
print("\n【reservations】")
print(pd.read_sql('SELECT * FROM reservations', conn))

conn.commit()
conn.close()
print("\n✅ DB作成完了！")
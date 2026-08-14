from flask import Flask, render_template, request
import sqlite3
import pandas as pd

app = Flask(__name__)

def get_db():
    conn = sqlite3.connect('data/rentacar.db')
    conn.row_factory = sqlite3.Row
    return conn

@app.route('/', methods=['GET', 'POST'])
def index():
    conn = get_db()

    # フィルターの値を受け取る（デフォルトは「全月」）
    selected_month = request.form.get('month', 'all')

    # WHERE句を動的に作る
    if selected_month == 'all':
        where_clause = ''
        params = []
    else:
        where_clause = "WHERE CAST(strftime('%m', start_date) AS INTEGER) = ?"
        params = [int(selected_month)]

    # 基本指標
    total_sales = pd.read_sql(f'''
        SELECT SUM(amount) as total
        FROM reservations
        {where_clause}
    ''', conn, params=params).iloc[0]['total'] or 0

    total_reservations = pd.read_sql(f'''
        SELECT COUNT(*) as cnt
        FROM reservations
        {where_clause}
    ''', conn, params=params).iloc[0]['cnt']

    # 月別売上
    monthly_df = pd.read_sql('''
        SELECT
            CAST(strftime('%m', start_date) AS INTEGER) as month,
            SUM(amount) as total
        FROM reservations
        GROUP BY month
        ORDER BY month
    ''', conn)
    monthly_labels = monthly_df['month'].tolist()
    monthly_values = monthly_df['total'].tolist()

    # 車種別予約数
    car_df = pd.read_sql(f'''
        SELECT c.name, COUNT(*) as cnt
        FROM reservations r
        JOIN cars c ON r.car_id = c.id
        {where_clause}
        GROUP BY c.name
        ORDER BY cnt DESC
    ''', conn, params=params)
    car_labels = car_df['name'].tolist()
    car_values = car_df['cnt'].tolist()

    # 月別稼働率
    days_df = pd.read_sql('''
        SELECT
            CAST(strftime('%m', start_date) AS INTEGER) as month,
            SUM(
                CASE
                    WHEN julianday(end_date) - julianday(start_date) = 0
                    THEN 1
                    ELSE julianday(end_date) - julianday(start_date)
                END
            ) as days_used
        FROM reservations
        GROUP BY month
        ORDER BY month
    ''', conn)

    conn.close()

    days_in_month = {1: 31, 2: 28, 3: 31, 4: 30, 5: 31}
    total_cars = 5
    util_labels = []
    util_values = []
    for _, row in days_df.iterrows():
        month     = int(row['month'])
        days_used = row['days_used']
        max_days  = days_in_month[month] * total_cars
        rate      = round(days_used / max_days * 100, 1)
        util_labels.append(month)
        util_values.append(rate)

    avg_utilization = round(sum(util_values) / len(util_values), 1)

    return render_template('index.html',
        total_sales=int(total_sales),
        total_reservations=int(total_reservations),
        monthly_labels=monthly_labels,
        monthly_values=monthly_values,
        car_labels=car_labels,
        car_values=car_values,
        util_labels=util_labels,
        util_values=util_values,
        avg_utilization=avg_utilization,
        selected_month=selected_month
    )

# app.pyの if __name__ == '__main__': の直前に追加

@app.route('/add', methods=['GET', 'POST'])
def add_reservation():
    conn = get_db()

    if request.method == 'POST':
        # フォームから値を受け取る
        car_id      = request.form.get('car_id')
        customer_id = request.form.get('customer_id')
        start_date  = request.form.get('start_date')
        end_date    = request.form.get('end_date')
        amount      = request.form.get('amount')

        # DBに挿入する
        conn.execute('''
            INSERT INTO reservations
                (car_id, customer_id, start_date, end_date, amount)
            VALUES (?, ?, ?, ?, ?)
        ''', (car_id, customer_id, start_date, end_date, amount))
        conn.commit()
        conn.close()

        # 登録後はトップに戻る
        return '<p>✅ 予約を追加しました！<a href="/">ダッシュボードに戻る</a></p>'

    # 車と顧客のリストを取得（プルダウン用）
    cars      = pd.read_sql('SELECT * FROM cars', conn)
    customers = pd.read_sql('SELECT * FROM customers', conn)
    conn.close()

    return render_template('add.html',
        cars=cars.to_dict('records'),
        customers=customers.to_dict('records')
    )

# 予約一覧
@app.route('/reservations')
def reservations_list():
    conn = get_db()
    df = pd.read_sql('''
        SELECT
            r.id,
            c.name  as car_name,
            cu.name as customer_name,
            r.start_date,
            r.end_date,
            r.amount
        FROM reservations r
        JOIN cars     c  ON r.car_id      = c.id
        JOIN customers cu ON r.customer_id = cu.id
        ORDER BY r.start_date DESC
    ''', conn)
    conn.close()
    records = df.to_dict('records')
    return render_template('reservations.html', records=records)

# 予約削除
@app.route('/delete/<int:reservation_id>')
def delete_reservation(reservation_id):
    conn = get_db()
    conn.execute('DELETE FROM reservations WHERE id = ?', (reservation_id,))
    conn.commit()
    conn.close()
    return '<p>✅ 削除しました！<a href="/reservations">一覧に戻る</a></p>'

# 予約編集（表示）
@app.route('/edit/<int:reservation_id>', methods=['GET', 'POST'])
def edit_reservation(reservation_id):
    conn = get_db()

    if request.method == 'POST':
        start_date = request.form.get('start_date')
        end_date   = request.form.get('end_date')
        amount     = request.form.get('amount')

        conn.execute('''
            UPDATE reservations
            SET start_date = ?, end_date = ?, amount = ?
            WHERE id = ?
        ''', (start_date, end_date, amount, reservation_id))
        conn.commit()
        conn.close()
        return '<p>✅ 更新しました！<a href="/reservations">一覧に戻る</a></p>'

    # 編集対象のデータを取得
    row = pd.read_sql('''
        SELECT * FROM reservations WHERE id = ?
    ''', conn, params=[reservation_id]).iloc[0]
    conn.close()

    return render_template('edit.html', row=row)

if __name__ == '__main__':
    app.run(debug=True)
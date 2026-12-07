
from flask import Flask, render_template, request, redirect, url_for
from database import get_connection
import re

app = Flask(__name__)

def valid_phone(phone):
    cleaned_phone = phone.replace(" ", "").replace("-", "")
    return re.fullmatch(r"\+?\d{7,15}", cleaned_phone) is not None

# HOME PAGE
@app.route('/')
def home():
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("SELECT COUNT(*) FROM customers")
    total_customers = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM laundry_orders")
    total_orders = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM pickups")
    total_pickups = cursor.fetchone()[0]

    # GET RECENT LAUNDRY ORDERS
    recent_cursor = connection.cursor(dictionary=True)

    recent_cursor.execute("""
        SELECT
            laundry_orders.order_id,
            customers.customer_name,
            laundry_orders.laundry_type,
            laundry_orders.weight,
            laundry_orders.total_amount,
            laundry_orders.order_status
        FROM laundry_orders
        JOIN customers
        ON laundry_orders.customer_id = customers.customer_id
        ORDER BY laundry_orders.order_id DESC
        LIMIT 5
    """)

    recent_orders = recent_cursor.fetchall()

    cursor.close()
    recent_cursor.close()
    connection.close()

    return render_template(
        'dashboard.html',
        total_customers=total_customers,
        total_orders=total_orders,
        total_pickups=total_pickups,
        recent_orders=recent_orders
    )


# DISPLAY ALL CUSTOMERS
@app.route('/customers')
def customers():
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)

    cursor.execute("SELECT * FROM customers")
    customer_list = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template(
        'customers.html',
        customers=customer_list
    )

# ADD CUSTOMER
@app.route('/add_customer', methods=['GET', 'POST'])
def add_customer():
    if request.method == 'POST':
        name = request.form['customer_name']
        phone = request.form['phone']
        address = request.form['address']

        if not valid_phone(phone):
            return "Invalid phone number. Please enter 7 to 15 digits only."
        

        connection = get_connection()
        cursor = connection.cursor()

        sql = """
            INSERT INTO customers
            (customer_name, phone, address)
            VALUES (%s, %s, %s)
        """

        cursor.execute(sql, (name, phone, address))
        connection.commit()

        cursor.close()
        connection.close()

        return redirect(url_for('customers'))

    return render_template('add_customer.html')


# EDIT CUSTOMER
@app.route('/edit_customer/<int:id>', methods=['GET', 'POST'])
def edit_customer(id):
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)

    if request.method == 'POST':
        name = request.form['customer_name']
        phone = request.form['phone']
        address = request.form['address']

        cursor.execute("""
            UPDATE customers
            SET customer_name = %s,
                phone = %s,
                address = %s
            WHERE customer_id = %s
        """, (name, phone, address, id))

        connection.commit()

        cursor.close()
        connection.close()

        return redirect(url_for('customers'))

    cursor.execute(
        "SELECT * FROM customers WHERE customer_id = %s",
        (id,)
    )

    customer = cursor.fetchone()

    cursor.close()
    connection.close()

    if customer is None:
        return "Customer not found", 404

    return render_template(
        'edit_customer.html',
        customer=customer
    )


# DELETE CUSTOMER
@app.route('/delete_customer/<int:id>', methods=['POST'])
def delete_customer(id):
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(
        "DELETE FROM customers WHERE customer_id = %s",
        (id,)
    )

    connection.commit()

    cursor.close()
    connection.close()

    return redirect(url_for('customers'))

# DISPLAY ALL LAUNDRY ORDERS
@app.route('/orders')
def orders():
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)

    sql = """
        SELECT laundry_orders.*, customers.customer_name
        FROM laundry_orders
        JOIN customers
        ON laundry_orders.customer_id = customers.customer_id
    """

    cursor.execute(sql)
    order_list = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template('orders.html', orders=order_list)


# ADD LAUNDRY ORDER
@app.route('/add_order', methods=['GET', 'POST'])
def add_order():
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)

    if request.method == 'POST':
        customer_id = request.form['customer_id']
        laundry_type = request.form['laundry_type']
        weight = request.form['weight']
        total_amount = request.form['total_amount']
        order_status = request.form['order_status']

        cursor.execute("""
            INSERT INTO laundry_orders
            (customer_id, laundry_type, weight,
             total_amount, order_status)
            VALUES (%s, %s, %s, %s, %s)
        """, (
            customer_id,
            laundry_type,
            weight,
            total_amount,
            order_status
        ))

        connection.commit()
        cursor.close()
        connection.close()

        return redirect(url_for('orders'))

    cursor.execute("SELECT * FROM customers")
    customer_list = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template(
        'add_order.html',
        customers=customer_list,
        order=None
    )


# EDIT LAUNDRY ORDER
@app.route('/edit_order/<int:id>', methods=['GET', 'POST'])
def edit_order(id):
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)

    if request.method == 'POST':
        customer_id = request.form['customer_id']
        laundry_type = request.form['laundry_type']
        weight = request.form['weight']
        total_amount = request.form['total_amount']
        order_status = request.form['order_status']

        cursor.execute("""
            UPDATE laundry_orders
            SET customer_id = %s,
                laundry_type = %s,
                weight = %s,
                total_amount = %s,
                order_status = %s
            WHERE order_id = %s
        """, (
            customer_id,
            laundry_type,
            weight,
            total_amount,
            order_status,
            id
        ))

        connection.commit()
        cursor.close()
        connection.close()

        return redirect(url_for('orders'))

    cursor.execute("""
        SELECT * FROM laundry_orders
        WHERE order_id = %s
    """, (id,))

    order = cursor.fetchone()

    if order is None:
        cursor.close()
        connection.close()
        return "Order not found", 404

    cursor.execute("SELECT * FROM customers")
    customer_list = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template(
        'add_order.html',
        customers=customer_list,
        order=order
    )


# DELETE LAUNDRY ORDER
@app.route('/delete_order/<int:id>', methods=['POST'])
def delete_order(id):
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        DELETE FROM laundry_orders
        WHERE order_id = %s
    """, (id,))

    connection.commit()
    cursor.close()
    connection.close()

    return redirect(url_for('orders'))


# DISPLAY ALL PICK-UPS
@app.route('/pickups')
def pickups():
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)

    sql = """
        SELECT pickups.*,
               laundry_orders.order_id,
               customers.customer_name
        FROM pickups
        JOIN laundry_orders
        ON pickups.order_id = laundry_orders.order_id
        JOIN customers
        ON laundry_orders.customer_id = customers.customer_id
    """

    cursor.execute(sql)
    pickup_list = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template(
        'pickups.html',
        pickups=pickup_list
    )


# ADD PICK-UP
@app.route('/add_pickup', methods=['GET', 'POST'])
def add_pickup():
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)

    if request.method == 'POST':
        order_id = request.form['order_id']
        pickup_date = request.form['pickup_date']
        pickup_time = request.form['pickup_time']
        pickup_status = request.form['pickup_status']

        # CHECK IF THIS ORDER ALREADY HAS A PICK-UP
        cursor.execute("""
            SELECT COUNT(*) FROM pickups
            WHERE order_id = %s
        """, (order_id,))

        existing_pickup = cursor.fetchone()['COUNT(*)']

        if existing_pickup > 0:
            cursor.close()
            connection.close()
            return "This order already has a pick-up record. Duplicate not allowed."

        # INSERT PICK-UP
        cursor.execute("""
            INSERT INTO pickups
            (order_id, pickup_date, pickup_time, pickup_status)
            VALUES (%s, %s, %s, %s)
        """, (
            order_id,
            pickup_date,
            pickup_time,
            pickup_status
        ))

        connection.commit()
        cursor.close()
        connection.close()

        return redirect(url_for('pickups'))


    cursor.execute("""
        SELECT laundry_orders.order_id,
               customers.customer_name
        FROM laundry_orders
        JOIN customers
        ON laundry_orders.customer_id = customers.customer_id
        WHERE laundry_orders.order_status = 'Ready for Pickup'
          AND laundry_orders.order_id NOT IN (
              SELECT order_id FROM pickups
          )
    """)

    order_list = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template(
        'add_pickup.html',
        orders=order_list,
        pickup=None
    )

# EDIT PICK-UP
@app.route('/edit_pickup/<int:id>', methods=['GET', 'POST'])
def edit_pickup(id):
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)

    if request.method == 'POST':
        pickup_date = request.form['pickup_date']
        pickup_time = request.form['pickup_time']
        pickup_status = request.form['pickup_status']

        cursor.execute("""
            UPDATE pickups
            SET pickup_date = %s,
                pickup_time = %s,
                pickup_status = %s
            WHERE pickup_id = %s
        """, (
            pickup_date,
            pickup_time,
            pickup_status,
            id
        ))

        connection.commit()
        cursor.close()
        connection.close()

        return redirect(url_for('pickups'))

    cursor.execute("""
        SELECT * FROM pickups
        WHERE pickup_id = %s
    """, (id,))

    pickup = cursor.fetchone()

    if pickup is None:
        cursor.close()
        connection.close()
        return "Pick-up not found", 404

    cursor.close()
    connection.close()

    return render_template(
        'add_pickup.html',
        orders=[],
        pickup=pickup
    )


# DELETE PICK-UP
@app.route('/delete_pickup/<int:id>', methods=['POST'])
def delete_pickup(id):
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        DELETE FROM pickups
        WHERE pickup_id = %s
    """, (id,))

    connection.commit()

    cursor.close()
    connection.close()

    return redirect(url_for('pickups'))

if __name__ == '__main__':
    app.run(debug=True)

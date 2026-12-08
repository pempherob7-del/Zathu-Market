
import sqlite3

connection = sqlite3.connect("zathu_market.db")
cursor = connection.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS products (
    id INTEGER PRIMARY KEY,
    name TEXT,
    price REAL,
    quantity INTEGER
)
""")

name = input("Enter product name: ")
price = float(input("Enter product price: "))
quantity = int(input("Enter quantity available: "))

cursor.execute(
    "INSERT INTO products (name, price, quantity) VALUES (?, ?, ?)",
    (name, price, quantity)
)

print("Product added successfully!")

cursor.execute("SELECT * FROM products")
products = cursor.fetchall()

print("\nAll saved products:")

for product in products:
    print(product)


connection.commit()

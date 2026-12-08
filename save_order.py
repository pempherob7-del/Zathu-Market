
with open("orders.txt", "a") as file:
    file.write(f"{farmers_name} ordered {product},Quantity: {quantity}, Total: mwk{total}\n")

print("Order saved successfully!")
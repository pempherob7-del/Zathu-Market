
# ==========================================
# ZATHU MARKET - PYTHON PROTOTYPE
# ==========================================

PRODUCTS_FILE = "products.txt"
ORDERS_FILE = "orders.txt"

company_products = [
    ("Maize Seed", 45000),
    ("Groundnuts Seed", 50000),
    ("Tobacco Seed", 110000)
]


# ==========================================
# HELPER: GET A POSITIVE WHOLE NUMBER
# ==========================================

def get_positive_number(message):
    while True:
        try:
            number = int(input(message))

            if number > 0:
                return number

            print("Enter a number greater than zero.")

        except ValueError:
            print("Invalid input. Enter a whole number.")


# ==========================================
# READ FARMER LISTINGS
# ==========================================

def read_listings():
    try:
        with open(PRODUCTS_FILE, "r") as file:
            listings = []

            for line in file:
                parts = line.rstrip("\n").split("|")

                if len(parts) != 5:
                    continue

                seller, product, quantity, price, location = parts

                try:
                    quantity = int(quantity)
                    price = int(price)
                except ValueError:
                    continue

                if quantity > 0 and price > 0:
                    listings.append({
                        "seller": seller,
                        "product": product,
                        "quantity": quantity,
                        "price": price,
                        "location": location
                    })

            return listings

    except FileNotFoundError:
        return []


# ==========================================
# SAVE FARMER LISTINGS
# ==========================================

def save_listings(listings):
    with open(PRODUCTS_FILE, "w") as file:
        for item in listings:
            file.write(
                f"{item['seller']}|{item['product']}|"
                f"{item['quantity']}|{item['price']}|"
                f"{item['location']}\n"
            )


# ==========================================
# DISPLAY FARMER LISTINGS
# ==========================================

def display_listings(listings):
    if not listings:
        print("No farmer products are available.")
        return

    for number, item in enumerate(listings, start=1):
        print("\nProduct number:", number)
        print("Product:", item["product"])
        print("Seller:", item["seller"])
        print("Quantity:", item["quantity"])
        print("Price per unit: MWK", item["price"])
        print("Location:", item["location"])
        print("-----------------------------")


# ==========================================
# OPTION 1: BUY FROM COMPANIES
# ==========================================

def buy_from_companies():
    print("\nPRODUCTS FROM COMPANIES AND AGRO-DEALERS")

    for number, item in enumerate(company_products, start=1):
        print(number, item[0], "- MWK", item[1], "per unit")

    choice = input("Choose a product number: ")

    if not choice.isdigit():
        print("Enter a valid product number.")
        return

    choice = int(choice)

    if choice < 1 or choice > len(company_products):
        print("Product not found.")
        return

    product, price = company_products[choice - 1]

    quantity = get_positive_number("Enter quantity: ")
    total = price * quantity

    print("\nORDER SUMMARY")
    print("Product:", product)
    print("Quantity:", quantity)
    print("Total: MWK", total)

    buyer = input("Enter your name: ").strip()

    if not buyer:
        print("Name cannot be empty.")
        return

    confirm = input("Confirm order? (yes/no): ").strip().lower()

    if confirm != "yes":
        print("Order cancelled.")
        return

    with open(ORDERS_FILE, "a") as file:
        file.write(
            f"Buyer: {buyer}, Seller: Company/Agro-dealer, "
            f"Product: {product}, Quantity: {quantity}, "
            f"Total: MWK {total}\n"
        )

    print("Order saved successfully!")


# ==========================================
# OPTION 2: SELL PRODUCTS
# ==========================================

def sell_products():
    print("\nSELL YOUR PRODUCTS")

    seller = input("Enter your name: ").strip()
    product = input("Enter product name: ").strip()
    location = input("Enter village or trading centre: ").strip()

    if not seller or not product or not location:
        print("All fields are required.")
        return

    quantity = get_positive_number("Enter quantity available: ")
    price = get_positive_number("Enter price per unit in MWK: ")

    listings = read_listings()

    listings.append({
        "seller": seller,
        "product": product,
        "quantity": quantity,
        "price": price,
        "location": location
    })

    save_listings(listings)

    print("Product listing saved successfully!")


# ==========================================
# OPTION 3: BUY FROM OTHER FARMERS
# ==========================================

def buy_from_farmers():
    listings = read_listings()

    print("\nPRODUCTS LISTED BY FARMERS")
    display_listings(listings)

    if not listings:
        return

    choice = input("\nEnter product number to buy: ")

    if not choice.isdigit():
        print("Enter a valid product number.")
        return

    index = int(choice) - 1

    if index < 0 or index >= len(listings):
        print("Product not found.")
        return

    item = listings[index]

    quantity = get_positive_number("How many units do you want? ")

    if quantity > item["quantity"]:
        print("Not enough stock available.")
        return

    total = quantity * item["price"]

    print("\nORDER SUMMARY")
    print("Product:", item["product"])
    print("Seller:", item["seller"])
    print("Quantity:", quantity)
    print("Total: MWK", total)

    buyer = input("Enter your name: ").strip()

    if not buyer:
        print("Name cannot be empty.")
        return

    confirm = input("Confirm order? (yes/no): ").strip().lower()

    if confirm != "yes":
        print("Order cancelled.")
        return

    # Record the order
    with open(ORDERS_FILE, "a") as file:
        file.write(
            f"Buyer: {buyer}, Seller: {item['seller']}, "
            f"Product: {item['product']}, Quantity: {quantity}, "
            f"Total: MWK {total}\n"
        )

    # Reduce available stock
    item["quantity"] -= quantity

    # Remove the listing when stock reaches zero
    if item["quantity"] == 0:
        listings.pop(index)
        print("Product is now out of stock.")
    else:
        print("Remaining stock:", item["quantity"])

    save_listings(listings)
    print("Order saved successfully!")


# ==========================================
# OPTION 4: SEARCH PRODUCTS
# ==========================================

def search_products():
    search = input("Enter product name to search: ").strip().lower()

    if not search:
        print("Enter a product name.")
        return

    listings = read_listings()
    matches = []

    for item in listings:
        if search in item["product"].lower():
            matches.append(item)

    print("\nSEARCH RESULTS")
    display_listings(matches)


# ==========================================
# OPTION 5: EDIT YOUR LISTING
# ==========================================

def edit_listing():
    listings = read_listings()
    display_listings(listings)

    if not listings:
        return

    seller = input("Enter your seller name: ").strip().lower()
    owned = []

    for index, item in enumerate(listings):
        if item["seller"].lower() == seller:
            owned.append(index)

    if not owned:
        print("No listings found for that seller name.")
        return

    print("\nYOUR LISTINGS")

    for number, index in enumerate(owned, start=1):
        item = listings[index]
        print(
            number, item["product"],
            "- Quantity:", item["quantity"],
            "- Price:", item["price"]
        )

    choice = input("Choose your listing number: ")

    if not choice.isdigit():
        print("Invalid choice.")
        return

    choice = int(choice)

    if choice < 1 or choice > len(owned):
        print("Listing not found.")
        return

    index = owned[choice - 1]
    item = listings[index]

    print("1. Change quantity")
    print("2. Change price")
    print("3. Change location")

    field = input("Choose what to change: ")

    if field == "1":
        item["quantity"] = get_positive_number("New quantity: ")
    elif field == "2":
        item["price"] = get_positive_number("New price: ")
    elif field == "3":
        location = input("New location: ").strip()

        if not location:
            print("Location cannot be empty.")
            return

        item["location"] = location
    else:
        print("Invalid choice.")
        return

    save_listings(listings)
    print("Listing updated successfully!")


# ==========================================
# OPTION 6: REMOVE YOUR LISTING
# ==========================================

def remove_listing():
    listings = read_listings()
    display_listings(listings)

    if not listings:
        return

    seller = input("Enter your seller name: ").strip().lower()
    owned = []

    for index, item in enumerate(listings):
        if item["seller"].lower() == seller:
            owned.append(index)

    if not owned:
        print("No listings found for that seller name.")
        return

    print("\nYOUR LISTINGS")

    for number, index in enumerate(owned, start=1):
        print(number, listings[index]["product"])

    choice = input("Choose listing number to remove: ")

    if not choice.isdigit():
        print("Invalid choice.")
        return

    choice = int(choice)

    if choice < 1 or choice > len(owned):
        print("Listing not found.")
        return

    index = owned[choice - 1]
    confirm = input("Remove this listing? (yes/no): ").strip().lower()

    if confirm == "yes":
        listings.pop(index)
        save_listings(listings)
        print("Listing removed.")
    else:
        print("Removal cancelled.")


# ==========================================
# MAIN MENU
# ==========================================

def main():
    while True:
        print("\n========== ZATHU MARKET ==========")
        print("1. Buy from companies and agro-dealers")
        print("2. Sell your products")
        print("3. Buy from other farmers")
        print("4. Search for products")
        print("5. Edit your listing")
        print("6. Remove your listing")
        print("7. Exit")

        action = input("Choose an option: ").strip()

        try:
            if action == "1":
                buy_from_companies()
            elif action == "2":
                sell_products()
            elif action == "3":
                buy_from_farmers()
            elif action == "4":
                search_products()
            elif action == "5":
                edit_listing()
            elif action == "6":
                remove_listing()
            elif action == "7":
                print("Thank you for using Zathu Market!")
                break
            else:
                print("Invalid option. Choose 1 to 7.")

        except OSError as error:
            print("File error:", error)


# START THE PROGRAM
if __name__ == "__main__":
    main()


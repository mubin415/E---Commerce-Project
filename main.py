import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import sqlite3
import csv
from datetime import datetime


# -------------------- DATABASE / FILE HANDLING --------------------

class DatabaseManager:
    """Creates the database and manages shopping records."""

    def __init__(self, db_name="ecommerce_discount.db"):
        self.db_name = db_name
        self.create_table()

    def connect(self):
        return sqlite3.connect(self.db_name)

    def create_table(self):
        with self.connect() as con:
            con.execute("""
                CREATE TABLE IF NOT EXISTS shopping_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    customer_name TEXT NOT NULL,
                    shopping_amount REAL NOT NULL,
                    user_type TEXT NOT NULL,
                    seasonal_offer TEXT NOT NULL,
                    discount_percent REAL NOT NULL,
                    discount_amount REAL NOT NULL,
                    final_price REAL NOT NULL,
                    purchase_date TEXT NOT NULL
                )
            """)

    def add_record(self, record):
        with self.connect() as con:
            con.execute("""
                INSERT INTO shopping_history (
                    customer_name, shopping_amount, user_type,
                    seasonal_offer, discount_percent, discount_amount,
                    final_price, purchase_date
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, record)

    def get_all_records(self):
        with self.connect() as con:
            return con.execute("""
                SELECT id, customer_name, shopping_amount, user_type,
                       seasonal_offer, discount_percent, discount_amount,
                       final_price, purchase_date
                FROM shopping_history
                ORDER BY id DESC
            """).fetchall()

    def get_sales_summary(self):
        with self.connect() as con:
            return con.execute("""
                SELECT COUNT(*),
                       COALESCE(SUM(shopping_amount), 0),
                       COALESCE(SUM(discount_amount), 0),
                       COALESCE(SUM(final_price), 0)
                FROM shopping_history
            """).fetchone()


# -------------------- OOP: DISCOUNT CALCULATION --------------------

class DiscountEngine:
    """Contains the discount rules for the E-Commerce Discount Engine."""

    @staticmethod
    def calculate(amount, user_type, seasonal_offer):
        user_type = user_type.lower()
        seasonal_offer = seasonal_offer.lower()

        user_discounts = {
            "guest": 5,
            "member": 10,
            "premium": 20
        }

        if user_type not in user_discounts:
            raise ValueError("Please select a valid user type.")

        discount_percent = user_discounts[user_type]

        # Seasonal discount is added to the user-type discount.
        if seasonal_offer == "yes":
            if amount >= 5000:
                discount_percent += 10
            else:
                discount_percent += 5

        discount_amount = amount * discount_percent / 100
        final_price = amount - discount_amount

        return discount_percent, discount_amount, final_price


# -------------------- MAIN APPLICATION / GUI --------------------

class ECommerceDiscountApp:

    def __init__(self, root):
        self.root = root
        self.root.title("E-Commerce Discount Engine")
        self.root.geometry("1000x760")
        self.root.minsize(850, 650)
        self.root.configure(bg="#e8eaf6")

        self.database = DatabaseManager()
        self.create_styles()
        self.create_widgets()
        self.load_history()
        self.update_summary()

    def create_styles(self):
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass

        style.configure(
            "Treeview",
            rowheight=26,
            font=("Arial", 9)
        )
        style.configure(
            "Treeview.Heading",
            font=("Arial", 9, "bold")
        )

    def create_widgets(self):
        # Header
        header = tk.Frame(self.root, bg="#303f9f", pady=16)
        header.pack(fill="x")

        tk.Label(
            header,
            text="E-Commerce Discount Engine",
            font=("Arial", 22, "bold"),
            bg="#303f9f",
            fg="white"
        ).pack()

        tk.Label(
            header,
            text="Smart Shopping, Smart Savings!",
            font=("Arial", 11),
            bg="#303f9f",
            fg="white"
        ).pack(pady=(4, 0))

        # Main content
        content = tk.Frame(self.root, bg="#e8eaf6")
        content.pack(fill="both", expand=True, padx=18, pady=15)

        # Input section
        input_frame = tk.LabelFrame(
            content,
            text=" Shopping Details ",
            font=("Arial", 11, "bold"),
            bg="white",
            padx=15,
            pady=12
        )
        input_frame.pack(fill="x")

        tk.Label(
            input_frame, text="Customer Name",
            font=("Arial", 10, "bold"), bg="white"
        ).grid(row=0, column=0, sticky="w", padx=8, pady=7)

        self.name_entry = ttk.Entry(input_frame, width=28)
        self.name_entry.grid(row=1, column=0, padx=8, pady=(0, 8), sticky="ew")

        tk.Label(
            input_frame, text="Shopping Amount (₹)",
            font=("Arial", 10, "bold"), bg="white"
        ).grid(row=0, column=1, sticky="w", padx=8, pady=7)

        self.amount_entry = ttk.Entry(input_frame, width=22)
        self.amount_entry.grid(row=1, column=1, padx=8, pady=(0, 8), sticky="ew")

        tk.Label(
            input_frame, text="User Type",
            font=("Arial", 10, "bold"), bg="white"
        ).grid(row=0, column=2, sticky="w", padx=8, pady=7)

        self.user_combo = ttk.Combobox(
            input_frame,
            values=["Guest", "Member", "Premium"],
            state="readonly",
            width=18
        )
        self.user_combo.grid(row=1, column=2, padx=8, pady=(0, 8), sticky="ew")
        self.user_combo.set("Guest")

        tk.Label(
            input_frame, text="Seasonal Offer",
            font=("Arial", 10, "bold"), bg="white"
        ).grid(row=0, column=3, sticky="w", padx=8, pady=7)

        self.season_combo = ttk.Combobox(
            input_frame,
            values=["Yes", "No"],
            state="readonly",
            width=14
        )
        self.season_combo.grid(row=1, column=3, padx=8, pady=(0, 8), sticky="ew")
        self.season_combo.set("No")

        for col in range(4):
            input_frame.grid_columnconfigure(col, weight=1)

        # Buttons
        button_frame = tk.Frame(content, bg="#e8eaf6")
        button_frame.pack(fill="x", pady=12)

        tk.Button(
            button_frame,
            text="Calculate & Save Bill",
            command=self.calculate_and_save,
            bg="#3949ab",
            fg="white",
            font=("Arial", 10, "bold"),
            padx=12,
            pady=9
        ).pack(side="left", padx=5)

        tk.Button(
            button_frame,
            text="Clear",
            command=self.clear_form,
            bg="#607d8b",
            fg="white",
            font=("Arial", 10, "bold"),
            padx=18,
            pady=9
        ).pack(side="left", padx=5)

        tk.Button(
            button_frame,
            text="Export CSV",
            command=self.export_csv,
            bg="#00897b",
            fg="white",
            font=("Arial", 10, "bold"),
            padx=18,
            pady=9
        ).pack(side="left", padx=5)

        # Result section
        result_frame = tk.LabelFrame(
            content,
            text=" Bill Details ",
            font=("Arial", 11, "bold"),
            bg="white",
            padx=12,
            pady=8
        )
        result_frame.pack(fill="x")

        self.result_label = tk.Label(
            result_frame,
            text="Your bill details will appear here.",
            font=("Consolas", 10),
            bg="white",
            fg="#303f9f",
            justify="left",
            anchor="w"
        )
        self.result_label.pack(fill="x", padx=8, pady=5)

        # Sales summary
        summary_frame = tk.LabelFrame(
            content,
            text=" Sales Data Processing Summary ",
            font=("Arial", 11, "bold"),
            bg="white",
            padx=10,
            pady=8
        )
        summary_frame.pack(fill="x", pady=12)

        self.summary_label = tk.Label(
            summary_frame,
            text="No sales data yet.",
            font=("Arial", 10, "bold"),
            bg="white",
            fg="#263238",
            justify="left"
        )
        self.summary_label.pack(anchor="w", padx=8)

        # Shopping history
        history_frame = tk.LabelFrame(
            content,
            text=" Shopping History (SQLite Database) ",
            font=("Arial", 11, "bold"),
            bg="white",
            padx=8,
            pady=8
        )
        history_frame.pack(fill="both", expand=True)

        columns = (
            "id", "name", "amount", "type", "season",
            "discount", "saved", "final", "date"
        )

        self.history_table = ttk.Treeview(
            history_frame,
            columns=columns,
            show="headings",
            height=7
        )

        headings = {
            "id": "ID",
            "name": "Customer",
            "amount": "Amount (₹)",
            "type": "User Type",
            "season": "Seasonal",
            "discount": "Discount %",
            "saved": "Saved (₹)",
            "final": "Final (₹)",
            "date": "Date & Time"
        }

        widths = {
            "id": 40, "name": 110, "amount": 95, "type": 75,
            "season": 65, "discount": 75, "saved": 85,
            "final": 85, "date": 130
        }

        for col in columns:
            self.history_table.heading(col, text=headings[col])
            self.history_table.column(col, width=widths[col], anchor="center")

        scrollbar = ttk.Scrollbar(
            history_frame,
            orient="vertical",
            command=self.history_table.yview
        )
        self.history_table.configure(yscrollcommand=scrollbar.set)

        self.history_table.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

    # -------------------- INPUT VALIDATION + PROCESSING --------------------

    def calculate_and_save(self):
        customer_name = self.name_entry.get().strip()

        if not customer_name:
            messagebox.showerror("Input Error", "Please enter customer name.")
            self.name_entry.focus()
            return

        try:
            amount = float(self.amount_entry.get().strip())
            if amount <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror(
                "Input Error",
                "Please enter a valid shopping amount greater than zero."
            )
            self.amount_entry.focus()
            return

        user_type = self.user_combo.get()
        seasonal_offer = self.season_combo.get()

        try:
            discount_percent, discount_amount, final_price = (
                DiscountEngine.calculate(amount, user_type, seasonal_offer)
            )
        except ValueError as error:
            messagebox.showerror("Input Error", str(error))
            return

        purchase_date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        record = (
            customer_name,
            amount,
            user_type,
            seasonal_offer,
            discount_percent,
            discount_amount,
            final_price,
            purchase_date
        )

        try:
            self.database.add_record(record)
        except sqlite3.Error as error:
            messagebox.showerror("Database Error", f"Could not save record:\n{error}")
            return

        bill_text = (
            f"CUSTOMER       : {customer_name}\n"
            f"DATE           : {purchase_date}\n"
            f"SHOPPING AMOUNT: ₹{amount:.2f}\n"
            f"USER TYPE      : {user_type}\n"
            f"SEASONAL OFFER : {seasonal_offer}\n"
            f"TOTAL DISCOUNT : {discount_percent}%\n"
            f"DISCOUNT VALUE : ₹{discount_amount:.2f}\n"
            f"FINAL PRICE    : ₹{final_price:.2f}"
        )

        self.result_label.config(text=bill_text)
        self.load_history()
        self.update_summary()

        messagebox.showinfo("Success", "Bill calculated and saved successfully!")

    # -------------------- DATABASE DATA DISPLAY --------------------

    def load_history(self):
        for item in self.history_table.get_children():
            self.history_table.delete(item)

        for row in self.database.get_all_records():
            record_id, name, amount, user_type, season, discount, saved, final, date = row

            self.history_table.insert(
                "",
                "end",
                values=(
                    record_id,
                    name,
                    f"{amount:.2f}",
                    user_type,
                    season,
                    f"{discount:.1f}",
                    f"{saved:.2f}",
                    f"{final:.2f}",
                    date
                )
            )

    def update_summary(self):
        count, total_sales, total_discount, total_revenue = (
            self.database.get_sales_summary()
        )

        average_order = total_sales / count if count else 0

        summary_text = (
            f"Total Orders: {count}     "
            f"Total Shopping Amount: ₹{total_sales:.2f}     "
            f"Total Discount Given: ₹{total_discount:.2f}\n"
            f"Total Revenue After Discount: ₹{total_revenue:.2f}     "
            f"Average Order Amount: ₹{average_order:.2f}"
        )

        self.summary_label.config(text=summary_text)

    # -------------------- CSV FILE HANDLING --------------------

    def export_csv(self):
        records = self.database.get_all_records()

        if not records:
            messagebox.showwarning(
                "No Data",
                "There are no shopping records to export."
            )
            return

        file_path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV Files", "*.csv")],
            title="Save Shopping History"
        )

        if not file_path:
            return

        headers = [
            "ID", "Customer Name", "Shopping Amount",
            "User Type", "Seasonal Offer", "Discount Percent",
            "Discount Amount", "Final Price", "Purchase Date"
        ]

        try:
            # utf-8-sig helps Excel display text correctly.
            with open(file_path, "w", newline="", encoding="utf-8-sig") as file:
                writer = csv.writer(file)
                writer.writerow(headers)
                writer.writerows(records)

            messagebox.showinfo(
                "Export Successful",
                f"Shopping history exported successfully:\n{file_path}"
            )
        except OSError as error:
            messagebox.showerror("File Error", f"Could not export CSV:\n{error}")

    # -------------------- FORM RESET --------------------

    def clear_form(self):
        self.name_entry.delete(0, tk.END)
        self.amount_entry.delete(0, tk.END)
        self.user_combo.set("Guest")
        self.season_combo.set("No")
        self.result_label.config(
            text="Your bill details will appear here."
        )
        self.name_entry.focus()


# -------------------- RUN APPLICATION --------------------

if __name__ == "__main__":
    root = tk.Tk()
    app = ECommerceDiscountApp(root)
    root.mainloop()
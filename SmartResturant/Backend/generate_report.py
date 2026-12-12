
import sqlite3
import csv
from pathlib import Path
from datetime import datetime

# Project paths
BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "restaurant.db"

REPORT_DIR = BASE_DIR / "reports"
REPORT_DIR.mkdir(exist_ok=True)

# Timestamp for report filenames
timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")


def generate_reports():

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row

    try:
        # 1. Overall business summary
        summary = conn.execute("""
            SELECT
                COUNT(*) AS total_orders,
                COALESCE(SUM(total_amount), 0)
                    AS total_revenue,
                COALESCE(AVG(total_amount), 0)
                    AS average_order_value
            FROM orders
        """).fetchone()

        # 2. Daily sales report
        daily_sales = conn.execute("""
            SELECT
                DATE(created_at) AS order_date,
                SUM(total_amount) AS daily_revenue,
                COUNT(*) AS total_orders
            FROM orders
            GROUP BY DATE(created_at)
            ORDER BY order_date
        """).fetchall()

        # 3. Best-selling food items
        popular_items = conn.execute("""
            SELECT
                item_name,
                SUM(quantity) AS total_quantity,
                SUM(quantity * price) AS total_revenue
            FROM order_items
            GROUP BY item_name
            ORDER BY total_quantity DESC
        """).fetchall()

        # 4. Order status report
        status_report = conn.execute("""
            SELECT
                status,
                COUNT(*) AS total_orders
            FROM orders
            GROUP BY status
            ORDER BY status
        """).fetchall()

        # 5. Display summary
        print("\n===== RESTAURANT BUSINESS REPORT =====")

        print("Total Orders:",
              summary["total_orders"])

        print("Total Revenue: Rs.",
              round(summary["total_revenue"], 2))

        print("Average Order Value: Rs.",
              round(summary["average_order_value"], 2))

        # 6. Export daily sales CSV
        with open(
            REPORT_DIR / f"daily_sales_{timestamp}.csv",
            "w",
            newline="",
            encoding="utf-8"
        ) as file:

            writer = csv.writer(file)

            writer.writerow([
                "Order Date",
                "Daily Revenue",
                "Total Orders"
            ])

            for row in daily_sales:
                writer.writerow([
                    row["order_date"],
                    row["daily_revenue"],
                    row["total_orders"]
                ])

        # 7. Export popular items CSV
        with open(
            REPORT_DIR / f"popular_items_{timestamp}.csv",
            "w",
            newline="",
            encoding="utf-8"
        ) as file:

            writer = csv.writer(file)

            writer.writerow([
                "Food Item",
                "Total Quantity Sold",
                "Total Revenue"
            ])

            for row in popular_items:
                writer.writerow([
                    row["item_name"],
                    row["total_quantity"],
                    row["total_revenue"]
                ])

        # 8. Export order status CSV
        with open(
            REPORT_DIR / f"order_status_{timestamp}.csv",
            "w",
            newline="",
            encoding="utf-8"
        ) as file:

            writer = csv.writer(file)

            writer.writerow([
                "Order Status",
                "Total Orders"
            ])

            for row in status_report:
                writer.writerow([
                    row["status"],
                    row["total_orders"]
                ])

        # 9. Create readable text summary
        summary_path = (
            REPORT_DIR / f"business_summary_{timestamp}.txt"
        )

        with open(
            summary_path,
            "w",
            encoding="utf-8"
        ) as file:

            file.write("RESTAURANT BUSINESS REPORT\n")
            file.write("==========================\n\n")

            file.write(
                f"Total Orders: {summary['total_orders']}\n"
            )

            file.write(
                f"Total Revenue: Rs. "
                f"{summary['total_revenue']:.2f}\n"
            )

            file.write(
                f"Average Order Value: Rs. "
                f"{summary['average_order_value']:.2f}\n\n"
            )

            file.write("BEST-SELLING FOOD ITEMS\n")

            for row in popular_items:
                file.write(
                    f"{row['item_name']}: "
                    f"{row['total_quantity']} sold, "
                    f"Rs. {row['total_revenue']:.2f}\n"
                )

            file.write("\nORDER STATUS\n")

            for row in status_report:
                file.write(
                    f"{row['status']}: "
                    f"{row['total_orders']}\n"
                )

        print("\nReports generated successfully!")

        print("Files saved inside:", REPORT_DIR)

    except sqlite3.Error as error:
        print("Database error:", error)

    except OSError as error:
        print("File error:", error)

    finally:
        conn.close()


if __name__ == "__main__":
    generate_reports()

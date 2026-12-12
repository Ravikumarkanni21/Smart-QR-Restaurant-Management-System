
import sqlite3
import csv
from pathlib import Path
from datetime import datetime

# Project paths
BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "restaurant.db"

REPORT_DIR = BASE_DIR / "reports"
REPORT_DIR.mkdir(exist_ok=True)

timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

# Order value thresholds
BUDGET_LIMIT = 200
STANDARD_LIMIT = 500


def classify_order(amount):

    if amount <= BUDGET_LIMIT:
        return "Budget"

    elif amount <= STANDARD_LIMIT:
        return "Standard"

    else:
        return "Premium"


def generate_customer_analysis():

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row

    try:
        # Retrieve orders
        orders = conn.execute("""
            SELECT
                id,
                total_amount,
                status,
                created_at
            FROM orders
            ORDER BY created_at
        """).fetchall()

        if not orders:
            print("No orders available for analysis.")
            return

        # Initialize segments
        segments = {
            "Budget": {
                "orders": 0,
                "revenue": 0
            },
            "Standard": {
                "orders": 0,
                "revenue": 0
            },
            "Premium": {
                "orders": 0,
                "revenue": 0
            }
        }

        detailed_orders = []

        # Classify every order
        for order in orders:

            amount = float(order["total_amount"])

            segment = classify_order(amount)

            segments[segment]["orders"] += 1
            segments[segment]["revenue"] += amount

            detailed_orders.append({
                "order_id": order["id"],
                "order_value": amount,
                "segment": segment,
                "status": order["status"],
                "created_at": order["created_at"]
            })

        total_orders = len(orders)

        total_revenue = sum(
            item["revenue"]
            for item in segments.values()
        )

        average_order_value = (
            total_revenue / total_orders
        )

        # Display results
        print("\n===== ORDER SEGMENTATION REPORT =====")

        print("Total Orders:", total_orders)

        print(
            "Total Revenue: Rs.",
            round(total_revenue, 2)
        )

        print(
            "Average Order Value: Rs.",
            round(average_order_value, 2)
        )

        print("\nSEGMENT PERFORMANCE")

        for name, data in segments.items():

            percentage = (
                data["orders"] / total_orders
            ) * 100

            print(f"\n{name} Segment")

            print("Orders:", data["orders"])

            print(
                "Order Percentage:",
                round(percentage, 2), "%"
            )

            print(
                "Revenue: Rs.",
                round(data["revenue"], 2)
            )

        # Export order-level segmentation
        detail_path = (
            REPORT_DIR /
            f"order_segments_{timestamp}.csv"
        )

        with open(
            detail_path,
            "w",
            newline="",
            encoding="utf-8"
        ) as file:

            writer = csv.writer(file)

            writer.writerow([
                "Order ID",
                "Order Value",
                "Segment",
                "Status",
                "Created At"
            ])

            for item in detailed_orders:

                writer.writerow([
                    item["order_id"],
                    item["order_value"],
                    item["segment"],
                    item["status"],
                    item["created_at"]
                ])

        # Export segment summary
        summary_path = (
            REPORT_DIR /
            f"segment_summary_{timestamp}.csv"
        )

        with open(
            summary_path,
            "w",
            newline="",
            encoding="utf-8"
        ) as file:

            writer = csv.writer(file)

            writer.writerow([
                "Segment",
                "Total Orders",
                "Order Percentage",
                "Total Revenue",
                "Average Order Value"
            ])

            for name, data in segments.items():

                percentage = (
                    data["orders"] / total_orders
                ) * 100

                average = (
                    data["revenue"] / data["orders"]
                    if data["orders"] else 0
                )

                writer.writerow([
                    name,
                    data["orders"],
                    round(percentage, 2),
                    round(data["revenue"], 2),
                    round(average, 2)
                ])

        # Text report
        summary_txt = (
            REPORT_DIR /
            f"customer_analysis_{timestamp}.txt"
        )

        with open(
            summary_txt,
            "w",
            encoding="utf-8"
        ) as file:

            file.write("ORDER VALUE SEGMENTATION REPORT\n")
            file.write("===============================\n\n")

            file.write(
                f"Total Orders: {total_orders}\n"
            )

            file.write(
                f"Total Revenue: Rs. {total_revenue:.2f}\n"
            )

            file.write(
                f"Average Order Value: "
                f"Rs. {average_order_value:.2f}\n\n"
            )

            for name, data in segments.items():

                file.write(f"\n{name} Segment\n")
                file.write(f"Orders: {data['orders']}\n")
                file.write(
                    f"Revenue: Rs. {data['revenue']:.2f}\n"
                )

        print("\nReports generated successfully!")

        print("Order report:", detail_path)
        print("Segment report:", summary_path)
        print("Text report:", summary_txt)

    except sqlite3.Error as error:
        print("Database error:", error)

    finally:
        conn.close()


if __name__ == "__main__":
    generate_customer_analysis()

# Smart QR Restaurant Management System

## Overview

The Smart QR Restaurant Management System is a web-based restaurant ordering and management application designed to simplify the dining experience through table-specific QR codes.

Customers can scan a QR code placed on their restaurant table, access a digital food menu, select food items, manage quantities, and place orders without requiring a traditional paper menu.

The application uses Python Flask as the backend, SQLite for database management, and HTML, CSS, and JavaScript for the frontend. It also provides separate administrative and kitchen interfaces for restaurant order management.

## Objectives

- Digitize traditional restaurant menus using QR codes.
- Simplify the customer food ordering process.
- Associate orders with individual restaurant tables.
- Store customer orders in a database.
- Provide administrative access to restaurant orders.
- Support kitchen-side order monitoring.

## Technologies Used

| Technology | Purpose |
|---|---|
| Python | Backend programming |
| Flask | Web application framework |
| SQLite | Database management |
| HTML5 | Frontend structure |
| CSS3 | UI styling |
| JavaScript | Frontend interactivity |
| QR Code | Table identification and menu access |
| Git & GitHub | Version control |

## Key Features

### 1. QR-Based Table Identification
- Generates individual QR codes for restaurant tables.
- Each QR code redirects customers to a table-specific menu.
- Automatically identifies the associated table number.

### 2. Digital Food Menu
- Displays restaurant food items and prices.
- Provides an interactive digital menu.
- Allows customers to browse available menu items.

### 3. Shopping Cart Management
- Supports adding and removing food quantities.
- Updates item quantities dynamically.
- Calculates the total order amount.

### 4. Order Management
- Processes customer orders through the Flask application.
- Stores order information in an SQLite database.
- Associates ordered items with their corresponding table.
- Maintains order records for restaurant management.

### 5. Admin Dashboard
- Provides an administrative interface.
- Supports viewing and monitoring restaurant orders.
- Retrieves order information through backend API endpoints.

### 6. Kitchen Dashboard
- Provides a separate interface for kitchen-side order monitoring.
- Helps restaurant staff access incoming order information.

## System Architecture

The application follows a simple client-server architecture.

```text
          Customer
              |
              v
        Scan Table QR
              |
              v
        Digital Menu
              |
              v
        Shopping Cart
              |
              v
        Place Order
              |
              v
         Flask Backend
              |
              v
         SQLite Database
              |
       +------+------+
       |             |
       v             v
  Admin Dashboard  Kitchen Dashboard
```

## Project Structure

```text
Smart-QR-Restaurant-Management-System/
│
├── Backend/
│   ├── app.py
│   ├── generate_qr.py
│   ├── restaurant.db
│   └── qrcodes/
│
├── frontend/
│   ├── index.html
│   ├── admin.html
│   ├── kitchen.html
│   ├── style.css
│   └── script.js
│
├── screenshots/
│
├── requirements.txt
│
└── README.md
```

Note: Adjust the structure and filenames to match the actual files in your repository.

## Installation and Setup

### Prerequisites

- Python 3.x
- VS Code
- Git
- Web browser

### Step 1: Clone the Repository

```bash
git clone https://github.com/YOUR-USERNAME/Smart-QR-Restaurant-Management-System.git
```

### Step 2: Navigate to the Project

```bash
cd Smart-QR-Restaurant-Management-System
```

### Step 3: Install Dependencies

```bash
pip install Flask qrcode[pil]
```

If your project has a requirements.txt file, you can instead run:

```bash
pip install -r requirements.txt
```

### Step 4: Generate QR Codes

Navigate to the backend folder and execute:

```bash
python generate_qr.py
```

### Step 5: Start the Flask Application

```bash
python app.py
```

### Step 6: Open the Application

Open the local application in your browser:

```text
http://127.0.0.1:5000/
```

Use a generated table QR code to access the corresponding digital menu.

For mobile testing, configure the Flask application to accept local network connections and use your computer's local IP address. Both devices must be on the same network.

## Database

The application uses SQLite to store restaurant order information.

Example order records:

| Order ID | Table ID | Item | Quantity | Amount |
|---|---:|---|---:|---:|
| 1 | 1 | Butter Iddli | 2 | ₹60 |
| 2 | 1 | Masala Dosa | 1 | ₹80 |
| 3 | 1 | Veg Burger | 2 | ₹120 |
| 4 | 1 | Paneer Pizza | 1 | ₹200 |

These are example records from project testing.

## Skills Demonstrated

- Python Programming
- Flask Web Development
- REST API Development
- SQLite Database Management
- Frontend Development
- JavaScript DOM Manipulation
- QR Code Integration
- Database Operations
- Full-Stack Application Development
- Debugging and Testing

## Future Enhancements

- Online payment gateway integration.
- Order status notifications.
- Real-time kitchen updates.
- Sales and revenue analytics.
- Inventory management.
- Customer order history.
- Restaurant performance dashboard.

## Author

Computer Science Engineering | AI & Machine Learning

GitHub: https://github.com/Ravikumarkanni21

let cart = {};
let stockData = {};
let stockLoaded = false;
let selectedPaymentMethod = "UPI";

function getMenuCards() {
    return Array.from(document.querySelectorAll(".menu .item"));
}

function getRestaurantSlug() {
    return document.body.dataset.restaurant || "default";
}

// Load stock from Flask backend
async function loadMenuStock() {
    try {
        const slug = encodeURIComponent(getRestaurantSlug());
        const response = await fetch(`/api/menu-stock?r=${slug}`);

        if (!response.ok) {
            throw new Error("Unable to load stock");
        }

        const inventory = await response.json();

        stockData = {};

        inventory.forEach(item => {
            stockData[item.item_name] = item.stock_quantity;
        });

        stockLoaded = true;
        updateCart();
        updateStockDisplay();

    } catch (error) {
        console.error("Stock loading error:", error);
        alert("Unable to load food availability. Please refresh the page.");
    }
}

// Display available stock below each food item
function updateStockDisplay() {
    getMenuCards().forEach(card => {
        const id = card.dataset.itemId;
        const name = card.dataset.itemName;
        const stock = stockData[name];
        const stockElement = document.getElementById("stock-" + id);
        const addButton = document.getElementById("add-" + id);

        if (stockElement) {
            if (stock === undefined || stock <= 0) {
                stockElement.innerText = "Out of Stock";
                stockElement.classList.add("out-of-stock");
            } else {
                stockElement.innerText = stock + " available";
                stockElement.classList.remove("out-of-stock");
            }
        }

        if (addButton) {
            addButton.disabled = stock === undefined || stock <= 0;
            addButton.innerHTML =
                (stock === undefined || stock <= 0)
                    ? "OUT OF STOCK"
                    : "ADD <span>+</span>";
        }
    });
}

// Increase or decrease food quantity from a button inside an item card
function changeItemQty(buttonElement, change) {
    const card = buttonElement.closest(".item");
    if (!card) {
        return;
    }

    const name = card.dataset.itemName;
    const price = Number(card.dataset.price);
    changeQty(name, price, change);
}

function changeQty(name, price, change) {
    if (!stockLoaded) {
        alert("Please wait. Loading food availability...");
        return;
    }

    const currentQty = cart[name]?.quantity || 0;
    const availableStock = stockData[name] || 0;

    if (change > 0 && currentQty + change > availableStock) {
        alert("Only " + availableStock + " units of " + name + " are available.");
        return;
    }

    if (!cart[name]) {
        cart[name] = {
            price: price,
            quantity: 0
        };
    }

    cart[name].quantity += change;

    if (cart[name].quantity <= 0) {
        delete cart[name];
    }

    updateCart();
}

function updateCart() {
    let totalItems = 0;
    let totalPrice = 0;

    getMenuCards().forEach(card => {
        const id = card.dataset.itemId;
        const name = card.dataset.itemName;
        const quantity = cart[name]?.quantity || 0;
        const addButton = document.getElementById("add-" + id);
        const controls = document.getElementById("controls-" + id);
        const qtySpan = document.getElementById("qty-" + id);

        if (qtySpan) {
            qtySpan.innerText = quantity;
        }

        if (addButton) {
            addButton.style.display = quantity > 0 ? "none" : "inline-block";
            addButton.disabled = !stockLoaded || (stockData[name] || 0) <= 0;
        }

        if (controls) {
            controls.style.display = quantity > 0 ? "flex" : "none";
            const buttons = controls.querySelectorAll("button");
            if (buttons.length >= 2) {
                buttons[1].disabled = !stockLoaded || quantity >= (stockData[name] || 0);
            }
        }
    });

    for (let name in cart) {
        totalItems += cart[name].quantity;
        totalPrice += cart[name].price * cart[name].quantity;
    }

    document.getElementById("cartCount").innerText =
        totalItems + (totalItems === 1 ? " item added" : " items added");

    document.getElementById("cartTotal").innerText =
        "Total: ₹" + totalPrice.toFixed(totalPrice % 1 === 0 ? 0 : 2);

    document.getElementById("cartBar").style.display =
        totalItems > 0 ? "flex" : "none";

    if (document.getElementById("cartModal")?.classList.contains("open")) {
        if (totalItems === 0) {
            closeCartModal();
        } else {
            renderCartModal();
        }
    }
}

function escapeHTML(value) {
    return String(value).replace(/[&<>"']/g, ch => ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#39;"
    })[ch]);
}

function openCartModal() {
    const hasItems = Object.keys(cart).length > 0;
    if (!hasItems) {
        alert("Please add food items first!");
        return;
    }

    document.getElementById("checkoutError").style.display = "none";
    renderCartModal();
    updatePaymentExtraInfo();
    document.getElementById("cartModal").classList.add("open");
}

function closeCartModal() {
    document.getElementById("cartModal").classList.remove("open");
}

function renderCartModal() {
    const container = document.getElementById("modalCartItems");
    let subtotal = 0;

    const rowsHtml = Object.entries(cart).map(([name, item]) => {
        const lineTotal = item.price * item.quantity;
        subtotal += lineTotal;
        const safeName = escapeHTML(name);

        return `
            <div class="cart-item-row">
                <div class="cart-item-info">
                    <strong>${safeName}</strong>
                    <span>₹${item.price.toFixed(2)} × ${item.quantity} = ₹${lineTotal.toFixed(2)}</span>
                </div>
                <div class="cart-item-controls">
                    <button type="button" data-item="${safeName}" onclick="changeQty(this.dataset.item, ${item.price}, -1)">−</button>
                    <span>${item.quantity}</span>
                    <button type="button" data-item="${safeName}" onclick="changeQty(this.dataset.item, ${item.price}, 1)">+</button>
                </div>
            </div>
        `;
    }).join("");

    container.innerHTML = rowsHtml;

    const gstRate = Number(document.body.dataset.gstRate || 5);
    const gstAmount = subtotal * gstRate / 100;
    const grandTotal = subtotal + gstAmount;

    document.getElementById("modalSubtotal").innerText = "₹" + subtotal.toFixed(2);
    document.getElementById("modalGst").innerText = "₹" + gstAmount.toFixed(2);
    document.getElementById("modalGrandTotal").innerText = "₹" + grandTotal.toFixed(2);

    const placeBtn = document.getElementById("placeOrderBtn");
    if (placeBtn) {
        placeBtn.innerText =
            selectedPaymentMethod === "Cash / Counter"
                ? `Place Order (₹${grandTotal.toFixed(2)}) →`
                : `Pay ₹${grandTotal.toFixed(2)} & Place Order →`;
    }
}

function selectPaymentMethod(method, buttonEl) {
    selectedPaymentMethod = method;

    document.querySelectorAll(".payment-option").forEach(btn => {
        btn.classList.remove("selected");
    });
    if (buttonEl) {
        buttonEl.classList.add("selected");
    }

    updatePaymentExtraInfo();
    renderCartModal();
}

function updatePaymentExtraInfo() {
    const box = document.getElementById("paymentExtraInfo");
    const upiId = document.body.dataset.upiId || "foodies@upi";

    if (selectedPaymentMethod === "UPI") {
        box.innerHTML = `
            <strong>UPI Instant Pay:</strong> Pay directly to <code>${escapeHTML(upiId)}</code>.
            Clicking <strong>Pay &amp; Place Order</strong> confirms your UPI payment and marks your order <strong>Paid</strong> for the kitchen.
        `;
    } else if (selectedPaymentMethod === "Card") {
        box.innerHTML = `
            <div style="display:grid; gap:8px;">
                <strong>Card Payment Details (Demo Checkout)</strong>
                <input type="text" id="cardNumberInput" class="form-input" maxlength="19" placeholder="Card Number (e.g. 4242 •••• •••• 4242)">
                <div style="display:grid; grid-template-columns: 1fr 1fr; gap:8px;">
                    <input type="text" id="cardExpiryInput" class="form-input" maxlength="5" placeholder="MM/YY">
                    <input type="password" id="cardCvvInput" class="form-input" maxlength="4" placeholder="CVV">
                </div>
            </div>
        `;
    } else {
        box.innerHTML = `
            <strong>Pay at Counter:</strong> Your order will be marked <strong>Unpaid</strong>. You can settle the bill in cash or UPI at the counter after your meal.
        `;
    }
}

function showCheckoutError(msg) {
    const errEl = document.getElementById("checkoutError");
    errEl.innerText = msg;
    errEl.style.display = "block";
}

// Only place order when user clicks "Place Order" inside the Cart modal
async function placeOrder() {
    const items = Object.entries(cart).map(([name, item]) => ({
        name: name,
        quantity: item.quantity
    }));

    if (!items.length) {
        showCheckoutError("Your cart is empty.");
        return;
    }

    const tablePin = (document.getElementById("checkoutTablePin").value || "").trim();
    if (!/^\d{4}$/.test(tablePin)) {
        showCheckoutError("Please enter the 4-digit Table PIN shown on your table QR stand.");
        return;
    }

    if (selectedPaymentMethod === "Card") {
        const cardDigits = (document.getElementById("cardNumberInput")?.value || "").replace(/\D/g, "");
        if (cardDigits.length < 12) {
            showCheckoutError("Please enter a valid card number (at least 12 digits) or choose UPI / Cash.");
            return;
        }
    }

    const btn = document.getElementById("placeOrderBtn");
    btn.disabled = true;
    btn.innerText = "Placing order...";
    document.getElementById("checkoutError").style.display = "none";

    const table = document.body.dataset.table;
    const restaurant = getRestaurantSlug();

    try {
        const response = await fetch("/api/orders", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                restaurant: restaurant,
                table: table,
                table_pin: tablePin,
                payment_method: selectedPaymentMethod,
                items: items
            })
        });

        const result = await response.json();

        if (!response.ok) {
            throw new Error(result.error || "Order failed");
        }

        window.location.href = `/order-confirmation/${result.order_id}`;

    } catch (error) {
        showCheckoutError(error.message);
        await loadMenuStock();
        renderCartModal();
    } finally {
        btn.disabled = false;
        renderCartModal();
    }
}

// Load stock when customer menu opens
loadMenuStock();


async function callWaiter() {
    const table = document.body.dataset.table;
    const restaurant = getRestaurantSlug();
    const message = document.getElementById("waiterMessage");

    try {
        const response = await fetch("/api/waiter-call", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                restaurant: restaurant,
                table: table,
                message: "Customer needs assistance"
            })
        });

        const result = await response.json();

        if (!response.ok) {
            throw new Error(result.error || "Request failed");
        }

        message.innerText = "✅ Waiter has been notified!";
        message.style.color = "green";

    } catch (error) {
        message.innerText = "❌ " + error.message;
        message.style.color = "red";
    }
}


async function copyWifiPassword() {
    const password = document.getElementById("wifiPassword").innerText;
    const message = document.getElementById("wifiMessage");

    try {
        await navigator.clipboard.writeText(password);
        message.innerText = "✅ Wi-Fi password copied!";
    } catch (error) {
        message.innerText = "Unable to copy password.";
    }
}

function filterCategory(category, button) {
    document.querySelectorAll(".category-row .category").forEach(pill => {
        pill.classList.remove("active");
    });

    if (button) {
        button.classList.add("active");
    }

    const items = getMenuCards();
    let visibleCount = 0;

    items.forEach(item => {
        const matches = category === "all" || item.dataset.category === category;
        item.style.display = matches ? "" : "none";
        if (matches) {
            visibleCount++;
        }
    });

    const countBadge = document.querySelector(".menu-count");
    if (countBadge) {
        countBadge.textContent = visibleCount + (visibleCount === 1 ? " ITEM" : " ITEMS");
    }
}

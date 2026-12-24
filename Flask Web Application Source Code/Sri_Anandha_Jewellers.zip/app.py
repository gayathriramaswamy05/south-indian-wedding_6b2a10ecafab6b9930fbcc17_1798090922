import os
from flask import Flask, render_template, request, redirect, url_for, session, jsonify
import boto3
import uuid
from datetime import datetime
from decimal import Decimal
from werkzeug.security import generate_password_hash, check_password_hash
dynamodb = boto3.resource("dynamodb", region_name="ap-south-1")
orders_table = dynamodb.Table("orders")
users_table = dynamodb.Table("users")
sns = boto3.client("sns", region_name="ap-south-1")
SNS_TOPIC_ARN = "arn:aws:sns:ap-south-1:367651712947:JewelleryOrderNotification"


app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY")


# Sample product data (traditional South Indian jewellery)
PRODUCTS = [
    {
        "id": 1,
        "name": "Temple Gold Necklace Set",
        "category": "necklace",
        "price": 85000,
        "description": "Exquisite 22K gold temple necklace with pendant and matching earrings. Handcrafted with traditional South Indian temple motifs.",
        "image": "images/temple-necklace.jpg",
        "purity": "22K",
        "weight": "45g",
        "in_stock": True
    },
    {
        "id": 2,
        "name": "Kasu Mala (Gold Coin Mala)",
        "category": "necklace",
        "price": 62000,
        "description": "Traditional Kasu Mala with 22K gold coins. A classic bridal jewellery piece from South India.",
        "image": "images/kasu-mala.jpg",
        "purity": "22K",
        "weight": "38g",
        "in_stock": True
    },
    {
        "id": 3,
        "name": "Mango Mala with Emerald",
        "category": "necklace",
        "price": 78000,
        "description": "Traditional Mango Mala (Maanga Malai) with emerald studded pendants. Perfect for weddings and festivals.",
        "image": "images/mango-mala.jpg",
        "purity": "22K",
        "weight": "42g",
        "in_stock": True
    },
    {
        "id": 4,
        "name": "Temple Jhumka Earrings",
        "category": "earrings",
        "price": 25000,
        "description": "Traditional temple jhumka earrings in 22K gold with intricate craftsmanship.",
        "image": "images/temple-jhumkas.jpg",
        "purity": "22K",
        "weight": "12g",
        "in_stock": True
    },
    {
        "id": 5,
        "name": "Gold Bangles Set",
        "category": "bangles",
        "price": 45000,
        "description": "Set of 8 traditional gold bangles with temple design. 22K purity hallmarked.",
        "image": "images/gold-bangles.jpg",
        "purity": "22K",
        "weight": "28g",
        "in_stock": True
    },
    {
        "id": 6,
        "name": "Oddiyanam (Waist Belt)",
        "category": "waist_belt",
        "price": 95000,
        "description": "Traditional South Indian Oddiyanam waist belt in 22K gold with peacock motif centrepiece.",
        "image": "images/oddiyanam.jpg",
        "purity": "22K",
        "weight": "60g",
        "in_stock": True
    },
    {
        "id": 7,
        "name": "Vanki (Armlet)",
        "category": "armlet",
        "price": 32000,
        "description": "Traditional V-shaped Vanki armlet in 22K gold with serpent motif design.",
        "image": "images/vanki.jpg",
        "purity": "22K",
        "weight": "18g",
        "in_stock": True
    },
    {
        "id": 8,
        "name": "Nethi Chutti (Maang Tikka)",
        "category": "head_ornament",
        "price": 18000,
        "description": "Traditional Nethi Chutti forehead ornament in 22K gold for bridal wear.",
        "image": "images/nethi-chutti.jpg",
        "purity": "22K",
        "weight": "8g",
        "in_stock": True
    }
]


def get_cart():
    return session.get("cart", [])


def save_cart(cart):
    session["cart"] = cart


def get_wishlist():
    return session.get("wishlist", [])


def save_wishlist(wishlist):
    session["wishlist"] = wishlist

@app.route("/")
def home():
    featured = PRODUCTS[:4]
    return render_template("index.html", products=featured)


@app.route("/collections")
def collections():
    category = request.args.get("category", "")
    search = request.args.get("search", "").lower()
    filtered = PRODUCTS
    if category:
        filtered = [p for p in PRODUCTS if p["category"] == category]
    if search:
        filtered = [p for p in filtered if search in p["name"].lower() or search in p["description"].lower()]
    categories = sorted(set(p["category"] for p in PRODUCTS))
    return render_template("collections.html", products=filtered, categories=categories, selected=category, search=search)


@app.route("/product/<int:product_id>")
def product_detail(product_id):
    product = next((p for p in PRODUCTS if p["id"] == product_id), None)
    if not product:
        return "Product not found", 404
    return render_template("product_detail.html", product=product)


@app.route("/cart")
def cart():
    cart_items = get_cart()
    cart_products = []
    total = 0
    for item in cart_items:
        product = next((p for p in PRODUCTS if p["id"] == item["id"]), None)
        if product:
            cart_products.append({**product, "quantity": item.get("quantity", 1)})
            total += product["price"] * item.get("quantity", 1)
    return render_template("cart.html", products=cart_products, total=total)


@app.route("/wishlist")
def wishlist():
    wishlist_ids = get_wishlist()
    wishlist_products = [p for p in PRODUCTS if p["id"] in wishlist_ids]
    return render_template("wishlist.html", products=wishlist_products)


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        print("LOGIN POST RECEIVED")
        password = request.form.get("password", "")
        result = users_table.scan(
            FilterExpression=__import__("boto3").dynamodb.conditions.Attr("email").eq(email)
        )
        user = next(iter(result.get("Items", [])), None)
        if user and check_password_hash(user["password_hash"], password):
            session["user"] = {
                "user_id": user["user_id"],
                "full_name": user["full_name"],
                "email": user["email"]
            }
            return redirect("/")
        return "Invalid email or password", 401
    return render_template("login.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        print("LOGIN POST RECEIVED")
        phone = request.form.get("phone", "").strip()
        password = request.form.get("password", "")
        if not all([full_name, email, phone, password]):
            return "Please fill all fields", 400
        existing = users_table.scan(FilterExpression=__import__("boto3").dynamodb.conditions.Attr("email").eq(email)).get("Items", [])
        if existing:
            return "Email already registered. Please sign in.", 409
        user_id = str(uuid.uuid4())
        users_table.put_item(Item={"user_id": user_id, "full_name": full_name, "email": email, "phone": phone, "password_hash": generate_password_hash(password)})
        session["user"] = {"user_id": user_id, "full_name": full_name, "email": email}
        return redirect("/")
    return render_template("register.html")


@app.route("/checkout", methods=["GET", "POST"])
def checkout():
    if not session.get("user"):
        return redirect(url_for("login"))
    cart_items = get_cart()
    cart_products = []
    total = 0
    for item in cart_items:
        product = next((p for p in PRODUCTS if p["id"] == item["id"]), None)
        if product:
            cart_products.append({**product, "quantity": item.get("quantity", 1)})
            total += product["price"] * item.get("quantity", 1)
    return render_template("checkout.html", products=cart_products, total=total)

# Cart API endpoints
@app.route("/api/cart/add", methods=["POST"])
def api_cart_add():
    data = request.get_json()
    product_id = data.get("product_id")
    quantity = data.get("quantity", 1)
    cart = get_cart()
    for item in cart:
        if item["id"] == product_id:
            item["quantity"] = item.get("quantity", 1) + quantity
            save_cart(cart)
            return jsonify({"success": True, "cart": cart})
    cart.append({"id": product_id, "quantity": quantity})
    save_cart(cart)
    return jsonify({"success": True, "cart": cart})


@app.route("/api/cart/remove", methods=["POST"])
def api_cart_remove():
    data = request.get_json()
    product_id = data.get("product_id")
    cart = get_cart()
    cart = [item for item in cart if item["id"] != product_id]
    save_cart(cart)
    return jsonify({"success": True, "cart": cart})


@app.route("/api/wishlist/toggle", methods=["POST"])
def api_wishlist_toggle():
    data = request.get_json()
    product_id = data.get("product_id")
    wishlist = get_wishlist()
    if product_id in wishlist:
        wishlist.remove(product_id)
        save_wishlist(wishlist)
        return jsonify({"success": True, "in_wishlist": False})
    wishlist.append(product_id)
    save_wishlist(wishlist)
    return jsonify({"success": True, "in_wishlist": True})


@app.route("/api/cart/count")
def api_cart_count():
    cart = get_cart()
    return jsonify({"count": sum(item.get("quantity", 1) for item in cart)})


@app.route("/api/wishlist/count")
def api_wishlist_count():
    wishlist = get_wishlist()
    return jsonify({"count": len(wishlist)})


@app.route("/admin")
def admin():
    return render_template("admin_dashboard.html", products=PRODUCTS)


def generate_coupon():
    import random
    import string
    # Generate unique 8-character coupon code
    coupon = ''.join(random.choices(string.ascii_uppercase + string.digits, k=8))
    return coupon


@app.route("/quiz")
def quiz():
    if "quiz_attempts" not in session:
        session["quiz_attempts"] = 0
    if "quiz_score" not in session:
        session["quiz_score"] = 0
    if "quiz_coupon" not in session:
        session["quiz_coupon"] = None
    if "quiz_completed" not in session:
        session["quiz_completed"] = False
    
    # If quiz already completed and no coupon generated, generate one
    if session["quiz_completed"] and not session["quiz_coupon"]:
        session["quiz_coupon"] = generate_coupon()
    
    return render_template("quiz.html", question=quiz_questions[0], question_number=1, total=len(quiz_questions))


@app.route("/quiz/answer", methods=["POST"])
def quiz_answer():
    selected_option = request.form.get("option")
    current_question = int(request.form.get("question_number", 1))
    
    # Initialize score if not set
    if "quiz_score" not in session:
        session["quiz_score"] = 0
    
    # Get current question data
    q = quiz_questions[current_question - 1]
    
    # Check if answer is correct
    is_correct = selected_option is not None and int(selected_option) == q["correct"]
    if is_correct:
        session["quiz_score"] += 1
    
    # Move to next question or complete
    next_question = current_question + 1
    
    if next_question > len(quiz_questions):
        # Quiz completed
        session["quiz_completed"] = True
        if session["quiz_score"] >= 7:
            session["quiz_coupon"] = generate_coupon()
        return render_template("quiz_result.html", score=session["quiz_score"], 
                             total=len(quiz_questions), coupon=session["quiz_coupon"],
                             passed=session["quiz_score"] >= 7)
    else:
        return render_template("quiz.html", question=quiz_questions[next_question - 1],
                             question_number=next_question, total=len(quiz_questions),
                             previous_was_correct=is_correct)




if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)


# Jewellery Quiz Questions
quiz_questions = [
    {
        "question": "Which South Indian jewellery form features a temple-shaped pendant?",
        "options": ["Mango Mala", "Kasu Mala", "Vanki", "Nethi Chutti"],
        "correct": 2
    },
    {
        "question": "What is the typical gold purity used in traditional South Indian temple jewellery?",
        "options": ["18K", "20K", "22K", "24K"],
        "correct": 2
    },
    {
        "question": "Which jewellery piece is also known as 'Oddiyanam'?",
        "options": ["Waist belt", "Armlet", "Necklace", "Earrings"],
        "correct": 0
    },
    {
        "question": "In a Kasu Mala, what type of elements are featured?",
        "options": ["Gemstone pendants", "Gold coins", "Flower shapes", "Leaf motifs"],
        "correct": 1
    },
    {
        "question": "Which direction does the peacock motif typically face on a Vanki armlet?",
        "options": ["Left", "Right", "Upward", "Downward"],
        "correct": 2
    },
    {
        "question": "What is the central motif of a Mango Mala (Maanga Malai)?",
        "options": ["Peacock", "Mango fruit", "Temple tower", "Snake"],
        "correct": 1
    },
    {
        "question": "Which jewellery piece is worn on the forehead during bridal ceremonies?",
        "options": ["Nethi Chutti", "Oddiyanam", "Vanki", "Casu Mala"],
        "correct": 0
    },
    {
        "question": "What metal purity hallmark is standard for authentic South Indian temple jewellery?",
        "options": ["18K", "20K", "22K", "24K"],
        "correct": 2
    },
    {
        "question": "Which of the following is NOT a traditional South Indian jewellery category?",
        "options": ["Necklace", "Bangle", "Ring", "Waist belt"],
        "correct": 2
    },
    {
        "question": "What distinctive feature identifies a Temple Jewellery piece?",
        "options": ["Gold coins", "Temple-shaped motifs", "Diamonds", "Pearls"],
        "correct": 1
    }
]
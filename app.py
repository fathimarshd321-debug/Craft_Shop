from flask import Flask, render_template, request, redirect, session, url_for
from flask_sqlalchemy import SQLAlchemy

app = Flask(__name__)
app.secret_key = "craftshopsecret"

# ------------------------------
# DATABASE SETUP
# ------------------------------
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///craftshop.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)

# ------------------------------
# MODELS
# ------------------------------
class User(db.Model):
    id       = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), unique=True, nullable=False)
    password = db.Column(db.String(100), nullable=False)
    role     = db.Column(db.String(20),  nullable=False)
    approved = db.Column(db.Boolean, default=False)

class Product(db.Model):
    id       = db.Column(db.Integer, primary_key=True)
    name     = db.Column(db.String(200), nullable=False)
    price    = db.Column(db.Float,       nullable=False)
    seller   = db.Column(db.String(100), nullable=False)
    category = db.Column(db.String(100), default="General")

# ------------------------------
# CREATE TABLES + DEFAULT USERS
# ------------------------------
with app.app_context():
    db.create_all()
    if not User.query.filter_by(username="admin").first():
        db.session.add(User(username="admin",   password="1234", role="admin",   approved=True))
    if not User.query.filter_by(username="artisan").first():
        db.session.add(User(username="artisan", password="1234", role="artisan", approved=True))
    if not User.query.filter_by(username="user").first():
        db.session.add(User(username="user",    password="1234", role="user",    approved=True))
    db.session.commit()

# ------------------------------
# HOME
# ------------------------------
@app.route("/")
def home():
    return render_template("index.html")

# ------------------------------
# REGISTER
# ------------------------------
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")
        role     = request.form.get("role")

        existing = User.query.filter_by(username=username).first()
        if existing:
            return render_template("register.html", error="Username already taken!")

        approved = False if role == "artisan" else True
        db.session.add(User(username=username, password=password, role=role, approved=approved))
        db.session.commit()
        return redirect(url_for("login"))

    return render_template("register.html")

# ------------------------------
# LOGIN
# ------------------------------
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")
        role     = request.form.get("role")

        user = User.query.filter_by(
            username=username,
            password=password,
            role=role
        ).first()

        if user:
            if user.role == "artisan" and not user.approved:
                return render_template("login.html", error="Your account is pending admin approval!")
            session["role"]     = user.role
            session["username"] = user.username
            if user.role == "admin":
                return redirect(url_for("admin_dashboard"))
            elif user.role == "artisan":
                return redirect(url_for("artisan_dashboard"))
            else:
                return redirect(url_for("user_dashboard"))
        else:
            return render_template("login.html", error="Invalid Credentials")

    return render_template("login.html")

# ------------------------------
# LOGOUT
# ------------------------------
@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

# ------------------------------
# ADMIN DASHBOARD
# ------------------------------
@app.route("/admin")
def admin_dashboard():
    if session.get("role") != "admin":
        return redirect(url_for("login"))

    section   = request.args.get("section", "overview")
    products  = Product.query.all()
    users     = User.query.filter_by(role="user").all()
    sellers   = User.query.filter_by(role="artisan").all()
    pending   = User.query.filter_by(role="artisan", approved=False).all()

    return render_template("admin.html",
                           username=session.get("username"),
                           products=products,
                           users=users,
                           sellers=sellers,
                           pending=pending,
                           section=section)

# ------------------------------
# DELETE PRODUCT
# ------------------------------
@app.route("/delete/<int:product_id>")
def delete_product(product_id):
    if session.get("role") != "admin":
        return redirect(url_for("login"))
    product = Product.query.get(product_id)
    if product:
        db.session.delete(product)
        db.session.commit()
    return redirect(url_for("admin_dashboard", section="products"))

# ------------------------------
# APPROVE SELLER
# ------------------------------
@app.route("/approve/<int:user_id>")
def approve_artisan(user_id):
    if session.get("role") != "admin":
        return redirect(url_for("login"))
    user = User.query.get(user_id)
    if user:
        user.approved = True
        db.session.commit()
    return redirect(url_for("admin_dashboard", section="sellers"))

# ------------------------------
# REJECT SELLER
# ------------------------------
@app.route("/reject/<int:user_id>")
def reject_artisan(user_id):
    if session.get("role") != "admin":
        return redirect(url_for("login"))
    user = User.query.get(user_id)
    if user:
        db.session.delete(user)
        db.session.commit()
    return redirect(url_for("admin_dashboard", section="sellers"))

# ------------------------------
# REMOVE USER
# ------------------------------
@app.route("/remove_user/<int:user_id>")
def remove_user(user_id):
    if session.get("role") != "admin":
        return redirect(url_for("login"))
    user = User.query.get(user_id)
    if user:
        db.session.delete(user)
        db.session.commit()
    return redirect(url_for("admin_dashboard", section="users"))

# ------------------------------
# ARTISAN DASHBOARD
# ------------------------------
@app.route("/artisan", methods=["GET", "POST"])
def artisan_dashboard():
    if session.get("role") != "artisan":
        return redirect(url_for("login"))

    if request.method == "POST":
        name     = request.form.get("name")
        price    = request.form.get("price")
        category = request.form.get("category")

        if not name or not price:
            return render_template("seller.html",
                                   error="All fields required",
                                   username=session.get("username"))
        try:
            db.session.add(Product(
                name=name,
                price=float(price),
                seller=session.get("username"),
                category=category
            ))
            db.session.commit()
            return redirect(url_for("product_list"))
        except ValueError:
            return render_template("seller.html",
                                   error="Invalid price",
                                   username=session.get("username"))

    return render_template("seller.html", username=session.get("username"))

# ------------------------------
# USER DASHBOARD
# ------------------------------
@app.route("/user")
def user_dashboard():
    if session.get("role") != "user":
        return redirect(url_for("login"))
    return render_template("index.html", username=session.get("username"))

# ------------------------------
# PRODUCT LIST
# ------------------------------
@app.route("/products")
def product_list():
    category = request.args.get("category")
    if category:
        products = Product.query.filter_by(category=category).all()
    else:
        products = Product.query.all()
    categories = db.session.query(Product.category).distinct().all()
    return render_template("products.html", products=products, categories=categories)

# ------------------------------
# ADD TO CART
# ------------------------------
@app.route("/add_to_cart/<int:product_id>")
def add_to_cart(product_id):
    if session.get("role") != "user":
        return redirect(url_for("login"))
    product = Product.query.get(product_id)
    if product:
        if "cart" not in session:
            session["cart"] = []
        session["cart"].append({
            "id":     product.id,
            "name":   product.name,
            "price":  product.price,
            "seller": product.seller
        })
        session.modified = True
    return redirect(url_for("cart"))

# ------------------------------
# REMOVE FROM CART
# ------------------------------
@app.route("/remove_from_cart/<int:index>")
def remove_from_cart(index):
    if session.get("role") != "user":
        return redirect(url_for("login"))
    cart = session.get("cart", [])
    if 0 <= index < len(cart):
        cart.pop(index)
        session["cart"] = cart
        session.modified = True
    return redirect(url_for("cart"))

# ------------------------------
# VIEW CART
# ------------------------------
@app.route("/cart")
def cart():
    if session.get("role") != "user":
        return redirect(url_for("login"))
    cart_items = session.get("cart", [])
    total = sum(item["price"] for item in cart_items)
    return render_template("cart.html", cart_items=cart_items, total=total)

# ------------------------------
# CHECKOUT
# ------------------------------
@app.route("/checkout")
def checkout():
    if session.get("role") != "user":
        return redirect(url_for("login"))
    session.pop("cart", None)
    return redirect(url_for("home"))

# ------------------------------
# RUN
# ------------------------------
if __name__ == "__main__":
    app.run(debug=True)
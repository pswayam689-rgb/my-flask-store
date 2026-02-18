from flask import Flask, render_template
from flask_sqlalchemy import SQLAlchemy # Import the database tool
from flask import session, redirect, url_for
from flask import request
from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
from flask_mail import Mail, Message
import random



app = Flask(__name__)

# This creates a local database file named 'store.db'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///store.db'
app.config['SECRET_KEY'] = 'your_super_secret_key_here'
app.config['MAIL_SERVER'] = 'smtp.gmail.com'
app.config['MAIL_PORT'] = 587
app.config['MAIL_USE_TLS'] = True
app.config['MAIL_USERNAME'] = 'dhruvesh1298@gmail.com'
app.config['MAIL_PASSWORD'] = 'frpbkyukzvpqwoca'
mail = Mail(app)
db = SQLAlchemy(app)

# Define what a Product looks like in our database
class Product(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    price = db.Column(db.Float, nullable=False)
    description = db.Column(db.Text)
    image_url = db.Column(db.String(500), nullable=True, default="https://via.placeholder.com/150")
    category = db.Column(db.String(50), nullable=False, default="General")

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(200), nullable=False)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)
    
class Order(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    product_names = db.Column(db.Text, nullable=False) # Store as a comma-separated string
    total_price = db.Column(db.Float, nullable=False)
    date_ordered = db.Column(db.DateTime, default=db.func.current_timestamp())

    # Create a link back to the User model
    user = db.relationship('User', backref=db.backref('orders', lazy=True))


# We will create the actual database file in the next step
@app.route('/')
def home():
    # This fetches all products from your store.db
    all_products = Product.query.all()
    return render_template('index.html', products=all_products)

@app.route('/product/<int:product_id>')
def product_detail(product_id):
    # This looks for the specific product by its ID
    product = Product.query.get_or_404(product_id)
    return render_template('product.html', product=product)

@app.route('/add_to_cart/<int:product_id>')
def add_to_cart(product_id):
    # Initialize the cart in the session if it doesn't exist
    if 'cart' not in session:
        session['cart'] = []
    
    # Add the product ID to the cart list
    cart = session['cart']
    cart.append(product_id)
    session['cart'] = cart # Re-save the list to the session
    flash("Item added to your cart! 🛒", "success")
    return redirect(url_for('home'))

@app.route('/cart')
def view_cart():
    cart_ids = session.get('cart', [])
    
    # We only keep the product if it actually exists in the database
    cart_products = []
    for p_id in cart_ids:
        product = Product.query.get(p_id)
        if product:
            cart_products.append(product)
            
    total_price = sum(item.price for item in cart_products)
    return render_template('cart.html', products=cart_products, total=total_price)

@app.route('/remove_from_cart/<int:product_id>')
def remove_from_cart(product_id):
    cart = session.get('cart', [])
    if product_id in cart:
        cart.remove(product_id)
        session['cart'] = cart  # Save the updated list back to the session
    
    return redirect(url_for('view_cart'))

@app.route('/clear_cart')
def clear_cart():
    session.pop('cart', None) # This removes the 'cart' key entirely
    return redirect(url_for('view_cart'))

@app.route('/admin', methods=['GET', 'POST'])
def admin():
    if session.get('username') != 'admin':
        return redirect(url_for('home'))

    if request.method == 'POST':
        name = request.form.get('name')
        price = request.form.get('price')
        description = request.form.get('description')
        image_url = request.form.get('image_url')
        
        # ADD THIS LINE to get the category from the form
        category = request.form.get('category')

        # Add 'category' into the Product creator
        new_product = Product(
            name=name, 
            price=float(price), 
            description=description, 
            image_url=image_url,
            category=category # Save it here
        )
        
        db.session.add(new_product)
        db.session.commit()
        flash("Product added successfully!", "success")
        return redirect(url_for('home'))

    return render_template('admin.html')

@app.route('/delete_product/<int:product_id>')
def delete_product(product_id):
    product = Product.query.get_or_404(product_id)
    db.session.delete(product)
    db.session.commit()
    return redirect(url_for('admin')) # Go back to admin to see the updated list

@app.route('/search')
def search():
    # Grab the search term 'q' from the URL parameters
    query = request.args.get('q')
    
    # Search for products where the name contains the query (case-insensitive)
    results = Product.query.filter(Product.name.icontains(query)).all()
    
    return render_template('index.html', products=results, search_query=query)

@app.route('/checkout', methods=['GET', 'POST'])
def checkout():
    if 'user_id' not in session:
        flash("Please login to complete your purchase.", "info")
        return redirect(url_for('login'))

    cart_ids = session.get('cart', [])
    products = [Product.query.get(p_id) for p_id in cart_ids if Product.query.get(p_id)]
    total = sum(p.price for p in products)

    if request.method == 'POST':
        # Create a string list of product names
        names = ", ".join([p.name for p in products])
        
        new_order = Order(
            user_id=session['user_id'],
            product_names=names,
            total_price=total
        )
        
        db.session.add(new_order)
        db.session.commit()
        
        session.pop('cart', None)
        flash("Order placed successfully! Check your history.", "success")
        return redirect(url_for('order_history'))

    return render_template('checkout.html', products=products, total=total)

@app.route('/category/<string:cat_name>')
def filter_category(cat_name):
    # Fetch only products matching the selected category
    results = Product.query.filter_by(category=cat_name).all()
    return render_template('index.html', products=results, current_category=cat_name)
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        email = request.form.get('email')
        
        # CHECK IF USER EXISTS FIRST
        existing_user = User.query.filter_by(email=email).first()
        if existing_user:
            flash("This email is already registered. Please login.", "warning")
            return redirect(url_for('login'))

        # ... rest of your OTP logic ...
        otp = str(random.randint(100000, 999999))
        session['otp'] = otp
        session['temp_user'] = {
            'username': request.form.get('username'),
            'email': email,
            'password': request.form.get('password')
        }
        
        print(f"\nOTP FOR {email}: {otp}\n")
        return redirect(url_for('verify_otp'))
        
    return render_template('register.html')
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        user = User.query.filter_by(username=username).first()
        
        if user and user.check_password(password):
            session['user_id'] = user.id
            session['username'] = user.username
            flash(f'Welcome back, {user.username}!', 'success')
            return redirect(url_for('home'))
        else:
            flash('Login failed. Check your username and password.', 'danger')
            
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.pop('user_id', None)
    session.pop('username', None)
    flash('You have been logged out.', 'info')
    return redirect(url_for('home'))

@app.route('/orders')
def order_history():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    # Fetch orders belonging only to the logged-in user
    user_orders = Order.query.filter_by(user_id=session['user_id']).order_by(Order.date_ordered.desc()).all()
    return render_template('orders.html', orders=user_orders)

@app.route('/admin/dashboard')
def admin_dashboard():
    # Basic Security Check: You can improve this by checking for an 'admin' role
    
    if session.get('username') != 'admin':
        flash("Access denied. Admin only.", "danger")
        return redirect(url_for('home'))

    all_orders = Order.query.order_by(Order.date_ordered.desc()).all()
    total_revenue = sum(order.total_price for order in all_orders)
    total_customers = User.query.count()

    return render_template('admin_dashboard.html', 
                           orders=all_orders, 
                           revenue=total_revenue, 
                           customers=total_customers)

@app.route('/profile')
def profile():
    if 'user_id' not in session:
        flash("Please login to view your profile.", "info")
        return redirect(url_for('login'))
    
    # Fetch user data and their order count
    user = User.query.get(session['user_id'])
    order_count = Order.query.filter_by(user_id=user.id).count()
    
    return render_template('profile.html', user=user, order_count=order_count)

@app.route('/verify', methods=['GET', 'POST'])
def verify_otp():
    if request.method == 'POST':
        user_input = request.form.get('otp')
        if user_input == session.get('otp'):
            # Correct OTP - Save user to DB
            user_data = session.get('temp_user')
            new_user = User(username=user_data['username'], email=user_data['email'])
            new_user.set_password(user_data['password'])
            db.session.add(new_user)
            db.session.commit()
            
            # Log them in
            session['user_id'] = new_user.id
            session['username'] = new_user.username
            
            return redirect(url_for('home')) # This should take you home!
        else:
            flash("Wrong OTP!", "danger")
    return render_template('verify.html')

if __name__ == "__main__":
    app.run(debug=True)
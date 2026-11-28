import os, sqlite3
from flask import Flask, request, redirect, render_template_string

app = Flask(__name__)
from school import school
app.register_blueprint(school)
DB = os.path.join(os.path.dirname(__file__), "shop.db")

def db():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn

PAGE = """
<!doctype html>
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Shop Tracker</title>
<body style="font-family:sans-serif;max-width:600px;margin:auto;padding:12px">
<h2>Shop Tracker</h2>
{% if msg %}<p style="color:#b00">{{ msg }}</p>{% endif %}

<h3>Add product</h3>
<form method="post" action="{{ request.script_root }}/add">
  <input name="name" placeholder="Name" required>
  <input name="price" type="number" step="0.01" placeholder="Price" required>
  <input name="stock" type="number" placeholder="Stock" required>
  <button>Add</button>
</form>

<h3>Record sale</h3>
<form method="post" action="{{ request.script_root }}/sell">
  <select name="product_id">
    {% for p in products %}<option value="{{ p.id }}">{{ p.name }}</option>{% endfor %}
  </select>
  <input name="quantity" type="number" min="1" placeholder="Qty" required>
  <button>Sell</button>
</form>

<h3>Stock</h3>
<table border="1" cellpadding="6" style="border-collapse:collapse;width:100%">
  <tr><th>Product</th><th>Price</th><th>Stock</th></tr>
  {% for p in products %}
  <tr><td>{{ p.name }}</td><td>{{ p.price }}</td><td>{{ p.stock }}</td></tr>
  {% endfor %}
</table>

<h3>Today's sales: {{ total }}</h3>
</body>
"""

@app.route("/")
def home():
    conn = db()
    products = conn.execute("SELECT * FROM products ORDER BY name").fetchall()
    total = conn.execute(
        "SELECT COALESCE(SUM(s.quantity * p.price), 0) FROM sales s "
        "JOIN products p ON p.id = s.product_id "
        "WHERE date(s.sold_at) = date('now')"
    ).fetchone()[0]
    conn.close()
    return render_template_string(PAGE, products=products, total=total,
                                  msg=request.args.get("msg"))

@app.route("/add", methods=["POST"])
def add():
    conn = db()
    conn.execute("INSERT INTO products (name, price, stock) VALUES (?, ?, ?)",
                 (request.form["name"], request.form["price"], request.form["stock"]))
    conn.commit()
    conn.close()
    return redirect(request.script_root + "/")

@app.route("/sell", methods=["POST"])
def sell():
    pid = request.form["product_id"]
    qty = int(request.form["quantity"])
    conn = db()
    p = conn.execute("SELECT stock FROM products WHERE id = ?", (pid,)).fetchone()
    if p is None or p["stock"] < qty:
        conn.close()
        return redirect(request.script_root + "/?msg=Not enough stock")
    conn.execute("INSERT INTO sales (product_id, quantity) VALUES (?, ?)", (pid, qty))
    conn.execute("UPDATE products SET stock = stock - ? WHERE id = ?", (qty, pid))
    conn.commit()
    conn.close()
    return redirect(request.script_root + "/")
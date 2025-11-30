#The main app
from flask import Flask, render_template, redirect, url_for

#Used to determine the post and get methods
from flask import request

#Local import for model
from model import db, User, Admin, Category, Product, Doctor, Appointment, Treatment

#Instance relative config is very important
app = Flask(__name__, instance_relative_config=True)

#Path to database
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///project.db"
# Site name for templates
app.config['SITE_NAME'] = 'HealthFusion 24x7'

#Why not instantiate app with db why not the other way around?
db.init_app(app)

#This creates the tables in the db
with app.app_context():
    db.create_all()
    # Ensure at least one admin exists programmatically
    if not Admin.query.first():
        db.session.add(Admin(username='admin', password='admin123'))
        db.session.commit()

# Inject site-wide variables into templates
@app.context_processor
def inject_site_name():
    return dict(SITE_NAME=app.config.get('SITE_NAME', 'HealthFusion'))

#First is the index route which gives a brief intro to website
#Along with the sign in option
@app.route('/', methods = ['POST', 'GET'])
def index():
    if request.method == "POST":
        
        #Bad Authentication
        users = User.query.all()    
        for user in users:
            if request.form["username"] == user.username and request.form["password"] == user.password:
                return render_template("login.html", products = Product.query.all(), product_count_negative=False)

        return render_template("index.html", again = True)        

    return render_template("index.html", again = False)

#Register the user first
#Registration page has to be same for all?
@app.route('/register', methods = ['GET', 'POST'])
def register():
    if request.method == "POST":
        users = User.query.all()

        for user in users:
            if user.username == request.form["username"]:
                return render_template("register.html", again = True)
        
        db.session.add(User(username = request.form["username"], password = request.form["password"], fname = request.form["fname"].lower(), lname = request.form["lname"].lower()))
        db.session.commit()

        return render_template("login.html", products = Product.query.all(), product_count_negative=False)
    
    return render_template("register.html", again = False)

@app.route('/login', methods=["POST"])
def login():
    if request.method == "POST":
        products = Product.query.all()
        
        (total, cart) = (0, {})

        #Product count cannot become negative
        for product in products:
            if product.pcount != 0 and request.form[str(product.pid)] != "" and product.pcount-int(request.form[str(product.pid)])<0:
                return render_template("login.html", products = Product.query.all(), product_count_negative=True)
            if product.pcount != 0 and request.form[str(product.pid)] != "":
                cart[product.pid] = [product.pname, int(request.form[str(product.pid)])*product.pprice]
                total += cart[product.pid][1]
        
        return render_template("cart.html", items_bought = cart, total_cost = total)


# --- Hospital-specific routes ---
@app.route('/doctors')
def doctors():
    docs = Doctor.query.all()
    return render_template('doctors.html', doctors=docs)


@app.route('/doctor/<int:did>', methods=['GET'])
def doctor_profile(did):
    doc = Doctor.query.filter_by(did=did).first()
    return render_template('doctor_profile.html', doctor=doc)


@app.route('/book/<int:did>', methods=['POST'])
def book(did):
    # Minimal booking flow: patient provides username, date and time
    pname = request.form.get('username')
    date = request.form.get('date')
    time = request.form.get('time')

    patient = User.query.filter_by(username=pname).first()
    if not patient:
        # redirect back with an error notice (simple approach)
        return render_template('doctor_profile.html', doctor=Doctor.query.filter_by(did=did).first(), message='Patient not found')

    # Prevent double booking: same doctor, same date & time
    exists = Appointment.query.filter_by(doctor_id=did, date=date, time=time).first()
    if exists:
        return render_template('doctor_profile.html', doctor=Doctor.query.filter_by(did=did).first(), message='Time slot already booked')

    appt = Appointment(date=date, time=time, status='Booked', patient_id=patient.uid, doctor_id=did)
    db.session.add(appt)
    db.session.commit()

    return redirect(url_for('my_appointments') + '?username=' + patient.username)


@app.route('/myappointments')
def my_appointments():
    username = request.args.get('username')
    if not username:
        return render_template('my_appointments.html', appointments=[], username=None)
    user = User.query.filter_by(username=username).first()
    if not user:
        return render_template('my_appointments.html', appointments=[], username=username, message='User not found')
    appts = Appointment.query.filter_by(patient_id=user.uid).all()
    return render_template('my_appointments.html', appointments=appts, username=username)


@app.route('/doctor/dashboard')
def doctor_dashboard():
    # doctor identifies by name param for simplicity
    name = request.args.get('doctorname')
    if not name:
        return render_template('doctor_dashboard.html', appointments=[], doctorname=None)
    doc = Doctor.query.filter(Doctor.name.ilike(name)).first()
    if not doc:
        return render_template('doctor_dashboard.html', appointments=[], doctorname=name, message='Doctor not found')
    appts = Appointment.query.filter_by(doctor_id=doc.did).all()
    # Annotate appointments with patient username for template convenience
    for a in appts:
        patient = User.query.filter_by(uid=a.patient_id).first()
        a.patient_name = patient.username if patient else str(a.patient_id)
    return render_template('doctor_dashboard.html', appointments=appts, doctorname=doc.name)


@app.route('/appointments/complete/<int:appt_id>', methods=['GET','POST'])
def complete_appointment(appt_id):
    appt = Appointment.query.filter_by(appt_id=appt_id).first()
    if not appt:
        return redirect(url_for('index'))
    if request.method == 'POST':
        # create treatment record
        diagnosis = request.form.get('diagnosis')
        prescription = request.form.get('prescription')
        notes = request.form.get('notes')
        tr = Treatment(appointment_id=appt.appt_id, diagnosis=diagnosis, prescription=prescription, notes=notes)
        appt.status = 'Completed'
        db.session.add(tr)
        db.session.commit()
        return redirect(url_for('doctor_dashboard') + '?doctorname=' + appt.doctor.name)

    return render_template('complete_appointment.html', appointment=appt)

@app.route('/admin', methods = ['GET', 'POST'])
def admin():
    if request.method == "POST":
        
        #Bad authentication
        admins = Admin.query.all()
        
        for admin in admins:
            if request.form["username"] == admin.username and request.form["password"] == admin.password:
                return render_template("adminlogin.html", products = Product.query.all(), categories = Category.query.all())

        return render_template("admin.html", again=True)

    return render_template("admin.html", again=False)

@app.route("/search", methods = ['GET', 'POST'])
def search():
    if request.method == "POST":
        if request.form["item"]=="product":
            products = Product.query.all()

            for product in products:
                if product.pname.lower() == request.form["itemname"].lower():
                    return render_template("found.html", is_product = True, product=True)

            return render_template("found.html", is_product = True, product=False)
        
        if request.form["item"]=="category":
            categories = Category.query.all()

            for category in categories:
                if category.cname.lower() == request.form["itemname"].lower():
                    return render_template("found.html", is_product = False, category=True)

            return render_template("found.html", is_product=False, category=False)
    
    return render_template("search.html")

@app.route("/category", methods = ['GET', 'POST'])
def category():
    if request.method == "POST":
        db.session.add(Category(cname = request.form["cname"]))
        db.session.commit()
    
    return render_template("category.html", categories = Category.query.all())

@app.route("/category/update/<int:category_id>", methods = ['GET', 'POST'])
def category_update(category_id):
    if request.method == "POST":

        #Create a new category
        new_cat = Category(cname = request.form["cname"])
        
        #Add the new category name
        db.session.add(new_cat)

        #Update products with the old category
        products = Product.query.all()

        for product in products:
            if product.pcid == category_id:
                db.session.add(Product(pname=product.pname, pcid=new_cat.cid, pcount=product.pcount))
                db.session.delete(product)

        #Delete the old category name
        db.session.delete(Category.query.filter_by(cid = category_id).first())

        #Do all the changes
        db.session.commit()

        return redirect(url_for("category"))

    return render_template("category_update.html", category = Category.query.filter_by(cid = category_id).first())

@app.route("/category/delete/<int:category_id>")
def category_delete(category_id):
    
    #Update products with the old category
    products = Product.query.all()

    for product in products:
        if product.pcid == category_id:
            db.session.add(Product(pname=product.pname, pcid=1, pcount=product.pcount, pprice=product.pprice))
            db.session.delete(product)

    db.session.delete(Category.query.filter_by(cid = category_id).first())
    db.session.commit()

    return redirect(url_for("category"))

@app.route("/product", methods = ["GET", "POST"])
def product():
    categories = Category.query.all()
    catd = {}
    for category in categories:
        catd[category.cid] = category.cname
    
    if request.method == "POST":
        #No negative product count and price
        product_count = int(request.form["pcount"])
        product_price = int(request.form["pprice"])

        if product_count<0 and product_price<0:
            return render_template("product.html", products = Product.query.all(), categorydict = catd, categories=Category.query.all(), was_price_negative=True, was_count_negative=True)

        if product_count < 0:
            return render_template("product.html", products = Product.query.all(), categorydict = catd, categories=Category.query.all(), was_price_negative=False, was_count_negative=True)

        if product_price < 0:
            return render_template("product.html", products = Product.query.all(), categorydict = catd, categories=Category.query.all(), was_price_negative=True, was_count_negative=False)

        db.session.add(Product(pname = request.form["pname"], pcid = request.form["pcid"], pcount = product_count, pprice = product_price))
        db.session.commit()

        return redirect(url_for("product"))
    
    return render_template("product.html", products = Product.query.all(), categorydict = catd, categories=Category.query.all(), was_price_negative=False, was_count_negative=False)

@app.route("/product/update/<int:product_id>", methods = ['GET', 'POST'])
def product_update(product_id):
    categories = Category.query.all()
    catd = {}
    for category in categories:
        catd[category.cid] = category.cname
    
    if request.method == "POST":

        update_product = Product.query.filter_by(pid = product_id).first()
        
        #ONLY UPDATE THE FIELDS THAT HAVE CHANGED
        if request.form["pname"] != "":
            update_product.pname = request.form["pname"]
        
        #Product price and count both are negative
        if request.form["pcount"] !="" and request.form["pprice"] != "" and int(request.form["pcount"]) < 0 and int(request.form["pprice"]) < 0:
            return render_template("product_update.html", product = Product.query.filter_by(pid=product_id).first(), categorydict = catd, categories=Category.query.all(), was_count_negative = True, was_price_negative = True, is_count_becoming_negative=False)

        #Also check if the count is positive
        if request.form["pcount"] !="":
            if int(request.form["pcount"]) > 0:
                if request.form["change_count"] == "add":
                    update_product.pcount += int(request.form["pcount"])
                elif (update_product.pcount-int(request.form["pcount"])) >= 0:
                    update_product.pcount -= int(request.form["pcount"])
                elif (update_product.pcount-int(request.form["pcount"])) < 0:
                    return render_template("product_update.html", product = Product.query.filter_by(pid=product_id).first(), categorydict = catd, categories=Category.query.all(), was_count_negative = False, was_price_negative = False, is_count_becoming_negative=True)
            else:
                return render_template("product_update.html", product = Product.query.filter_by(pid=product_id).first(), categorydict = catd, categories=Category.query.all(), was_count_negative = True, was_price_negative = False, is_count_becoming_negative=False)

        #Select option should be not "none"
        if update_product.pcid != request.form["change_category"] and request.form["change_category"] != "none":
            update_product.pcid = request.form["change_category"]

        #Also check if price is positive
        if request.form["pprice"] != "":
            if int(request.form["pprice"]) > 0:
                update_product.pprice = int(request.form["pprice"])
            else:            
                return render_template("product_update.html", product = Product.query.filter_by(pid=product_id).first(), categorydict = catd, categories=Category.query.all(), was_count_negative=False, was_price_negative=True, is_count_becoming_negative=False)

        db.session.commit()

        return redirect(url_for("product"))
    

    return render_template("product_update.html", product = Product.query.filter_by(pid=product_id).first(), categorydict = catd, categories=Category.query.all(), was_count_negative=False, was_price_negative=False, is_count_becoming_negative=False)

@app.route("/product/delete/<int:product_id>", methods = ["GET", "POST"])
def product_delete(product_id):
    db.session.delete(Product.query.filter_by(pid = product_id).first())
    db.session.commit()
    return redirect(url_for("product"))

@app.route("/sample")
def sample():
    # Seed some departments, medicines, doctors, users, and appointments for demo
    items = [
        Category(cname='Miscellaneous'), Category(cname='General Medicine'), Category(cname='Pediatrics'),
        Product(pname='Paracetamol', pcid=2, pcount=50, pprice=10),
        Product(pname='Amoxicillin', pcid=2, pcount=30, pprice=25),
        Admin(username='admin', password='1234'),
        User(username='alice', password='alice123', fname='Alice', lname='Smith'),
        User(username='bob', password='bob123', fname='Bob', lname='Jones')
    ]

    for item in items:
        db.session.add(item)

    # Add doctors
    d1 = Doctor(name='Dr. Priya Kumar', specialization='General Physician', availability='Mon,Tue,Wed')
    d2 = Doctor(name='Dr. Arjun Mehta', specialization='Pediatrics', availability='Tue,Thu')
    db.session.add(d1)
    db.session.add(d2)
    db.session.commit()

    # Create a sample appointment for Alice with Dr. Priya
    alice = User.query.filter_by(username='alice').first()
    if alice and d1:
        appt = Appointment(date='2025-12-01', time='10:00', status='Booked', patient_id=alice.uid, doctor_id=d1.did)
        db.session.add(appt)

    db.session.commit()

    return redirect('/')

if __name__ == '__main__':
    app.run(debug = True)
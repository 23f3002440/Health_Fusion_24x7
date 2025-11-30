#Import the object that would help in database creation
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

#Creating the database models
#User class
class User(db.Model):
    __tablename__ = "user"
    uid = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String, unique=True, nullable=False)
    password = db.Column(db.String, nullable=False)
    fname = db.Column(db.String, nullable=False)
    lname = db.Column(db.String, nullable=True)

#Admin class
class Admin(db.Model):
    __tablename__ = "admin"
    aid = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String, unique=True, nullable=False)
    password = db.Column(db.String, nullable=False)

#Category class
class Category(db.Model):
    __tablename__ = "category"
    cid = db.Column(db.Integer, primary_key=True)
    cname = db.Column(db.String, unique=True, nullable=False)
    
    #Using the relationship method
    products = db.relationship("Product", backref="category")


#Product class
class Product(db.Model):
    __tablename__ = "product"
    pid = db.Column(db.Integer, primary_key=True)
    pname = db.Column(db.String, nullable=False)
    #The product category is the foreign key here
    pcid = db.Column(db.Integer, db.ForeignKey('category.cid'), nullable=False)
    pcount = db.Column(db.Integer, nullable=False)
    pprice = db.Column(db.Integer, nullable=False)


# Doctor model (hospital-specific)
class Doctor(db.Model):
    __tablename__ = 'doctor'
    did = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String, nullable=False)
    specialization = db.Column(db.String, nullable=False)
    # Simple availability text or JSON string (e.g., "Mon,Tue,Wed")
    availability = db.Column(db.String, nullable=True)

    appointments = db.relationship('Appointment', backref='doctor')


# Appointment model
class Appointment(db.Model):
    __tablename__ = 'appointment'
    appt_id = db.Column(db.Integer, primary_key=True)
    # store date/time as strings for simplicity (could use Date/Time types)
    date = db.Column(db.String, nullable=False)
    time = db.Column(db.String, nullable=False)
    status = db.Column(db.String, default='Booked')

    # Foreign keys to Patient (User) and Doctor
    patient_id = db.Column(db.Integer, db.ForeignKey('user.uid'), nullable=False)
    doctor_id = db.Column(db.Integer, db.ForeignKey('doctor.did'), nullable=False)

    treatment = db.relationship('Treatment', backref='appointment', uselist=False)


# Treatment / Visit record
class Treatment(db.Model):
    __tablename__ = 'treatment'
    tid = db.Column(db.Integer, primary_key=True)
    appointment_id = db.Column(db.Integer, db.ForeignKey('appointment.appt_id'), nullable=False)
    diagnosis = db.Column(db.String, nullable=True)
    prescription = db.Column(db.String, nullable=True)
    notes = db.Column(db.String, nullable=True)
from datetime import date
import os

from flask import Flask, jsonify, request, render_template
from flask_cors import CORS
from sqlalchemy import Column, Integer, String, Date, create_engine, false, or_, func
from sqlalchemy.orm import declarative_base, sessionmaker, scoped_session
from dotenv import load_dotenv


DATABASE_URL = "sqlite:///garage.db"

load_dotenv(override=True)
TWILIO_ACCOUNT_SID = os.getenv('TWILIO_ACCOUNT_SID')
TWILIO_AUTH_TOKEN = os.getenv('TWILIO_AUTH_TOKEN')
TWILIO_PHONE_NUMBER = os.getenv('TWILIO_PHONE_NUMBER')


engine = create_engine(DATABASE_URL, echo=False, future=True)
SessionLocal = scoped_session(sessionmaker(bind=engine, autoflush=False, autocommit=False))
Base = declarative_base()


class CarService(Base):
    __tablename__ = "car_services"

    id = Column(Integer, primary_key=True, index=True)
    owner_first_name = Column(String, index=True, nullable=False)
    owner_last_name = Column(String, index=True, nullable=False)
    telephone = Column(String, nullable=False)
    car_number = Column(String, index=True, nullable=False)
    car_model = Column(String, nullable=False)
    car_year = Column(String, nullable=False)
    description = Column(String, nullable=False)  # what was done (service details)
    service_date = Column(Date, nullable=False)
    next_service_date = Column(Date, nullable=True)
    notes = Column(String, nullable=True)


def init_db():
    # Create tables if they don't exist; keep existing data and schema.
    # If you later change columns, you may need to manually migrate or
    # delete garage.db once to recreate from scratch.
    Base.metadata.create_all(bind=engine)


app = Flask(__name__)
CORS(app)


@app.before_request
def create_session():
    request.db = SessionLocal()


@app.teardown_request
def remove_session(exc=None):
    db = getattr(request, "db", None)
    if db is not None:
        if exc is None:
            db.commit()
        else:
            db.rollback()
        db.close()


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/services", methods=["POST"])
def create_service():
    data = request.json or {}

    required_fields = [
        "owner_first_name",
        "owner_last_name",
        "telephone",
        "car_number",
        "car_model",
        "car_year",
        "description",
        "service_date",
    ]
    missing = [f for f in required_fields if not data.get(f)]
    if missing:
        return jsonify({"error": f"Missing fields: {', '.join(missing)}"}), 400

    try:
        service_date = date.fromisoformat(data["service_date"])
    except ValueError:
        return jsonify({"error": "Invalid service_date format, use YYYY-MM-DD"}), 400

    next_service_date = None
    if data.get("next_service_date"):
        try:
            next_service_date = date.fromisoformat(data["next_service_date"])
        except ValueError:
            return jsonify(
                {"error": "Invalid next_service_date format, use YYYY-MM-DD"}
            ), 400

    service = CarService(
        owner_first_name=data["owner_first_name"],
        owner_last_name=data["owner_last_name"],
        telephone=data["telephone"],
        car_number=data["car_number"],
        car_model=data["car_model"],
        car_year=data["car_year"],
        description=data["description"],
        service_date=service_date,
        next_service_date=next_service_date,
        notes=data.get("notes") or None,
    )
    request.db.add(service)
    request.db.flush()

    return jsonify({"id": service.id}), 201


@app.route("/api/services", methods=["GET"])
def search_services():
    car_number = request.args.get("car_number", "").strip()
    person = request.args.get("person", "").strip()
    car_model = request.args.get("car_model", "").strip()
    telephone = request.args.get("telephone", "").strip()
    notes = request.args.get("notes", "").strip()

    query = request.db.query(CarService)

    if car_number:
        query = query.filter(CarService.car_number.contains(car_number))
    if person:
        query = query.filter(
            or_(
                CarService.owner_first_name.contains(person),
                CarService.owner_last_name.contains(person),
            )
        )
    if car_model:
        query = query.filter(CarService.car_model.contains(car_model))
    if telephone:
        query = query.filter(CarService.telephone.contains(telephone))
    if notes:
        query = query.filter(CarService.notes.contains(notes))

    query = query.order_by(CarService.service_date.desc(), CarService.id.desc())

    results = [
        {
            "id": s.id,
            "owner_first_name": s.owner_first_name,
            "owner_last_name": s.owner_last_name,
            "telephone": s.telephone,
            "car_number": s.car_number,
            "car_model": s.car_model,
            "car_year": s.car_year,
            "description": s.description,
            "service_date": s.service_date.isoformat(),
            "next_service_date": s.next_service_date.isoformat() if s.next_service_date else None,
            "notes": s.notes,
        }
        for s in query.all()
    ]

    return jsonify(results)


@app.route("/api/services/by-latest-date", methods=["GET"])
def search_latest_by_date():
    """
    Find all owners whose latest service date is equal to or before the given date.
    Query param: max_date=YYYY-MM-DD
    """
    max_date_str = request.args.get("max_date", "").strip()
    if not max_date_str:
        return jsonify({"error": "max_date is required (YYYY-MM-DD)"}), 400

    try:
        max_date = date.fromisoformat(max_date_str)
    except ValueError:
        return jsonify({"error": "Invalid max_date format, use YYYY-MM-DD"}), 400

    # Subquery: latest service date per customer (name + telephone + car)
    # Group by owner AND car to show each car separately
    subq = (
        request.db.query(
            CarService.owner_first_name.label("first_name"),
            CarService.owner_last_name.label("last_name"),
            CarService.telephone.label("telephone"),
            CarService.car_number.label("car_number"),
            func.max(CarService.service_date).label("last_service_date"),
        )
        .group_by(
            CarService.owner_first_name,
            CarService.owner_last_name,
            CarService.telephone,
            CarService.car_number,
        )
        .subquery()
    )

    # Filter for records where last service was strictly before max_date (not including the date itself)
    rows = (
        request.db.query(
            subq.c.first_name, 
            subq.c.last_name, 
            subq.c.telephone, 
            subq.c.car_number, 
            subq.c.last_service_date
        )
        .filter(subq.c.last_service_date < max_date)
        .order_by(subq.c.last_service_date.asc(), subq.c.last_name, subq.c.first_name)
        .all()
    )

    results = [
        {
            "owner_first_name": r.first_name,
            "owner_last_name": r.last_name,
            "telephone": r.telephone,
            "car_number": r.car_number,
            "last_service_date": r.last_service_date.isoformat(),
        }
        for r in rows
    ]

    return jsonify(results)


@app.route("/api/services/<int:service_id>", methods=["PUT"])
def update_service(service_id: int):
    data = request.json or {}

    service = request.db.get(CarService, service_id)
    if not service:
        return jsonify({"error": "Service record not found"}), 404

    required_fields = [
        "owner_first_name",
        "owner_last_name",
        "telephone",
        "car_number",
        "car_model",
        "car_year",
        "description",
        "service_date",
    ]
    missing = [f for f in required_fields if not data.get(f)]
    if missing:
        return jsonify({"error": f"Missing fields: {', '.join(missing)}"}), 400

    try:
        service_date = date.fromisoformat(data["service_date"])
    except ValueError:
        return jsonify({"error": "Invalid service_date format, use YYYY-MM-DD"}), 400

    next_service_date = None
    if data.get("next_service_date"):
        try:
            next_service_date = date.fromisoformat(data["next_service_date"])
        except ValueError:
            return jsonify(
                {"error": "Invalid next_service_date format, use YYYY-MM-DD"}
            ), 400

    service.owner_first_name = data["owner_first_name"]
    service.owner_last_name = data["owner_last_name"]
    service.telephone = data["telephone"]
    service.car_number = data["car_number"]
    service.car_model = data["car_model"]
    service.car_year = data["car_year"]
    service.description = data["description"]
    service.service_date = service_date
    service.next_service_date = next_service_date
    service.notes = data.get("notes") or None

    request.db.flush()

    return jsonify({"status": "updated"})


@app.route("/api/services/<int:service_id>", methods=["DELETE"])
def delete_service(service_id: int):
    service = request.db.get(CarService, service_id)
    if not service:
        return jsonify({"error": "Service record not found"}), 404

    request.db.delete(service)
    request.db.flush()

    return jsonify({"status": "deleted"})


@app.route("/api/send-sms", methods=["POST"])
def send_sms():
    """
    Send SMS to a phone number.
    Requires Twilio credentials in environment variables:
    - TWILIO_ACCOUNT_SID
    - TWILIO_AUTH_TOKEN
    - TWILIO_PHONE_NUMBER
    """
    data = request.json or {}
    
    telephone = data.get("telephone", "").strip()
    message = data.get("message", "").strip()
    
    if not telephone:
        return jsonify({"error": "Telephone number is required"}), 400
    if not message:
        return jsonify({"error": "Message is required"}), 400
    
    # Check for Twilio credentials
    account_sid = os.environ.get("TWILIO_ACCOUNT_SID")
    auth_token = os.environ.get("TWILIO_AUTH_TOKEN")
    from_number = os.environ.get("TWILIO_PHONE_NUMBER")
    
    if not all([account_sid, auth_token, from_number]):
        return jsonify({
            "error": "SMS service not configured. Please set TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN, and TWILIO_PHONE_NUMBER environment variables."
        }), 503
    
    try:
        from twilio.rest import Client
        
        client = Client(account_sid, auth_token)
        
        sms_message = client.messages.create(
            body=message,
            from_=from_number,
            to=telephone
        )
        
        return jsonify({
            "status": "sent",
            "sid": sms_message.sid,
            "to": telephone
        })
    except ImportError:
        return jsonify({
            "error": "Twilio library not installed. Run: uv add twilio"
        }), 503
    except Exception as e:
        return jsonify({
            "error": f"Failed to send SMS: {str(e)}"
        }), 500


if __name__ == "__main__":
    init_db()
    app.run(debug=False, use_reloader=False)



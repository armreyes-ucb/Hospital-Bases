from datetime import date, datetime, time

from bson import ObjectId
from flask import Blueprint, flash, redirect, render_template, request, url_for

from config import HOSPITAL_TIMEZONE
from database import dbConnection


appointments_bp = Blueprint("appointments", __name__)
db = dbConnection()
OPENING_TIME = time(8)
CLOSING_TIME = time(18)


def _get_selected_date(now, value):
    if not value:
        return now.date()

    try:
        selected_date = date.fromisoformat(value)
    except ValueError:
        return None

    return selected_date if selected_date.isoformat() == value else None


@appointments_bp.route("/citas")
def list_today_appointments():
    now = datetime.now(HOSPITAL_TIMEZONE)
    selected_date = _get_selected_date(now, request.args.get("fecha", "").strip())
    if selected_date is None:
        flash("Selecciona una fecha válida.", "warning")
        return redirect(url_for("appointments.list_today_appointments"), code=303)

    appointments = list(db["appointments"].aggregate([
        {"$match": {
            "fecha": selected_date.isoformat(),
            "estado": {"$ne": "cancelada"},
        }},
        {"$sort": {"hora": 1, "_id": 1}},
        {"$lookup": {
            "from": "patients",
            "localField": "paciente_id",
            "foreignField": "_id",
            "as": "patient",
        }},
        {"$lookup": {
            "from": "doctors",
            "localField": "medico_id",
            "foreignField": "_id",
            "as": "doctor",
        }},
        {"$project": {
            "_id": 1,
            "hora": 1,
            "patient_name": {"$arrayElemAt": ["$patient.nombre", 0]},
            "doctor_name": {"$arrayElemAt": ["$doctor.nombre", 0]},
        }},
    ]))
    return render_template(
        "appointments/today.html",
        appointments=appointments,
        selected_date=selected_date.isoformat(),
        selected_date_display=selected_date.strftime("%d/%m/%Y"),
        current_time=now.strftime("%H:%M"),
        is_today=selected_date == now.date(),
    )


@appointments_bp.route("/citas/nueva", methods=["GET", "POST"])
def new_appointment():
    values = {
        field: request.form.get(field, "").strip()
        for field in ("paciente_id", "medico_id", "fecha", "hora")
    }
    patients = list(db["patients"].find({}, {"nombre": 1, "dni": 1}).sort("nombre", 1))
    doctors = list(
        db["doctors"].find({}, {"nombre": 1, "especialidad": 1}).sort("nombre", 1)
    )

    if request.method == "POST":
        error = validate_appointment(values, patients, doctors)
        if error is None:
            db["appointments"].insert_one({
                "paciente_id": ObjectId(values["paciente_id"]),
                "medico_id": ObjectId(values["medico_id"]),
                "fecha": values["fecha"],
                "hora": values["hora"],
                "estado": "pendiente",
            })
            flash("Cita médica agendada correctamente.", "success")
            return redirect(url_for("appointments.new_appointment"), code=303)
        flash(error, "danger")

    return render_template(
        "appointments/schedule.html",
        patients=patients,
        doctors=doctors,
        values=values,
        opening_time=OPENING_TIME.strftime("%H:%M"),
        closing_time=CLOSING_TIME.strftime("%H:%M"),
    )


@appointments_bp.post("/citas/<appointment_id>/cancelar")
def cancel_appointment(appointment_id):
    now = datetime.now(HOSPITAL_TIMEZONE)
    selected_date = _get_selected_date(now, request.args.get("fecha", "").strip())
    if selected_date is None:
        selected_date = now.date()
    list_url = url_for(
        "appointments.list_today_appointments", fecha=selected_date.isoformat()
    )

    if not ObjectId.is_valid(appointment_id):
        flash("La cita seleccionada no es válida.", "danger")
        return redirect(list_url, code=303)

    result = db["appointments"].update_one(
        {"_id": ObjectId(appointment_id), "estado": {"$ne": "cancelada"}},
        {"$set": {"estado": "cancelada"}},
    )
    if result.modified_count:
        flash("La cita fue cancelada correctamente.", "success")
    else:
        flash("La cita ya fue cancelada o no existe.", "warning")

    return redirect(list_url, code=303)


def validate_appointment(values, patients, doctors):
    if not any(str(patient["_id"]) == values["paciente_id"] for patient in patients):
        return "Selecciona un paciente existente."
    if not any(str(doctor["_id"]) == values["medico_id"] for doctor in doctors):
        return "Selecciona un médico de la lista."

    try:
        appointment_date = date.fromisoformat(values["fecha"])
    except ValueError:
        return "Selecciona una fecha válida."
    if appointment_date.isoformat() != values["fecha"]:
        return "Selecciona una fecha válida."

    try:
        appointment_time = time.fromisoformat(values["hora"])
    except ValueError:
        return "Selecciona una hora válida entre las 08:00 y las 18:00."
    if appointment_time.strftime("%H:%M") != values["hora"]:
        return "Selecciona una hora válida entre las 08:00 y las 18:00."
    if not OPENING_TIME <= appointment_time <= CLOSING_TIME:
        return "Selecciona una hora entre las 08:00 y las 18:00."

    return None

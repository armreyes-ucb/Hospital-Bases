import re
from datetime import datetime

from flask import Blueprint, flash, redirect, render_template, request, url_for

from database import dbConnection


doctors_bp = Blueprint("doctors", __name__)
db = dbConnection()
doctors = db["doctors"]


def _validate_doctor_form(form):
    values = {
        "nombre": form.get("nombre", "").strip(),
        "especialidad": form.get("especialidad", "").strip(),
        "telefono": form.get("telefono", "").strip(),
    }

    if not all(values.values()):
        return values, "Todos los campos son obligatorios."
    if not 3 <= len(values["nombre"]) <= 120:
        return values, "El nombre debe tener entre 3 y 120 caracteres."
    if not 2 <= len(values["especialidad"]) <= 100:
        return values, "La especialidad debe tener entre 2 y 100 caracteres."
    if not re.fullmatch(r"\d{8}", values["telefono"]):
        return values, "El teléfono debe contener exactamente 8 dígitos."

    return values, None


@doctors_bp.route("/medicos/nuevo", methods=["GET", "POST"])
def new_doctor():
    if request.method == "GET":
        return render_template("doctors/new.html", values={})

    values, validation_error = _validate_doctor_form(request.form)
    if validation_error:
        flash(validation_error, "danger")
        return render_template("doctors/new.html", values=values)

    doctors.insert_one({
        "nombre": values["nombre"],
        "especialidad": values["especialidad"],
        "telefono": values["telefono"],
        "fecha_registro": datetime.utcnow(),
    })
    flash(f"Médico {values['nombre']} registrado correctamente.", "success")
    return redirect(url_for("doctors.new_doctor"), code=303)

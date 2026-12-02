import re
from datetime import date, datetime, time
from urllib.parse import urlsplit

from bson import ObjectId
from bson.errors import InvalidId
from flask import Blueprint, abort, flash, redirect, render_template, request, url_for

from database import dbConnection
from models.medical_note import MedicalNote
from models.patient import Patient


patients_bp = Blueprint("patients", __name__)
db = dbConnection()
patients = db["patients"]
medical_notes = db["medical_notes"]
RECENT_NOTES_LIMIT = 3


def _parse_object_id(patient_id):
    try:
        return ObjectId(patient_id)
    except (InvalidId, TypeError):
        return None


def _get_patient_or_404(patient_id):
    object_id = _parse_object_id(patient_id)
    if object_id is None:
        abort(404)
    document = patients.find_one({"_id": object_id})
    if document is None:
        abort(404)
    return document


def _validate_patient_form(form, exclude_id=None):
    nombre = form.get("nombre", "").strip()
    dni = form.get("dni", "").strip()
    fecha_nacimiento = form.get("fecha_nacimiento", "").strip()
    telefono = form.get("telefono", "").strip()
    foto_url = form.get("foto_url", "").strip()

    values = {
        "nombre": nombre,
        "dni": dni,
        "fecha_nacimiento": fecha_nacimiento,
        "telefono": telefono,
        "foto_url": foto_url,
    }

    if not nombre or not dni or not fecha_nacimiento or not telefono:
        return values, "Todos los campos son obligatorios"
    if len(nombre) < 3 or len(nombre) > 120:
        return values, "El nombre debe tener entre 3 y 120 caracteres"
    if not re.fullmatch(r"\d{8}", dni):
        return values, "El DNI debe contener exactamente 8 dígitos"
    if not re.fullmatch(r"\d{8}", telefono):
        return values, "El teléfono debe contener exactamente 8 dígitos"
    if foto_url:
        try:
            url = urlsplit(foto_url)
            valid_url = url.scheme in ("http", "https") and url.hostname
        except ValueError:
            valid_url = False
        if not valid_url or len(foto_url) > 2048 or any(char.isspace() for char in foto_url):
            return values, "Ingresa una URL de imagen válida que empiece con http:// o https://"

    try:
        birth_date = date.fromisoformat(fecha_nacimiento)
    except ValueError:
        return values, "La fecha de nacimiento no es válida"
    if birth_date > date.today():
        return values, "La fecha de nacimiento no puede ser futura"

    duplicate_query = {"dni": dni}
    if exclude_id is not None:
        duplicate_query["_id"] = {"$ne": exclude_id}
    if patients.find_one(duplicate_query):
        return values, f"El DNI {dni} ya está registrado"

    return values, None


@patients_bp.route("/")
def home():
    return redirect(url_for("patients.list_patients"))


@patients_bp.route("/pacientes")
def list_patients():
    page = max(request.args.get("page", 1, type=int) or 1, 1)
    search = request.args.get("search", request.args.get("q", "")).strip()
    dni_search = request.args.get("dni", "").strip()
    date_from = request.args.get("desde", "").strip()
    date_to = request.args.get("hasta", "").strip()
    per_page = 10

    try:
        start = date.fromisoformat(date_from) if date_from else None
        end = date.fromisoformat(date_to) if date_to else None
    except ValueError:
        flash("Ingresa fechas de registro válidas.", "warning")
        return redirect(url_for("patients.list_patients", search=search, dni=dni_search))
    if start and end and start > end:
        flash("La fecha Desde debe ser anterior o igual a la fecha Hasta.", "warning")
        return redirect(url_for("patients.list_patients", search=search, dni=dni_search))

    query = {}
    filters = []
    if search:
        filters.append(
            {
                "$or": [
                    {"nombre": {"$regex": re.escape(search), "$options": "i"}},
                    {"dni": search},
                ]
            }
        )
    if dni_search:
        filters.append({"dni": dni_search})
    registration_range = {}
    if start:
        registration_range["$gte"] = datetime.combine(start, time.min)
    if end:
        registration_range["$lte"] = datetime.combine(end, time.max)
    if registration_range:
        filters.append({"fecha_registro": registration_range})
    if filters:
        query = filters[0] if len(filters) == 1 else {"$and": filters}

    total_patients = patients.count_documents(query)
    total_registered = patients.count_documents({})
    patients_cursor = (
        patients.find(query)
        .sort("fecha_registro", -1)
        .skip((page - 1) * per_page)
        .limit(per_page)
    )

    patients_list = [Patient.from_mongo(doc) for doc in patients_cursor]
    total_pages = (total_patients + per_page - 1) // per_page

    return render_template(
        "patients/list.html",
        patients=patients_list,
        page=page,
        total_pages=total_pages,
        total_patients=total_registered,
        filtered_patients=total_patients,
        search=search,
        dni_search=dni_search,
        date_from=start.isoformat() if start else "",
        date_to=end.isoformat() if end else "",
        has_filters=bool(filters),
    )


@patients_bp.route("/pacientes/nuevo", methods=["GET", "POST"])
@patients_bp.route("/pacientes/new", methods=["GET", "POST"])
def new_patient():
    if request.method == "GET":
        return render_template("patients/new.html", today=date.today().isoformat())

    values, validation_error = _validate_patient_form(request.form)

    if validation_error:
        flash(validation_error, "danger")
        return render_template(
            "patients/new.html",
            today=date.today().isoformat(),
            **values,
        )

    patient = Patient(
        nombre=values["nombre"],
        dni=values["dni"],
        fecha_nacimiento=values["fecha_nacimiento"],
        telefono=values["telefono"],
        foto_url=values["foto_url"],
    )
    patients.insert_one(patient.toDBCollection())
    flash(f"Paciente {values['nombre']} registrado exitosamente", "success")

    return redirect(url_for("patients.list_patients"))


@patients_bp.route("/pacientes/<string:patient_id>")
def detail_patient(patient_id):
    document = _get_patient_or_404(patient_id)
    patient = Patient.from_mongo(document)
    notes_query = {"paciente_id": document["_id"]}
    total_notes = medical_notes.count_documents(notes_query)
    recent_notes = [
        MedicalNote.from_mongo(note)
        for note in medical_notes.find(notes_query)
        .sort([("fecha_hora", -1), ("_id", -1)])
        .limit(RECENT_NOTES_LIMIT)
    ]
    doctors = list(
        db["doctors"].find({}, {"nombre": 1, "especialidad": 1}).sort("nombre", 1)
    )
    return render_template(
        "patients/detail.html",
        patient=patient,
        recent_notes=recent_notes,
        total_notes=total_notes,
        doctors=doctors,
    )


@patients_bp.route("/pacientes/<string:patient_id>/editar", methods=["GET", "POST"])
def edit_patient(patient_id):
    object_id = _parse_object_id(patient_id)
    if object_id is None:
        abort(404)
    document = patients.find_one({"_id": object_id})
    if document is None:
        abort(404)

    if request.method == "GET":
        patient = Patient.from_mongo(document)
        return render_template(
            "patients/edit.html",
            patient=patient,
            today=date.today().isoformat(),
        )

    values, validation_error = _validate_patient_form(
        request.form, exclude_id=object_id
    )

    if validation_error:
        flash(validation_error, "danger")
        patient = Patient(
            nombre=values["nombre"],
            dni=values["dni"],
            fecha_nacimiento=values["fecha_nacimiento"],
            telefono=values["telefono"],
            foto_url=values["foto_url"],
            fecha_registro=document.get("fecha_registro"),
            id=patient_id,
        )
        return render_template(
            "patients/edit.html",
            patient=patient,
            today=date.today().isoformat(),
        )

    patients.update_one(
        {"_id": object_id},
        {
            "$set": {
                "nombre": values["nombre"],
                "dni": values["dni"],
                "fecha_nacimiento": values["fecha_nacimiento"],
                "telefono": values["telefono"],
                "foto_url": values["foto_url"],
            }
        },
    )
    flash(f"Paciente {values['nombre']} actualizado correctamente", "success")

    return redirect(url_for("patients.detail_patient", patient_id=patient_id))


@patients_bp.route("/pacientes/<string:patient_id>/eliminar", methods=["POST"])
def delete_patient(patient_id):
    document = _get_patient_or_404(patient_id)
    patients.delete_one({"_id": document["_id"]})
    flash(f"Paciente {document.get('nombre', '')} eliminado correctamente", "success")

    return redirect(url_for("patients.list_patients"))

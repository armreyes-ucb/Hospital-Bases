from datetime import datetime

from bson import ObjectId
from flask import (
    Blueprint,
    flash,
    redirect,
    render_template,
    request,
    send_file,
    url_for,
)

from config import HOSPITAL_TIMEZONE
from database import dbConnection
from models.medical_note import MedicalNote
from models.patient import Patient
from routes.patients import _get_patient_or_404
from utils.medical_history_pdf import (
    build_history_filename,
    generate_medical_history_pdf,
)


notes_bp = Blueprint("notes", __name__)
db = dbConnection()
medical_notes = db["medical_notes"]
doctors = db["doctors"]

MAX_NOTE_LENGTH = 5000
PER_PAGE = 10


@notes_bp.post("/pacientes/<string:patient_id>/notas")
def create_note(patient_id):
    patient = _get_patient_or_404(patient_id)

    contenido = request.form.get("contenido", "").strip()
    medico_id = request.form.get("medico_id", "").strip()

    if not contenido:
        flash("El texto de la nota es obligatorio.", "danger")
        return redirect(
            url_for("patients.detail_patient", patient_id=patient_id), code=303
        )
    if len(contenido) > MAX_NOTE_LENGTH:
        flash(
            f"La nota no puede superar los {MAX_NOTE_LENGTH} caracteres.", "danger"
        )
        return redirect(
            url_for("patients.detail_patient", patient_id=patient_id), code=303
        )

    if not ObjectId.is_valid(medico_id):
        flash("Selecciona un médico válido.", "danger")
        return redirect(
            url_for("patients.detail_patient", patient_id=patient_id), code=303
        )

    doctor = doctors.find_one({"_id": ObjectId(medico_id)}, {"nombre": 1})
    if doctor is None:
        flash("Selecciona un médico válido.", "danger")
        return redirect(
            url_for("patients.detail_patient", patient_id=patient_id), code=303
        )

    note = MedicalNote(
        contenido=contenido,
        paciente_id=patient["_id"],
        medico_id=doctor["_id"],
        medico_nombre=doctor.get("nombre", ""),
        fecha_hora=datetime.now(HOSPITAL_TIMEZONE).replace(tzinfo=None),
    )
    medical_notes.insert_one(note.toDBCollection())
    flash("Nota médica registrada correctamente.", "success")

    return redirect(url_for("patients.detail_patient", patient_id=patient_id), code=303)


@notes_bp.get("/pacientes/<string:patient_id>/notas")
def list_notes(patient_id):
    document = _get_patient_or_404(patient_id)
    patient = Patient.from_mongo(document)
    page = max(request.args.get("page", 1, type=int) or 1, 1)

    query = {"paciente_id": document["_id"]}
    total_notes = medical_notes.count_documents(query)
    total_pages = max((total_notes + PER_PAGE - 1) // PER_PAGE, 1)

    if page > total_pages:
        return redirect(
            url_for("notes.list_notes", patient_id=patient_id, page=total_pages)
        )

    notes = [
        MedicalNote.from_mongo(note)
        for note in medical_notes.find(query)
        .sort([("fecha_hora", -1), ("_id", -1)])
        .skip((page - 1) * PER_PAGE)
        .limit(PER_PAGE)
    ]

    return render_template(
        "notes/history.html",
        patient=patient,
        notes=notes,
        page=page,
        total_pages=total_pages,
        total_notes=total_notes,
    )


@notes_bp.get("/pacientes/<string:patient_id>/historial.pdf")
def export_history_pdf(patient_id):
    document = _get_patient_or_404(patient_id)
    patient = Patient.from_mongo(document)
    notes = [
        MedicalNote.from_mongo(note)
        for note in medical_notes.find({"paciente_id": document["_id"]}).sort(
            [("fecha_hora", -1), ("_id", -1)]
        )
    ]

    pdf_buffer = generate_medical_history_pdf(patient, notes)
    filename = build_history_filename(patient.dni)

    return send_file(
        pdf_buffer,
        mimetype="application/pdf",
        as_attachment=True,
        download_name=filename,
    )

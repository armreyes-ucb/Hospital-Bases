from datetime import datetime


class MedicalNote:
    def __init__(
        self,
        contenido,
        paciente_id,
        medico_id,
        medico_nombre,
        fecha_hora=None,
        id=None,
    ):
        self.id = id
        self.contenido = contenido
        self.paciente_id = paciente_id
        self.medico_id = medico_id
        self.medico_nombre = medico_nombre
        self.fecha_hora = fecha_hora or datetime.utcnow()

    def toDBCollection(self):
        return {
            "contenido": self.contenido,
            "paciente_id": self.paciente_id,
            "medico_id": self.medico_id,
            "medico_nombre": self.medico_nombre,
            "fecha_hora": self.fecha_hora,
        }

    @staticmethod
    def from_mongo(document):
        document_id = document.get("_id")
        paciente_id = document.get("paciente_id")
        medico_id = document.get("medico_id")
        return MedicalNote(
            contenido=document.get("contenido", ""),
            paciente_id=str(paciente_id) if paciente_id is not None else None,
            medico_id=str(medico_id) if medico_id is not None else None,
            medico_nombre=document.get("medico_nombre", ""),
            fecha_hora=document.get("fecha_hora", datetime.utcnow()),
            id=str(document_id) if document_id is not None else None,
        )

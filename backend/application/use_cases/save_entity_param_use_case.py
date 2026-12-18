"""Caso de uso generico de CREAR / EDITAR un parametro administrable (TO_100 Estamentos, VIV_023 Seguros Vivienda).
Aqui viven las reglas de negocio de guardado: descripcion obligatoria y largo maximo, Estado valido, llave de unicidad
(sin distinguir mayusculas ni espacios) y mensaje de duplicado. Solo habla con el Repository (sin SQL).
Componente REAL de mismo nombre (no esta en este repo): sustituto minimo; ver docs/CAMBIOS_POR_CAPA.md."""
import unicodedata

import config
from domain.exceptions import BusinessRuleError, DuplicateKeyError, RecordNotFoundError
from utils.parameter_presenter import to_public

ESTADOS = ("Activo", "Inactivo")


def norm_text(value):
    return unicodedata.normalize("NFC", str(value))


def dup_key(value):
    """Llave de comparacion de Descripcion: sin distinguir mayusculas ni espacios (ver config.FLAGS)."""
    t = norm_text(value)
    t = "".join(t.split()) if config.FLAGS["DUP_IGNORE_ALL_SPACES"] else " ".join(t.split())
    return t.casefold()


def parse_estado(value):
    """'Activo'/'Inactivo' (sin distinguir mayusculas) -> bool (True = Activo). Lanza BusinessRuleError ESTADO_INVALIDO."""
    match = [e for e in ESTADOS if isinstance(value, str) and value.strip().casefold() == e.casefold()]
    if not match:
        raise BusinessRuleError("ESTADO_INVALIDO", "El estado es obligatorio y debe ser Activo o Inactivo", "estado")
    return match[0] == "Activo"


def parse_id(value):
    try:
        n = int(str(value).strip())
    except (TypeError, ValueError):
        raise BusinessRuleError("ID_INVALIDO", "El ID debe ser un entero positivo", "id")
    if n < 1 or n > 2**31 - 1:
        raise BusinessRuleError("ID_INVALIDO", "El ID debe ser un entero positivo", "id")
    return n


class SaveEntityParamUseCase:
    def __init__(self, repository, spec):
        self.repo, self.spec = repository, spec

    def _build(self, payload, id_=None):
        """Valida el cuerpo y arma la entidad. El ID nunca se toma del cuerpo (automatico, no editable: S100-1 / VIV_023)."""
        if not isinstance(payload, dict):
            raise BusinessRuleError("CUERPO_INVALIDO", "Se espera un objeto JSON con los campos del registro")
        desc = payload.get("descripcion")
        if not isinstance(desc, str) or not desc.strip():
            raise BusinessRuleError("DESCRIPCION_VACIA", "La descripción es obligatoria", "descripcion")
        desc = norm_text(desc).strip()
        if len(desc) > self.spec.max_desc:
            raise BusinessRuleError("DESCRIPCION_LARGA", "La descripción admite hasta %d caracteres" % self.spec.max_desc, "descripcion")
        extra = {"estado": parse_estado(payload.get("estado"))} if self.spec.has_estado else {}
        return self.repo.ENTITY(id=id_, descripcion=desc, descripcion_llave=dup_key(desc), **extra)

    def _duplicate(self, entity):
        return BusinessRuleError("DUPLICADO", self.spec.dup_message.format(desc=entity.descripcion), "descripcion")

    def execute(self, payload, user, id_=None):
        """id_ None = crear; con id_ = editar. -> dict JSON del registro guardado."""
        if id_ is None:
            entity = self._build(payload)
            if self.repo.exists_description_key(entity.descripcion_llave, None):
                raise self._duplicate(entity)
            try:
                return to_public(self.repo.create(entity, user))
            except DuplicateKeyError:        # carrera: otro alta gano entre la consulta y la escritura
                raise self._duplicate(entity)
        id_ = parse_id(id_)
        entity = self._build(payload, id_)
        if self.repo.get_by_id(id_) is None:
            raise BusinessRuleError("NO_ENCONTRADO", "No existe el registro con ID %s" % id_)
        if self.repo.exists_description_key(entity.descripcion_llave, id_):
            raise self._duplicate(entity)
        try:
            return to_public(self.repo.update(entity, user))
        except DuplicateKeyError:
            raise self._duplicate(entity)
        except RecordNotFoundError:
            raise BusinessRuleError("NO_ENCONTRADO", "No existe el registro con ID %s" % id_)

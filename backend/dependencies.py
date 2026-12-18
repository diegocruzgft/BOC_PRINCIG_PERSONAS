"""Raiz de composicion: unico lugar que elige la implementacion del repositorio (no es una capa).
SANDBOX_REPOSITORY=memory (por defecto, doble de pruebas) | sql (OpexHomeLoanRepository sobre SQL Server)."""
import config


def build_repository():
    if config.env("SANDBOX_REPOSITORY", "memory") == "sql":
        from infrastructure.repositories.opex_home_loan_repository import OpexHomeLoanRepository
        return OpexHomeLoanRepository()
    from infrastructure.repositories.in_memory_opex_home_loan_repository import InMemoryOpexHomeLoanRepository
    return InMemoryOpexHomeLoanRepository()


def build_parameters_administration_repositories():
    """Ola 4: repositorios de TO_114, TO_116 y TO_117 (mismo criterio: SANDBOX_REPOSITORY=memory | sql). Devuelve el dict que
    reciben los controladores: {special_segments, commercial_plant, file_load_control}."""
    if config.env("SANDBOX_REPOSITORY", "memory") == "sql":
        from infrastructure.repositories.commercial_plant_repository import CommercialPlantRepository
        from infrastructure.repositories.file_load_control_repository import FileLoadControlRepository
        from infrastructure.repositories.specialSegments_repository import SpecialSegmentsRepository
        return {config.SPECIAL_SEGMENTS: SpecialSegmentsRepository(), config.COMMERCIAL_PLANT: CommercialPlantRepository(),
                "file_load_control": FileLoadControlRepository()}
    from infrastructure.repositories.in_memory_commercial_plant_repository import InMemoryCommercialPlantRepository
    from infrastructure.repositories.in_memory_file_load_control_repository import InMemoryFileLoadControlRepository
    from infrastructure.repositories.in_memory_special_segments_repository import InMemorySpecialSegmentsRepository
    return {config.SPECIAL_SEGMENTS: InMemorySpecialSegmentsRepository(), config.COMMERCIAL_PLANT: InMemoryCommercialPlantRepository(),
            "file_load_control": InMemoryFileLoadControlRepository(seed_history=True)}  # el sandbox arranca con historico ficticio

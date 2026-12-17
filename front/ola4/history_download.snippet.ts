/**
 * FRONT REAL (Angular) - SNIPPET, NO COMPILADO. HU TO_117. Boton y selector de fechas en el formulario `single-form` de los 5
 * parametros de valor unico; el codigo real (componente del single-form, personalParameters.service.ts) NO esta en este repositorio.
 * Nombres de componente, servicio y roles: NO_DEFINIDO, confirmar contra el codigo real.
 */
import { saveAs } from 'file-saver'; // ya usado por el modulo segun Kora

export const HISTORY_DOWNLOAD_PARAMS = ['penalty_cred_acc', 'usury_rate', 'currentDeposists_percentageAv', 'pi_max_value', 'min_rate_padlock'];

/* En el template del single-form (solo si HISTORY_DOWNLOAD_PARAMS incluye definition.serviceType Y el usuario es Administrador Pricing Personas):
 *   <input type="date" [(ngModel)]="fechaInicio" required> <input type="date" [(ngModel)]="fechaFin" required>
 *   <button (click)="descargarHistorico()" [disabled]="!fechaInicio || !fechaFin">Descargar histórico</button>
 */
// descargarHistorico(): rango obligatorio; fechaFin >= fechaInicio (se puede incluir hoy); si el backend responde 400 mostrar su mensaje.
//   this.personalParametersService.getPersonalAudit(this.definition.serviceType, fechaInicio, fechaFin)   // YA recibe el rango (Kora)
//     -> si la respuesta es {sin_datos:true} mostrar "Sin información para el rango seleccionado" y NO generar archivo (S117-4)
//     -> si no, saveAs(blob, `historico_${serviceType}_${fechaInicio}_${fechaFin}.xlsx`)
// El Excel lo arma el BACKEND (columnas Producto, Usuario que hizo el cargue, Fecha de cargue, Valor cargado; orden descendente).
// Alternativa: armar el Excel en el front con la libreria xlsx que ya use el modulo (decision de arquitectura abierta, Q-117-6).

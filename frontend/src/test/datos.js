export const EDICION = {
  id: 7,
  slug: "diplomatura-2027",
  nombre: "Cohorte abril 2027",
  fecha_inicio: "2027-04-05",
  fecha_fin: "2027-09-17",
  lugar_presencial: "San Miguel de Tucumán",
  inscripcion_abierta: true,
  hay_lugar: true,
  curso: { nombre: "Diplomatura en Formación Integral en Telar", bajada: "Un año de telar", descripcion: "", modalidad: "hibrida" },
  escuela: { nombre: "Sapikuna", email_contacto: "hola@sapikuna.test", whatsapp: "" },
  planes: [
    { id: 1, nombre: "Pago único", descripcion: "Sin matrícula", moneda: "ARS", tipo: "unico", monto_matricula: null, monto_cuota: "670000.00", cantidad_cuotas: 1, fecha_primera_cuota: null, total: "670000.00" },
    { id: 2, nombre: "Matrícula + cuotas", descripcion: "", moneda: "ARS", tipo: "matricula_cuotas", monto_matricula: "90000.00", monto_cuota: "100000.00", cantidad_cuotas: 6, fecha_primera_cuota: "2027-04-10", total: "690000.00" },
  ],
};

export function inscripcion(extra = {}) {
  return {
    id: 33,
    estado: "pendiente_pago",
    estado_display: "Pago pendiente",
    edicion: { id: 7, slug: "diplomatura-2027", nombre: "Cohorte abril 2027", curso: "Diplomatura en Formación Integral en Telar", fecha_inicio: "2027-04-05" },
    plan: { id: 2, nombre: "Matrícula + cuotas", moneda: "ARS", tipo: "matricula_cuotas" },
    reserva_vence_en: "2027-01-10T15:00:00Z",
    confirmada_en: null,
    pagos: [],
    checkout_url: null,
    created_at: "2027-01-10T14:00:00Z",
    ...extra,
  };
}

export function usuario(permisos = {}) {
  return {
    id: 1,
    email: "rosa@ejemplo.com",
    first_name: "Rosa",
    last_name: "Paz",
    permisos: { puede_ver_inscripciones: false, puede_exportar_inscripciones: false, puede_gestionar_inscripciones: false, ...permisos },
  };
}

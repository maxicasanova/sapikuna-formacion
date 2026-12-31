# Residencias, videos en la galería e Instagram

Pedido de Marisa (audios del 2026-12-30). Fuera de esta entrega: el nombre de la formación y el plan en dólares (los define ella).

## 1. Videos en la galería de "La escuela"
- Hasta 12 videos de YouTube con título, además de las 24 fotos. Se guarda solo el link normalizado (`https://youtu.be/<id>`); cualquier otro dominio se rechaza.
- Se muestran con `youtube-nocookie.com`. Los videos tienen que ser públicos o "no listados".

## 2. Instagram
- Dos cuentas opcionales: la de la formación y la del taller. Se cargan en Configuración → Contacto (`@usuario` o el link) y se guarda el usuario.
- Se muestran al pie de todas las páginas y en "La escuela". Sin cargar, no aparecen.

## 3. Residencias y especializaciones
- La escuela carga cada propuesta (nombre, descripción, lugar, fecha en texto libre, por ejemplo "Septiembre 2027, a confirmar") y decide si se ve. Nace oculta. Permiso: `puede_gestionar_oferta`.
- Página pública `/residencias`. El menú la muestra solo si hay al menos una visible.
- "Me interesa": nombre, email y aceptación. **No es una inscripción, no reserva lugar y no cobra.** Mismo resguardo que "Avisame cuando abra": respuesta siempre igual, límite por IP, tope diario y campo trampa.
- Una persona puede anotarse en varias residencias y en la lista de la formación; en cada lista cuenta una sola vez mientras esté pendiente.
- Panel → Interesadas: se elige la lista. Avisar manda **un** email a cada pendiente con la fecha, el lugar y la descripción cargados. Requiere la residencia visible y con fecha escrita. Las listas no se mezclan: el aviso de apertura de la formación no les llega a quienes solo se anotaron a una residencia, ni al revés.
- Una residencia con gente anotada no se borra (409): se oculta.

## Criterios de aceptación
Cubiertos en `interesadas/tests/test_residencias.py`, `escuelas/tests/test_pagina_escuela.py`, `Residencias.test.jsx`, `Interesadas.test.jsx` y `LaEscuela.test.jsx`.

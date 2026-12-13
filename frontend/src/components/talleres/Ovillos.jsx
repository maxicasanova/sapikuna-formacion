/** Nivel del taller con los ovillos que usa la escuela (1 a 4). */
export default function Ovillos({ nivel }) {
  return (
    <span className="whitespace-nowrap" role="img" aria-label={`Dificultad ${nivel} de 4`} title={`Dificultad ${nivel} de 4`}>
      {"🧶".repeat(nivel)}
    </span>
  );
}

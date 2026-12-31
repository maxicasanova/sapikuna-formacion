/** Video de YouTube insertado sin cookies de seguimiento (youtube-nocookie).
 * Recibe solo el id: el backend nunca guarda otro dominio. */
export default function VideoYoutube({ id, titulo }) {
  if (!/^[A-Za-z0-9_-]{11}$/.test(id ?? "")) return null;
  return (
    <div className="relative w-full aspect-video rounded-xl overflow-hidden bg-black">
      <iframe
        className="absolute inset-0 w-full h-full"
        src={`https://www.youtube-nocookie.com/embed/${id}?rel=0`}
        title={titulo}
        allow="accelerometer; encrypted-media; gyroscope; picture-in-picture; fullscreen"
        referrerPolicy="strict-origin-when-cross-origin"
        allowFullScreen
        loading="lazy"
      />
    </div>
  );
}

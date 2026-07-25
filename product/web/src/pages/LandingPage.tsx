import { ArrowRight, AudioLines, Route } from "lucide-react";
import { Link } from "react-router-dom";

export default function LandingPage() {
  return (
    <section className="landing-foundation">
      <div className="eyebrow">
        <AudioLines aria-hidden="true" size={15} />
        Ruta adaptativa · AWS Cloud Practitioner
      </div>
      <h1>
        Tu error cambia
        <span> el camino.</span>
      </h1>
      <p>
        CloudPath escucha cómo aprendes, convierte tus respuestas en señales y
        reorganiza una ruta que puedes entender y comprobar.
      </p>
      <div className="hero-actions">
        <Link className="button button-primary" to="/interview">
          Construir mi ruta
          <ArrowRight aria-hidden="true" size={17} />
        </Link>
        <span className="route-proof">
          <Route aria-hidden="true" size={17} />
          8 nodos · 1 ruta viva
        </span>
      </div>
    </section>
  );
}

import { Link, useNavigate } from "react-router-dom";

import "../styles/react-flow.css";
import { LearningMap } from "../features/route/LearningMap";
import { useSession } from "../state/SessionProvider";

export default function RoutePage() {
  const { state } = useSession();
  const navigate = useNavigate();
  const route = state.route;

  return (
    <div className="route-page">
      <header className="route-page__header">
        <h1>Tu ruta Cloud Practitioner</h1>
        {route ? (
          <p className="route-page__lead">
            Sigue el paso actual. La ruta se recalibra cuando tu evidencia
            cambia.
          </p>
        ) : null}
      </header>

      {route ? (
        <LearningMap
          route={route}
          onOpenNode={(nodeId) => navigate(`/lesson/${nodeId}`)}
        />
      ) : (
        <section className="route-page__empty" aria-label="Sin ruta todavía">
          <p>
            Todavía no tienes una ruta. Completa la entrevista para construir
            tu trayectoria personalizada.
          </p>
          <Link className="button button-primary" to="/interview">
            Construir mi ruta
          </Link>
        </section>
      )}
    </div>
  );
}

import demoProfileJson from "../../src/contracts/generated/fixtures/demo-profile.json";
import demoRouteJson from "../../src/contracts/generated/fixtures/demo-route.json";
import type {
  LearnerProfile,
  RouteState,
} from "../../src/contracts/generated/contracts";
import {
  readPersistedSession,
  STORAGE_KEY,
  toPersistedSession,
} from "../../src/state/persistence";
import { initialSessionState } from "../../src/state/sessionTypes";

describe("session persistence", () => {
  it("omits transcript and provider state", () => {
    const persisted = toPersistedSession({
      ...initialSessionState,
      profile: demoProfileJson as LearnerProfile,
      route: demoRouteJson as RouteState,
      transcript: "contenido que no debe persistir",
      providerMode: "degraded",
    });

    expect(persisted).not.toHaveProperty("transcript");
    expect(persisted).not.toHaveProperty("providerMode");
  });

  it("returns null for invalid JSON without deleting the original", () => {
    const storage = {
      getItem: vi.fn(() => "{broken"),
    };

    expect(readPersistedSession(storage)).toBeNull();
    expect(storage.getItem).toHaveBeenCalledWith(STORAGE_KEY);
  });

  it("returns null when browser storage is unavailable", () => {
    const storage = {
      getItem: vi.fn(() => {
        throw new DOMException("Blocked", "SecurityError");
      }),
    };

    expect(readPersistedSession(storage)).toBeNull();
  });

  it("restores a version-one snapshot", () => {
    const snapshot = {
      schemaVersion: 1,
      profile: demoProfileJson,
      route: demoRouteJson,
      attempts: [],
    };
    const storage = {
      getItem: vi.fn(() => JSON.stringify(snapshot)),
    };

    expect(readPersistedSession(storage)).toEqual(snapshot);
  });
});

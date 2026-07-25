import demoProfileJson from "../../src/contracts/generated/fixtures/demo-profile.json";
import demoRouteJson from "../../src/contracts/generated/fixtures/demo-route.json";
import type {
  AdaptationDecision,
  LearnerProfile,
  ProfileResponse,
  RouteState,
} from "../../src/contracts/generated/contracts";
import { sessionReducer } from "../../src/state/sessionReducer";
import {
  initialSessionState,
  type SessionState,
} from "../../src/state/sessionTypes";

const demoProfile = demoProfileJson as LearnerProfile;
const demoRoute = demoRouteJson as RouteState;

const profileResponse: ProfileResponse = {
  profile: demoProfile,
  route: demoRoute,
  degraded: true,
  source: "deterministic",
};

describe("sessionReducer", () => {
  it("stores a profile response without mutating the previous state", () => {
    const next = sessionReducer(initialSessionState, {
      type: "profile/loaded",
      payload: profileResponse,
    });

    expect(next.route?.routeVersion).toBe(1);
    expect(next.providerMode).toBe("degraded");
    expect(initialSessionState.route).toBeNull();
  });

  it("replaces an interview answer with the same question id", () => {
    const answered = sessionReducer(initialSessionState, {
      type: "interview/answered",
      payload: { questionId: "goal", answer: "Primera meta" },
    });
    const corrected = sessionReducer(answered, {
      type: "interview/answered",
      payload: { questionId: "goal", answer: "Aprobar Cloud Practitioner" },
    });

    expect(corrected.interviewAnswers).toEqual([
      { questionId: "goal", answer: "Aprobar Cloud Practitioner" },
    ]);
  });

  it("rejects an adaptation for a stale route version", () => {
    const routeV2 = { ...demoRoute, routeVersion: 2 } as RouteState;
    const state: SessionState = {
      ...initialSessionState,
      route: routeV2,
    };
    const staleDecision: AdaptationDecision = {
      requestRouteVersion: 1,
      diagnosis: "Stale",
      rationale: "The route already changed.",
      operations: [],
    };

    expect(
      sessionReducer(state, {
        type: "adaptation/accepted",
        payload: staleDecision,
      }),
    ).toBe(state);
  });
});

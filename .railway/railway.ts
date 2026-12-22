/* The Railway project. After editing: `npm install` in this folder once, then from the repo root run
 * `railway config plan`, read it, then `railway config apply`.
 *
 * Anything left out of `resources` is DELETED on apply, the data volume included. Check that the
 * plan names the project FerryCast. Variables, and so secrets, are set in Railway and not here:
 *   ANTHROPIC_API_KEY                 only needed for `ferrycast check`
 *   FERRYCAST_WEBCAM_SLT / _ERL       optional; overrides the committed config
 *   FERRYCAST_BASE_URL                optional; the public https:// origin, for link previews
 * PORT is injected by Railway.
 *
 * One service does everything: the web UI and the scheduler share a container, so the SQLite
 * database has a single writer and only one volume is needed. */
import { defineRailway, github, project, service, volume } from "railway/iac";

export default defineRailway(() => {
  const ferrycastVolume = volume("ferrycast-volume", { alerts: { usage: { "100": {}, "80": {}, "95": {} } }, allowOnlineResize: true, region: "us-west2", sizeMB: 50000 });
  const ferrycast = service("ferrycast", {
    source: github("seanmck/ferrycast", { branch: "main", checkSuites: false }),
    build: { buildEnvironment: "V3", builder: "DOCKERFILE", dockerfilePath: "Dockerfile" },
    start: "ferrycast run",
    healthcheck: "/healthz",
    healthcheckTimeout: 30,
    deploy: { restartPolicyType: "ON_FAILURE", restartPolicyMaxRetries: 10 },
    // SQLite has one writer, so never run two instances against the same volume.
    replicas: { "us-west2": 1 },
    domains: ["ferrycast.seanmckenna.app"],
    volumeMounts: { "/data": { ...ferrycastVolume, backupSchedules: ["DAILY", "WEEKLY"] } },
  });

  return project("FerryCast", {
    variables: { managed: false },
    resources: [ferrycast, ferrycastVolume],
  });
});

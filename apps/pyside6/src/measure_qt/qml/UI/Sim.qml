pragma Singleton
import QtQuick

// Measurement state machine: idle -> scanning <-> paused -> processing -> completed.
// Driven by a FrameAnimation in Main.qml (tick(dt) once per rendered frame).
QtObject {
    id: sim

    property var mock: null
    readonly property var cfg: mock ? mock.config : null
    readonly property var samples: mock ? mock.samples : null

    property string phase: "idle"
    property real elapsed: 0        // scan time [s]
    property real angle: 0          // platform angle [deg]
    property real processing: 0
    property real revealT: 0        // seconds since completion
    property real homingFrom: 0
    property real homingT: -1

    // view state
    property string view: "3d"
    property int cameraNonce: 0
    property bool showPoints: true
    property bool showSolid: true
    property string chartMode: "distance"
    property bool chartOpen: true
    property real chartHeight: 176
    property bool settingsOpen: false
    property bool calibrationOpen: false

    // simulated settings
    property string port: cfg ? cfg.settings.port : ""
    property int baud: cfg ? cfg.settings.baud : 115200
    property int rpm: cfg ? cfg.settings.rpm : 6
    property int rate: cfg ? cfg.settings.rate : 100
    property int minStrength: cfg ? cfg.settings.minStrength : 100

    readonly property bool running: phase === "scanning" || phase === "paused" || phase === "processing"
    readonly property int sampleIndex: (!samples || phase === "idle") ? -1
        : Math.min(samples.t.length - 1, Math.floor(elapsed * cfg.scan.rate))
    readonly property real progress: !cfg ? 0 : (phase === "processing" || phase === "completed") ? 1 : elapsed / cfg.scan.duration
    readonly property var estimate: (mock && (phase === "scanning" || phase === "paused" || phase === "processing"))
        ? mock.estimates[Math.min(100, Math.floor(progress * 100))] : null
    readonly property var values: phase === "completed" ? mock.result.dimensions : estimate
    readonly property bool sensorsLive: sampleIndex >= 0 && (phase === "scanning" || phase === "paused")

    readonly property var beamSegments: {
        if (!sensorsLive) return [];
        const H = cfg.sensors.horizontal.origin, V = cfg.sensors.vertical.origin;
        const h = samples.h[sampleIndex], v = samples.v[sampleIndex];
        const out = [];
        if (h > 0) out.push(H[0], H[1], H[2], H[0] - h, H[1], H[2]);
        if (v > 0) out.push(V[0], V[1], V[2], V[0], V[1], V[2] - v);
        return out;
    }

    readonly property var phaseLabel: ({ idle: "Idle", scanning: "Scanning", paused: "Paused", processing: "Processing", completed: "Completed" })

    function ease(t) { t = Math.max(0, Math.min(1, t)); return 1 - Math.pow(1 - t, 3); }

    function fmt(v, decimals, signed) {
        const s = Math.abs(v).toFixed(decimals === undefined ? 1 : decimals);
        if (signed) return (v < 0 ? "−" : "+") + s;
        return v < 0 ? "−" + s : s;
    }

    function primary() {
        if (phase === "scanning") phase = "paused";
        else if (phase === "paused") phase = "scanning";
        else if (phase === "idle" || phase === "completed") {
            elapsed = 0; angle = 0; processing = 0; revealT = 0; homingT = -1;
            phase = "scanning";
        }
    }

    function stop() {
        if (!running) return;
        homingFrom = angle;
        homingT = angle > 0.01 ? 0 : -1;
        elapsed = 0; processing = 0;
        phase = "idle";
    }

    function setView(v) { view = v; cameraNonce++; }
    function resetCamera() { view = "3d"; cameraNonce++; }

    function tick(dt) {
        if (!cfg) return;
        if (phase === "scanning") {
            elapsed = Math.min(cfg.scan.duration, elapsed + dt);
            angle = elapsed / cfg.scan.duration * cfg.scan.range;
            if (elapsed >= cfg.scan.duration) { processing = 0; phase = "processing"; }
        } else if (phase === "processing") {
            processing += dt;
            if (processing >= cfg.scan.processing) { revealT = 0; phase = "completed"; }
        } else if (phase === "completed") {
            if (revealT < 2) revealT += dt;
        } else if (homingT >= 0) {
            homingT = Math.min(1, homingT + dt / 0.9);
            angle = homingFrom * (1 - ease(homingT));
            if (homingT >= 1) homingT = -1;
        }
    }
}

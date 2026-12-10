pragma Singleton
import QtQuick

// What the window shows. The measurement itself lives in Device (device.py).
QtObject {
    property string view: "3d"
    property int cameraNonce: 0
    property bool showPoints: true
    property bool showSolid: true
    property bool showRuler: false
    property string chartMode: "distance"
    property bool chartOpen: true
    property real chartHeight: 184
    property bool settingsOpen: false
    property bool calibrationOpen: false
    property bool historyOpen: false

    function ease(t) { t = Math.max(0, Math.min(1, t)); return 1 - Math.pow(1 - t, 3); }

    function fmt(v, decimals, signed) {
        const s = Math.abs(v).toFixed(decimals === undefined ? 1 : decimals);
        if (signed) return (v < 0 ? "−" : "+") + s;
        return v < 0 ? "−" + s : s;
    }

    function setView(v) { view = v; cameraNonce++; }
}

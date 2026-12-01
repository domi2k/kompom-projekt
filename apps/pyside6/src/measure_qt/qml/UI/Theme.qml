pragma Singleton
import QtQuick

// Colors come from shared/design-tokens.json. Every color animates when the
// theme flips, which also re-colors the 3D materials bound to them.
QtObject {
    id: theme
    property var tokens: ({})
    property bool dark: true

    readonly property var t: tokens.themes ? (dark ? tokens.themes.dark : tokens.themes.light) : null
    readonly property var s: t ? t.scene : null
    readonly property var ch: t ? t.chart : null

    readonly property string sans: "Geist"
    readonly property string mono: "Geist Mono"
    readonly property int duration: 240

    // "#RRGGBBAA" (CSS) -> "#AARRGGBB" (Qt)
    function qc(hex) {
        if (!hex) return "#000000";
        return hex.length === 9 ? "#" + hex.substr(7, 2) + hex.substr(1, 6) : hex;
    }

    property color background: qc(t ? t.background : "#09090B")
    property color viewport: qc(t ? t.viewport : "#0C0C0E")
    property color foreground: qc(t ? t.foreground : "#EDEDEF")
    property color muted: qc(t ? t.muted : "#8B8B94")
    property color subtle: qc(t ? t.subtle : "#5A5A63")
    property color border: qc(t ? t.border : "#202024")
    property color borderStrong: qc(t ? t.borderStrong : "#2E2E33")
    property color hover: qc(t ? t.hover : "#18181B")
    property color pressed: qc(t ? t.pressed : "#222226")
    property color primary: qc(t ? t.primary : "#EDEDEF")
    property color primaryForeground: qc(t ? t.primaryForeground : "#09090B")
    property color accent: qc(t ? t.accent : "#7AA2F7")
    property color accentMuted: qc(t ? t.accentMuted : "#337AA2F7")
    property color overlay: qc(t ? t.overlay : "#A6000000")
    property color popover: qc(t ? t.popover : "#0F0F11")

    property color gridMinor: qc(s ? s.gridMinor : "#16161A")
    property color gridMajor: qc(s ? s.gridMajor : "#232328")
    property color platform: qc(s ? s.platform : "#2A2A2F")
    property color platformEdge: qc(s ? s.platformEdge : "#3A3A40")
    property color frame: qc(s ? s.frame : "#3A3A40")
    property color sensor: qc(s ? s.sensor : "#4A4A52")
    property color object: qc(s ? s.object : "#8A8A92")
    property color model: qc(s ? s.model : "#7AA2F7")
    property color points: qc(s ? s.points : "#7AA2F7")
    property color beam: qc(s ? s.beam : "#7AA2F7")
    property color bbox: qc(s ? s.bbox : "#8B8B94")
    property color dimension: qc(s ? s.dimension : "#EDEDEF")
    property color axisX: qc(s ? s.axisX : "#C8645E")
    property color axisY: qc(s ? s.axisY : "#6FA86F")
    property color axisZ: qc(s ? s.axisZ : "#6286C8")

    property color chartH: qc(ch ? ch.horizontal : "#7AA2F7")
    property color chartV: qc(ch ? ch.vertical : "#A1A1AA")
    property color chartGrid: qc(ch ? ch.grid : "#1A1A1E")

    Behavior on background { ColorAnimation { duration: theme.duration; easing.type: Easing.OutCubic } }
    Behavior on viewport { ColorAnimation { duration: theme.duration; easing.type: Easing.OutCubic } }
    Behavior on foreground { ColorAnimation { duration: theme.duration; easing.type: Easing.OutCubic } }
    Behavior on muted { ColorAnimation { duration: theme.duration; easing.type: Easing.OutCubic } }
    Behavior on subtle { ColorAnimation { duration: theme.duration; easing.type: Easing.OutCubic } }
    Behavior on border { ColorAnimation { duration: theme.duration; easing.type: Easing.OutCubic } }
    Behavior on borderStrong { ColorAnimation { duration: theme.duration; easing.type: Easing.OutCubic } }
    Behavior on hover { ColorAnimation { duration: theme.duration; easing.type: Easing.OutCubic } }
    Behavior on pressed { ColorAnimation { duration: theme.duration; easing.type: Easing.OutCubic } }
    Behavior on primary { ColorAnimation { duration: theme.duration; easing.type: Easing.OutCubic } }
    Behavior on primaryForeground { ColorAnimation { duration: theme.duration; easing.type: Easing.OutCubic } }
    Behavior on accent { ColorAnimation { duration: theme.duration; easing.type: Easing.OutCubic } }
    Behavior on popover { ColorAnimation { duration: theme.duration; easing.type: Easing.OutCubic } }
    Behavior on gridMinor { ColorAnimation { duration: theme.duration; easing.type: Easing.OutCubic } }
    Behavior on gridMajor { ColorAnimation { duration: theme.duration; easing.type: Easing.OutCubic } }
    Behavior on platform { ColorAnimation { duration: theme.duration; easing.type: Easing.OutCubic } }
    Behavior on platformEdge { ColorAnimation { duration: theme.duration; easing.type: Easing.OutCubic } }
    Behavior on frame { ColorAnimation { duration: theme.duration; easing.type: Easing.OutCubic } }
    Behavior on sensor { ColorAnimation { duration: theme.duration; easing.type: Easing.OutCubic } }
    Behavior on object { ColorAnimation { duration: theme.duration; easing.type: Easing.OutCubic } }
    Behavior on model { ColorAnimation { duration: theme.duration; easing.type: Easing.OutCubic } }
    Behavior on points { ColorAnimation { duration: theme.duration; easing.type: Easing.OutCubic } }
    Behavior on beam { ColorAnimation { duration: theme.duration; easing.type: Easing.OutCubic } }
    Behavior on bbox { ColorAnimation { duration: theme.duration; easing.type: Easing.OutCubic } }
    Behavior on dimension { ColorAnimation { duration: theme.duration; easing.type: Easing.OutCubic } }
    Behavior on chartH { ColorAnimation { duration: theme.duration; easing.type: Easing.OutCubic } }
    Behavior on chartV { ColorAnimation { duration: theme.duration; easing.type: Easing.OutCubic } }
    Behavior on chartGrid { ColorAnimation { duration: theme.duration; easing.type: Easing.OutCubic } }

    // Unlit materials get sRGB-encoded on output; pre-linearize so lines and
    // points show the exact token color.
    function lin(c) {
        return Qt.rgba(Math.pow(c.r, 2.2), Math.pow(c.g, 2.2), Math.pow(c.b, 2.2), c.a);
    }

    function icon(name, color, stroke, fill) {
        return "image://icon/" + name + "/" + color.toString().substr(1) + "/" + (stroke || 1.75) + (fill ? "/fill" : "");
    }
}

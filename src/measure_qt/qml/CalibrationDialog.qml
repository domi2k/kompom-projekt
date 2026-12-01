import QtQuick
import UI

ModalDialog {
    id: dlg
    title: "Calibration"
    visible: Sim.calibrationOpen
    onClosed: {
        Sim.calibrationOpen = false;
        if (state !== "running") { state = "ready"; progress = 0; }
    }
    readonly property var c: Sim.cfg.calibration
    property string state: "ready"    // ready | running | done
    property real progress: 0
    property real now: 0

    // deterministic jitter of the simulated live readings
    function jitter(t, k) { return 0.22 * Math.sin(t * 7.3 + k) + 0.12 * Math.sin(t * 13.1 + 2 * k); }
    readonly property bool corrected: state === "done"
    readonly property real h: (corrected ? Number(refH.text) : c.rawHorizontal) + jitter(now, 0) * (corrected ? 0.4 : 1)
    readonly property real v: (corrected ? Number(refV.text) : c.rawVertical) + jitter(now, 1.7) * (corrected ? 0.4 : 1)

    FrameAnimation {
        running: dlg.visible
        onTriggered: {
            dlg.now += frameTime;
            if (dlg.state === "running") {
                dlg.progress = Math.min(1, dlg.progress + frameTime / dlg.c.duration);
                if (dlg.progress >= 1) dlg.state = "done";
            }
        }
    }

    component RefRow: Item {
        property string label
        property alias field: f
        width: parent ? parent.width : 300
        height: 32
        Text { anchors.verticalCenter: parent.verticalCenter; text: parent.label; color: Theme.muted; font.family: Theme.sans; font.pixelSize: 13 }
        Field {
            id: f
            anchors.right: unit.left
            anchors.rightMargin: 6
            width: 106
            height: 32
            horizontalAlignment: TextInput.AlignRight
            enabled: dlg.state !== "running"
        }
        Text { id: unit; anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter; width: 20; text: "mm"; color: Theme.subtle; font.family: Theme.mono; font.pixelSize: 12 }
    }
    component ReadRow: Item {
        property string label
        property real value
        width: parent ? parent.width : 300
        height: 24
        Text { anchors.verticalCenter: parent.verticalCenter; text: parent.label; color: Theme.muted; font.family: Theme.sans; font.pixelSize: 13 }
        Text { anchors.right: u.left; anchors.rightMargin: 6; anchors.verticalCenter: parent.verticalCenter; text: Sim.fmt(parent.value, 1, false); color: Theme.foreground; font.family: Theme.mono; font.pixelSize: 13 }
        Text { id: u; anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter; width: 20; text: "mm"; color: Theme.subtle; font.family: Theme.mono; font.pixelSize: 12 }
    }

    RefRow { id: rh; label: "Horizontal reference"; Component.onCompleted: field.text = dlg.c.referenceHorizontal.toFixed(1) }
    RefRow { id: rv; label: "Vertical reference"; Component.onCompleted: field.text = dlg.c.referenceVertical.toFixed(1) }
    property alias refH: rh.field
    property alias refV: rv.field
    Item { width: 1; height: 2 }
    Hairline { width: parent.width }
    Item { width: 1; height: 2 }
    ReadRow { label: "Horizontal reading"; value: dlg.h }
    ReadRow { label: "Vertical reading"; value: dlg.v }
    Item { width: 1; height: 6 }
    ProgressLine { width: parent.width; value: dlg.progress }
    Item {
        width: parent.width
        height: 20
        Text {
            anchors.verticalCenter: parent.verticalCenter
            text: dlg.state === "done" ? "H " + Sim.fmt(dlg.c.offsetHorizontal, 1, true) + " · V " + Sim.fmt(dlg.c.offsetVertical, 1, true) + " mm"
                : dlg.state === "running" ? Math.floor(dlg.progress * 100) + "%" : ""
            color: Theme.muted
            font.family: Theme.mono
            font.pixelSize: 12
        }
        Text {
            anchors.right: parent.right
            anchors.verticalCenter: parent.verticalCenter
            visible: dlg.state === "done"
            text: "±" + dlg.c.residual.toFixed(1) + " mm"
            color: Theme.muted
            font.family: Theme.mono
            font.pixelSize: 12
        }
    }
    UiButton {
        width: parent.width
        text: dlg.state === "running" ? "Calibrating…" : dlg.state === "done" ? "Recalibrate" : "Start calibration"
        enabledState: dlg.state !== "running"
        onClicked: { dlg.progress = 0; dlg.state = "running"; }
    }
}

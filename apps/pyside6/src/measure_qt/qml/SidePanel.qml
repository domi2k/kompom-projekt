import QtQuick
import UI

Rectangle {
    id: panel
    color: Theme.background

    Hairline { anchors.left: parent.left; anchors.top: parent.top; anchors.bottom: parent.bottom; width: 1 }

    readonly property var v: Sim.values
    readonly property bool final: Sim.phase === "completed"
    readonly property string tone: !v ? "none" : final ? "default" : "muted"
    readonly property int dur: final ? 700 : 250

    Column {
        id: top
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.top: parent.top
        anchors.leftMargin: 16
        anchors.rightMargin: 16
        anchors.topMargin: 10

        Item {
            width: parent.width
            height: 32
            Rectangle {
                id: dot
                width: 6; height: 6; radius: 3
                color: Theme.accent
                anchors.verticalCenter: parent.verticalCenter
            }
            Text {
                id: status
                anchors.left: dot.right
                anchors.leftMargin: 8
                anchors.verticalCenter: parent.verticalCenter
                text: "Connected"
                color: Theme.foreground
                font.family: Theme.sans
                font.pixelSize: 12
            }
            Text {
                anchors.left: status.right
                anchors.leftMargin: 8
                anchors.verticalCenter: parent.verticalCenter
                text: Sim.port.replace("/dev/", "")
                color: Theme.subtle
                font.family: Theme.mono
                font.pixelSize: 11
            }
            IconButton {
                anchors.right: parent.right
                anchors.rightMargin: -6
                anchors.verticalCenter: parent.verticalCenter
                icon: "settings"
                onClicked: Sim.settingsOpen = true
            }
        }
        Item { width: 1; height: 8 }
        Hairline { width: parent.width }
        Item { width: 1; height: 8 }

        ValueRow { width: parent.width; label: "Length"; unit: "mm"; has: !!panel.v; value: panel.v ? panel.v.length : 0; tone: panel.tone; duration: panel.dur }
        ValueRow { width: parent.width; label: "Width"; unit: "mm"; has: !!panel.v; value: panel.v ? panel.v.width : 0; tone: panel.tone; duration: panel.dur }
        ValueRow { width: parent.width; label: "Height"; unit: "mm"; has: !!panel.v; value: panel.v ? panel.v.height : 0; tone: panel.tone; duration: panel.dur }
        ValueRow { width: parent.width; label: "Position X"; unit: "mm"; signed: true; has: !!panel.v; value: panel.v ? panel.v.x : 0; tone: panel.tone; duration: panel.dur }
        ValueRow { width: parent.width; label: "Position Y"; unit: "mm"; signed: true; has: !!panel.v; value: panel.v ? panel.v.y : 0; tone: panel.tone; duration: panel.dur }
        ValueRow { width: parent.width; label: "Orientation"; unit: "°"; has: !!panel.v; value: panel.v ? panel.v.orientation : 0; tone: panel.tone; duration: panel.dur }

        Item { width: 1; height: 8 }
        Hairline { width: parent.width }
        Item { width: 1; height: 8 }

        Item {
            width: parent.width
            height: 26
            Text {
                id: phaseText
                anchors.verticalCenter: parent.verticalCenter
                text: Sim.phaseLabel[Sim.phase]
                color: Theme.muted
                font.family: Theme.sans
                font.pixelSize: 12
                // swap animation when the phase changes
                property string shown: Sim.phase
                onTextChanged: swap.restart()
                SequentialAnimation {
                    id: swap
                    NumberAnimation { target: phaseText; property: "opacity"; from: 0; to: 1; duration: 150 }
                }
                Behavior on y { NumberAnimation { duration: 150 } }
            }
            Text {
                anchors.right: pct.left
                anchors.verticalCenter: parent.verticalCenter
                text: Math.floor(Sim.progress * 100)
                color: Theme.foreground
                font.family: Theme.mono
                font.pixelSize: 12
            }
            Text {
                id: pct
                anchors.right: parent.right
                anchors.verticalCenter: parent.verticalCenter
                width: 28
                leftPadding: 6
                text: "%"
                color: Theme.subtle
                font.family: Theme.mono
                font.pixelSize: 11
            }
        }
        Item { width: 1; height: 4 }
        ProgressLine {
            width: parent.width
            value: Sim.progress
            pulse: Sim.phase === "processing"
            fillColor: Sim.phase === "completed" ? Qt.rgba(Theme.foreground.r, Theme.foreground.g, Theme.foreground.b, 0.7) : Theme.accent
        }
        Item { width: 1; height: 10 }

        readonly property int i: Sim.sampleIndex
        function reading(d, s) { return s < Sim.minStrength ? "—" : Sim.fmt(d, 1, false); }
        ValueRow {
            width: parent.width; label: "Platform"; unit: "°"
            textOverride: Sim.fmt(Sim.angle % 360, 1, false)
            tone: Sim.phase === "idle" && Sim.angle === 0 ? "none" : "default"
        }
        ValueRow {
            width: parent.width; label: "Horizontal"; unit: "mm"
            readonly property bool live: top.i >= 0
            textOverride: live ? top.reading(Sim.samples.h[top.i], Sim.samples.hs[top.i]) : "—"
            tone: live ? "default" : "none"
        }
        ValueRow {
            width: parent.width; label: "Vertical"; unit: "mm"
            readonly property bool live: top.i >= 0
            textOverride: live ? top.reading(Sim.samples.v[top.i], Sim.samples.vs[top.i]) : "—"
            tone: live ? "default" : "none"
        }
    }

    Column {
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.bottom: parent.bottom
        anchors.margins: 16
        spacing: 8
        Row {
            width: parent.width
            spacing: 8
            UiButton {
                width: (parent.width - 8) / 2
                text: Sim.phase === "scanning" ? "Pause" : Sim.phase === "paused" ? "Resume" : "Start"
                icon: Sim.phase === "scanning" ? "pause" : "play"
                iconFill: true
                iconSize: 13
                enabledState: Sim.phase !== "processing"
                onClicked: Sim.primary()
            }
            UiButton {
                width: (parent.width - 8) / 2
                variant: "outline"
                text: "Stop"
                icon: "square"
                iconFill: true
                iconSize: 11
                enabledState: Sim.running
                onClicked: Sim.stop()
            }
        }
        UiButton {
            width: parent.width
            variant: "outline"
            text: "Calibrate"
            icon: "crosshair"
            enabledState: !Sim.running
            onClicked: Sim.calibrationOpen = true
        }
    }
}

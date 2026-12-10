import QtQuick
import Measure
import UI

Rectangle {
    id: panel
    color: Theme.background

    Hairline { anchors.left: parent.left; anchors.top: parent.top; anchors.bottom: parent.bottom; width: 1 }

    readonly property var v: Device.result
    readonly property string tone: v ? "default" : "none"
    readonly property bool connected: Device.phase !== "disconnected" && Device.phase !== "connecting"
    readonly property real progress: scanning ? Device.angle / 360 : Device.phase === "processing" || Device.phase === "completed" || Device.opened ? 1 : 0
    readonly property bool scanning: Device.phase === "scanning"
    readonly property bool ready: Device.phase === "idle" || Device.phase === "completed"
    readonly property var phaseLabel: ({ disconnected: "Not connected", connecting: "Connecting", idle: "Idle", scanning: "Scanning", processing: "Processing", completed: "Completed" })

    // last reading of each lidar
    property string sideReading: "—"
    property string topReading: "—"
    Connections {
        target: Device
        function onSampled(sensor, angle, distance, strength, valid) { panel[sensor + "Reading"] = valid ? String(distance) : "—"; }
    }

    Column {
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.top: parent.top
        anchors.leftMargin: 16
        anchors.rightMargin: 16
        anchors.topMargin: 16

        Item {
            width: parent.width
            height: 32
            Rectangle {
                id: dot
                width: 6; height: 6; radius: 3
                color: panel.connected ? Theme.accent : Theme.subtle
                anchors.verticalCenter: parent.verticalCenter
            }
            Text {
                id: status
                anchors.left: dot.right
                anchors.leftMargin: 8
                anchors.verticalCenter: parent.verticalCenter
                text: panel.connected ? "Connected" : panel.phaseLabel[Device.phase]
                color: Theme.foreground
                font.family: Theme.sans
                font.pixelSize: 13
            }
            Text {
                anchors.left: status.right
                anchors.leftMargin: 8
                anchors.verticalCenter: parent.verticalCenter
                text: Device.port.replace("/dev/", "")
                color: Theme.subtle
                font.family: Theme.mono
                font.pixelSize: 12
            }
            IconButton {
                anchors.right: parent.right
                anchors.rightMargin: -6
                anchors.verticalCenter: parent.verticalCenter
                icon: "settings"
                onClicked: AppState.settingsOpen = true
            }
        }
        Item { width: 1; height: 8 }
        Hairline { width: parent.width }
        Item { width: 1; height: 8 }

        ValueRow { width: parent.width; label: "Length"; unit: "cm"; has: !!panel.v; value: panel.v ? panel.v.length : 0; tone: panel.tone }
        ValueRow { width: parent.width; label: "Width"; unit: "cm"; has: !!panel.v; value: panel.v ? panel.v.width : 0; tone: panel.tone }
        ValueRow { width: parent.width; label: "Height"; unit: "cm"; has: !!panel.v; value: panel.v ? panel.v.height : 0; tone: panel.tone }
        ValueRow { width: parent.width; label: "Position X"; unit: "cm"; signed: true; has: !!panel.v; value: panel.v ? panel.v.x : 0; tone: panel.tone }
        ValueRow { width: parent.width; label: "Position Y"; unit: "cm"; signed: true; has: !!panel.v; value: panel.v ? panel.v.y : 0; tone: panel.tone }
        ValueRow { width: parent.width; label: "Orientation"; unit: "°"; has: !!panel.v; value: panel.v ? panel.v.orientation : 0; tone: panel.tone }

        Item { width: 1; height: 8 }
        Hairline { width: parent.width }
        Item { width: 1; height: 8 }

        Item {
            width: parent.width
            height: 28
            Text {
                id: phaseText
                anchors.verticalCenter: parent.verticalCenter
                text: Device.opened ? "Opened " + Device.opened : panel.phaseLabel[Device.phase]
                color: Theme.muted
                font.family: Theme.sans
                font.pixelSize: 13
                // swap animation when the phase changes
                onTextChanged: swap.restart()
                NumberAnimation { id: swap; target: phaseText; property: "opacity"; from: 0; to: 1; duration: 150 }
            }
            Text {
                anchors.right: pct.left
                anchors.verticalCenter: parent.verticalCenter
                visible: !Device.opened
                text: Math.floor(panel.progress * 100)
                color: Theme.foreground
                font.family: Theme.mono
                font.pixelSize: 13
            }
            Text {
                id: pct
                anchors.right: parent.right
                anchors.verticalCenter: parent.verticalCenter
                width: 32
                leftPadding: 6
                visible: !Device.opened
                text: "%"
                color: Theme.subtle
                font.family: Theme.mono
                font.pixelSize: 12
            }
        }
        Item { width: 1; height: 4 }
        ProgressLine {
            width: parent.width
            value: panel.progress
            pulse: Device.phase === "processing"
            fillColor: Device.result ? Qt.rgba(Theme.foreground.r, Theme.foreground.g, Theme.foreground.b, 0.7) : Theme.accent
        }
        Item { width: 1; height: 10 }

        ValueRow { width: parent.width; label: "Platform"; unit: "°"; textOverride: AppState.fmt(Device.angle % 360) }
        ValueRow { width: parent.width; label: "Horizontal"; unit: "cm"; textOverride: panel.sideReading }
        ValueRow { width: parent.width; label: "Vertical"; unit: "cm"; textOverride: panel.topReading }
        Item { width: 1; height: 10 }
        Text {
            width: parent.width
            text: Device.message || (panel.connected && !Device.calibrated ? "Calibrate before measuring" : "")
            color: Theme.muted
            wrapMode: Text.Wrap
            font.family: Theme.sans
            font.pixelSize: 13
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
                text: "Start"
                icon: "play"
                enabledState: panel.ready && Device.calibrated
                onClicked: Device.scanBox()
            }
            UiButton {
                width: (parent.width - 8) / 2
                variant: "outline"
                text: "Stop"
                icon: "square"
                enabledState: panel.scanning
                onClicked: Device.stop()
            }
        }
        Row {
            width: parent.width
            spacing: 8
            UiButton {
                width: (parent.width - 8) / 2
                variant: "outline"
                text: "Calibrate"
                icon: "crosshair"
                enabledState: panel.ready
                onClicked: AppState.calibrationOpen = true
            }
            UiButton {
                width: (parent.width - 8) / 2
                variant: "outline"
                text: "History"
                icon: "history"
                enabledState: !panel.scanning && Device.phase !== "processing"
                onClicked: AppState.historyOpen = true
            }
        }
    }
}

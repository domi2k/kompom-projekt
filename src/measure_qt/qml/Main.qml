import QtQuick
import QtQuick.Window
import UI

Window {
    id: win
    required property var backend

    width: backend.tokens.layout.window.width
    height: backend.tokens.layout.window.height
    minimumWidth: 960
    minimumHeight: 600
    visible: true
    title: "Measurement"
    color: Theme.background

    Component.onCompleted: {
        Theme.tokens = backend.tokens;
        Sim.mock = backend.mock;
        Theme.dark = backend.mock.config.settings.theme !== "light";
    }

    FrameAnimation {
        running: true
        onTriggered: Sim.tick(Math.min(frameTime, 0.1))
    }

    Item {
        id: main
        anchors.left: parent.left
        anchors.top: parent.top
        anchors.bottom: parent.bottom
        anchors.right: side.left

        Rectangle {
            anchors.left: parent.left
            anchors.right: parent.right
            anchors.top: parent.top
            anchors.bottom: charts.top
            color: Theme.viewport
            Viewport { anchors.fill: parent; backend: win.backend }
            Toolbar { x: 16; y: 16 }
        }
        ChartPanel {
            id: charts
            anchors.left: parent.left
            anchors.right: parent.right
            anchors.bottom: parent.bottom
        }
    }
    SidePanel {
        id: side
        width: backend.tokens.layout.panelWidth
        anchors.right: parent.right
        anchors.top: parent.top
        anchors.bottom: parent.bottom
    }
    SettingsDialog {}
    CalibrationDialog {}
}

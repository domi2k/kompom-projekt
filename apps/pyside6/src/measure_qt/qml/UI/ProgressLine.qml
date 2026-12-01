import QtQuick

Rectangle {
    id: bar
    property real value: 0          // 0..1
    property color fillColor: Theme.accent
    property bool pulse: false
    implicitHeight: 4
    radius: 2
    color: Theme.border
    clip: true
    Rectangle {
        height: parent.height
        radius: 2
        width: bar.width * Math.max(0, Math.min(1, bar.value))
        Behavior on width { NumberAnimation { duration: 100 } }
        color: bar.fillColor
        Behavior on color { ColorAnimation { duration: 300 } }
        SequentialAnimation on opacity {
            running: bar.pulse
            loops: Animation.Infinite
            alwaysRunToEnd: true
            NumberAnimation { to: 0.45; duration: 700; easing.type: Easing.InOutSine }
            NumberAnimation { to: 1; duration: 700; easing.type: Easing.InOutSine }
        }
    }
}

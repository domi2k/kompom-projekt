import QtQuick

// Small tooltip shown below its parent after a short hover delay.
Item {
    id: tip
    property string text: ""
    property bool shown: false
    anchors.horizontalCenter: parent.horizontalCenter
    y: parent.height + 6
    width: box.width
    height: box.height
    z: 100
    opacity: shown ? 1 : 0
    scale: shown ? 1 : 0.95
    visible: opacity > 0
    Behavior on opacity { NumberAnimation { duration: 140; easing.type: Easing.OutCubic } }
    Behavior on scale { NumberAnimation { duration: 140; easing.type: Easing.OutCubic } }

    Rectangle {
        id: box
        width: label.implicitWidth + 16
        height: 22
        radius: 4
        color: Theme.popover
        border.color: Theme.border
        Text {
            id: label
            anchors.centerIn: parent
            text: tip.text
            color: Theme.foreground
            font.family: Theme.sans
            font.pixelSize: 12
        }
    }
}

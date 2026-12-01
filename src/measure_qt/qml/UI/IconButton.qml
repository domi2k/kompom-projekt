import QtQuick

Rectangle {
    id: btn
    property string icon: "x"
    property bool active: false
    property string tip: ""
    property int iconSize: 14
    property real iconRotation: 0
    signal clicked

    width: 28
    height: 28
    radius: 6
    color: active ? Theme.pressed : area.pressed ? Theme.pressed : area.containsMouse ? Theme.hover : "transparent"
    Behavior on color { ColorAnimation { duration: 150; easing.type: Easing.OutCubic } }
    scale: area.pressed ? 0.94 : 1
    Behavior on scale { NumberAnimation { duration: 120; easing.type: Easing.OutCubic } }

    Icon {
        anchors.centerIn: parent
        name: btn.icon
        size: btn.iconSize
        rotation: btn.iconRotation
        color: btn.active || area.containsMouse ? Theme.foreground : Theme.muted
    }

    MouseArea {
        id: area
        anchors.fill: parent
        hoverEnabled: true
        onClicked: btn.clicked()
    }

    Timer {
        id: delay
        interval: 400
        running: area.containsMouse && btn.tip !== "" && !area.pressed
    }
    Tip {
        text: btn.tip
        shown: btn.tip !== "" && area.containsMouse && !delay.running && !area.pressed
    }
}

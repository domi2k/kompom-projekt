import QtQuick
import QtQuick.Controls.Basic as B

B.TextField {
    id: field
    implicitHeight: 32
    leftPadding: 10
    rightPadding: 10
    font.family: Theme.mono
    font.pixelSize: 12
    color: Theme.foreground
    selectionColor: Theme.accentMuted
    selectedTextColor: Theme.foreground
    placeholderTextColor: Theme.subtle
    selectByMouse: true
    background: Rectangle {
        radius: 6
        color: "transparent"
        border.color: field.activeFocus ? Theme.muted : Theme.borderStrong
        Behavior on border.color { ColorAnimation { duration: 150 } }
        Rectangle {
            anchors.fill: parent
            anchors.margins: -3
            radius: 9
            color: "transparent"
            border.width: 3
            border.color: Theme.accentMuted
            opacity: field.activeFocus ? 1 : 0
            Behavior on opacity { NumberAnimation { duration: 150 } }
        }
    }
}

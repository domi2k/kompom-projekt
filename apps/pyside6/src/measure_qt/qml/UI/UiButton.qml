import QtQuick

// shadcn-style button: "primary" | "outline" | "ghost"
Rectangle {
    id: btn
    property string text: ""
    property string icon: ""
    property bool iconFill: false
    property int iconSize: 14
    property string variant: "primary"
    property bool enabledState: true
    signal clicked

    implicitHeight: 32
    implicitWidth: row.implicitWidth + 24
    radius: 6
    opacity: enabledState ? 1 : 0.4
    Behavior on opacity { NumberAnimation { duration: 150 } }

    readonly property color fg: variant === "primary" ? Theme.primaryForeground : Theme.foreground
    color: {
        if (variant === "primary")
            return area.pressed ? Qt.darker(Theme.primary, 1.18) : area.containsMouse ? Qt.darker(Theme.primary, 1.1) : Theme.primary;
        if (area.pressed) return Theme.pressed;
        if (area.containsMouse) return Theme.hover;
        return "transparent";
    }
    Behavior on color { ColorAnimation { duration: 150; easing.type: Easing.OutCubic } }
    border.width: variant === "outline" ? 1 : 0
    border.color: Theme.borderStrong
    scale: area.pressed ? 0.98 : 1
    Behavior on scale { NumberAnimation { duration: 120; easing.type: Easing.OutCubic } }

    Row {
        id: row
        anchors.centerIn: parent
        spacing: 6
        Icon {
            visible: btn.icon !== ""
            anchors.verticalCenter: parent.verticalCenter
            name: btn.icon || "x"
            size: btn.iconSize
            fill: btn.iconFill
            stroke: btn.iconFill ? 0 : 1.75
            color: btn.fg
        }
        Text {
            anchors.verticalCenter: parent.verticalCenter
            text: btn.text
            color: btn.fg
            font.family: Theme.sans
            font.pixelSize: 12
            font.weight: Font.Medium
        }
    }

    MouseArea {
        id: area
        anchors.fill: parent
        hoverEnabled: true
        enabled: btn.enabledState
        onClicked: btn.clicked()
    }
}

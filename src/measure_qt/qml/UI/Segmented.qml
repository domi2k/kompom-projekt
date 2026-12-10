import QtQuick

// Segmented control with a sliding selection indicator.
Rectangle {
    id: seg
    property var options: []        // [{ value, label }]
    property string value: ""
    signal picked(string value)

    implicitHeight: 26
    implicitWidth: row.implicitWidth + 4
    radius: 6
    color: Theme.hover

    readonly property int index: {
        for (let i = 0; i < options.length; i++) if (options[i].value === value) return i;
        return 0;
    }

    Rectangle {
        id: indicator
        y: 2
        height: 22
        radius: 4
        x: rep.count > seg.index && rep.itemAt(seg.index) ? rep.itemAt(seg.index).x + 2 : 2
        width: rep.count > seg.index && rep.itemAt(seg.index) ? rep.itemAt(seg.index).width : 0
        color: Theme.background
        border.color: Theme.border
        Behavior on x { NumberAnimation { duration: 200; easing.type: Easing.OutCubic } }
        Behavior on width { NumberAnimation { duration: 200; easing.type: Easing.OutCubic } }
    }

    Row {
        id: row
        x: 2
        y: 2
        Repeater {
            id: rep
            model: seg.options
            Item {
                required property var modelData
                width: label.implicitWidth + 16
                height: 22
                Text {
                    id: label
                    anchors.centerIn: parent
                    text: modelData.label
                    color: modelData.value === seg.value ? Theme.foreground : area.containsMouse ? Theme.foreground : Theme.muted
                    Behavior on color { ColorAnimation { duration: 150 } }
                    font.family: Theme.sans
                    font.pixelSize: 12
                }
                MouseArea {
                    id: area
                    anchors.fill: parent
                    hoverEnabled: true
                    onClicked: seg.picked(modelData.value)
                }
            }
        }
    }
}

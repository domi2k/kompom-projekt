import QtQuick

// Segmented control with a sliding selection indicator.
Rectangle {
    id: seg
    property var options: []        // [{ value, label }]
    property string value: ""
    property int itemHeight: 20
    property int fontSize: 11
    property bool outlined: false
    property bool fill: false
    signal picked(string value)

    implicitHeight: itemHeight + 4
    implicitWidth: row.implicitWidth + 4
    radius: 6
    color: outlined ? "transparent" : Theme.hover
    border.width: outlined ? 1 : 0
    border.color: Theme.borderStrong

    readonly property int index: {
        for (let i = 0; i < options.length; i++) if (options[i].value === value) return i;
        return 0;
    }

    Rectangle {
        id: indicator
        y: 2
        height: seg.itemHeight
        radius: 4
        x: rep.count > seg.index && rep.itemAt(seg.index) ? rep.itemAt(seg.index).x + 2 : 2
        width: rep.count > seg.index && rep.itemAt(seg.index) ? rep.itemAt(seg.index).width : 0
        color: seg.outlined ? Theme.pressed : Theme.background
        border.width: seg.outlined ? 0 : 1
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
                width: seg.fill ? (seg.width - 4) / seg.options.length : label.implicitWidth + 16
                height: seg.itemHeight
                Text {
                    id: label
                    anchors.centerIn: parent
                    text: modelData.label
                    color: modelData.value === seg.value ? Theme.foreground : area.containsMouse ? Theme.foreground : Theme.muted
                    Behavior on color { ColorAnimation { duration: 150 } }
                    font.family: Theme.sans
                    font.pixelSize: seg.fontSize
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

import QtQuick

// label ............ value unit   (value tweens when it changes)
Item {
    id: row
    property string label: ""
    property string unit: ""
    property real value: 0
    property bool has: false
    property bool signed: false
    property string tone: "default"   // default | muted | none
    property int duration: 600
    property string textOverride: ""

    implicitHeight: 26
    Behavior on value {
        enabled: row.has
        NumberAnimation { duration: row.duration; easing.type: Easing.OutCubic }
    }

    Text {
        anchors.left: parent.left
        anchors.verticalCenter: parent.verticalCenter
        text: row.label
        color: Theme.muted
        font.family: Theme.sans
        font.pixelSize: 12
    }
    Text {
        anchors.right: unitText.left
        anchors.verticalCenter: parent.verticalCenter
        text: row.textOverride !== "" ? row.textOverride : row.has ? Sim.fmt(row.value, 1, row.signed) : "—"
        color: row.tone === "default" ? Theme.foreground : row.tone === "muted" ? Theme.muted : Theme.subtle
        Behavior on color { ColorAnimation { duration: 300 } }
        font.family: Theme.mono
        font.pixelSize: 12
        font.features: { "tnum": 1 }
    }
    Text {
        id: unitText
        anchors.right: parent.right
        anchors.verticalCenter: parent.verticalCenter
        width: 28
        leftPadding: 6
        text: row.unit
        color: Theme.subtle
        font.family: Theme.mono
        font.pixelSize: 11
    }
}

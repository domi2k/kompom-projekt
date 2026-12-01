import QtQuick
import QtQuick.Controls.Basic as B

// shadcn-like select built on a restyled ComboBox.
B.ComboBox {
    id: box
    property var options: []         // values
    property string suffix: ""
    property var current
    signal picked(var value)

    model: options
    currentIndex: Math.max(0, options.indexOf(current))
    onActivated: (i) => box.picked(options[i])
    implicitHeight: 32
    font.family: Theme.mono
    font.pixelSize: 12

    function label(v) { return String(v) + (suffix ? " " + suffix : ""); }

    background: Rectangle {
        radius: 6
        color: box.hovered ? Theme.hover : "transparent"
        Behavior on color { ColorAnimation { duration: 150 } }
        border.color: Theme.borderStrong
    }
    contentItem: Text {
        leftPadding: 10
        verticalAlignment: Text.AlignVCenter
        text: box.label(box.current)
        color: Theme.foreground
        font: box.font
    }
    indicator: Icon {
        x: box.width - width - 10
        anchors.verticalCenter: parent.verticalCenter
        name: "chevron-down"
        size: 14
        rotation: box.popup.visible ? 180 : 0
        Behavior on rotation { NumberAnimation { duration: 180; easing.type: Easing.OutCubic } }
    }
    delegate: B.ItemDelegate {
        id: item
        required property var modelData
        required property int index
        width: ListView.view ? ListView.view.width : box.width
        height: 28
        padding: 0
        leftPadding: 8
        highlighted: box.highlightedIndex === index
        contentItem: Item {
            Text {
                anchors.verticalCenter: parent.verticalCenter
                text: box.label(item.modelData)
                color: Theme.foreground
                font: box.font
            }
            Icon {
                anchors.right: parent.right
                anchors.rightMargin: 8
                anchors.verticalCenter: parent.verticalCenter
                visible: item.modelData === box.current
                name: "check"
                size: 13
            }
        }
        background: Rectangle {
            radius: 4
            color: item.highlighted || item.hovered ? Theme.hover : "transparent"
        }
    }
    popup: B.Popup {
        y: box.height + 4
        width: box.width
        padding: 4
        implicitHeight: contentItem.implicitHeight + 8
        contentItem: ListView {
            clip: true
            implicitHeight: contentHeight
            model: box.popup.visible ? box.delegateModel : null
            currentIndex: box.highlightedIndex
        }
        background: Rectangle {
            radius: 6
            color: Theme.popover
            border.color: Theme.border
        }
        enter: Transition {
            ParallelAnimation {
                NumberAnimation { property: "opacity"; from: 0; to: 1; duration: 140; easing.type: Easing.OutCubic }
                NumberAnimation { property: "scale"; from: 0.96; to: 1; duration: 140; easing.type: Easing.OutCubic }
            }
        }
        exit: Transition {
            NumberAnimation { property: "opacity"; from: 1; to: 0; duration: 100 }
        }
    }
}

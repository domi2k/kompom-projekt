import QtQuick
import QtQuick.Controls.Basic as B

// Small centered modal with fade + scale enter/exit transitions.
B.Popup {
    id: dlg
    property string title: ""
    default property alias body: content.data

    parent: B.Overlay.overlay
    anchors.centerIn: parent
    width: 340
    modal: true
    focus: true
    dim: true
    padding: 20
    closePolicy: B.Popup.CloseOnEscape | B.Popup.CloseOnPressOutside

    B.Overlay.modal: Rectangle {
        color: Theme.overlay
        Behavior on opacity { NumberAnimation { duration: 200 } }
    }

    background: Rectangle {
        radius: 8
        color: Theme.popover
        border.color: Theme.border
    }

    enter: Transition {
        ParallelAnimation {
            NumberAnimation { property: "opacity"; from: 0; to: 1; duration: 200; easing.type: Easing.OutCubic }
            NumberAnimation { property: "scale"; from: 0.96; to: 1; duration: 200; easing.type: Easing.OutCubic }
        }
    }
    exit: Transition {
        ParallelAnimation {
            NumberAnimation { property: "opacity"; from: 1; to: 0; duration: 160; easing.type: Easing.OutCubic }
            NumberAnimation { property: "scale"; from: 1; to: 0.97; duration: 160; easing.type: Easing.OutCubic }
        }
    }

    contentItem: Column {
        spacing: 16
        Item {
            width: parent.width
            height: 24
            Text {
                anchors.verticalCenter: parent.verticalCenter
                text: dlg.title
                color: Theme.foreground
                font.family: Theme.sans
                font.pixelSize: 13
                font.weight: Font.Medium
            }
            IconButton {
                anchors.right: parent.right
                anchors.rightMargin: -6
                anchors.verticalCenter: parent.verticalCenter
                width: 24
                height: 24
                icon: "x"
                onClicked: dlg.close()
            }
        }
        Column {
            id: content
            width: parent.width
            spacing: 8
        }
    }
}

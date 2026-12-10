import QtQuick
import UI

Rectangle {
    id: bar
    width: row.implicitWidth + 4
    height: 32
    radius: 8
    color: Qt.rgba(Theme.popover.r, Theme.popover.g, Theme.popover.b, 0.9)
    border.color: Theme.border

    component Divider: Rectangle {
        width: 1
        height: 16
        anchors.verticalCenter: parent.verticalCenter
        color: Theme.border
    }

    Row {
        id: row
        anchors.centerIn: parent
        spacing: 2
        IconButton { icon: "rotate-3d"; tip: "3D view"; active: AppState.view === "3d"; onClicked: AppState.setView("3d") }
        IconButton { icon: "square-dashed"; tip: "Top view"; active: AppState.view === "top"; onClicked: AppState.setView("top") }
        IconButton { icon: "rectangle-horizontal"; tip: "Side view"; active: AppState.view === "side"; onClicked: AppState.setView("side") }
        Item { width: 2; height: 1 }
        Divider {}
        Item { width: 2; height: 1 }
        IconButton { icon: "grip"; tip: "Point cloud"; active: AppState.showPoints; onClicked: AppState.showPoints = !AppState.showPoints }
        IconButton { icon: "box"; tip: "Solid model"; active: AppState.showSolid; onClicked: AppState.showSolid = !AppState.showSolid }
        IconButton { icon: "ruler"; tip: "Ruler"; active: AppState.showRuler; onClicked: AppState.showRuler = !AppState.showRuler }
        Item { width: 2; height: 1 }
        Divider {}
        Item { width: 2; height: 1 }
        IconButton { icon: "rotate-ccw"; tip: "Reset camera"; onClicked: AppState.setView("3d") }
    }
}

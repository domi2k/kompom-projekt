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
        IconButton { icon: "rotate-3d"; tip: "3D view"; active: Sim.view === "3d"; onClicked: Sim.setView("3d") }
        IconButton { icon: "square-dashed"; tip: "Top view"; active: Sim.view === "top"; onClicked: Sim.setView("top") }
        IconButton { icon: "rectangle-horizontal"; tip: "Side view"; active: Sim.view === "side"; onClicked: Sim.setView("side") }
        Item { width: 2; height: 1 }
        Divider {}
        Item { width: 2; height: 1 }
        IconButton { icon: "grip"; tip: "Point cloud"; active: Sim.showPoints; onClicked: Sim.showPoints = !Sim.showPoints }
        IconButton { icon: "box"; tip: "Solid model"; active: Sim.showSolid; onClicked: Sim.showSolid = !Sim.showSolid }
        Item { width: 2; height: 1 }
        Divider {}
        Item { width: 2; height: 1 }
        IconButton { icon: "rotate-ccw"; tip: "Reset camera"; onClicked: Sim.resetCamera() }
    }
}

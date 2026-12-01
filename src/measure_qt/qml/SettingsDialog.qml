import QtQuick
import UI

ModalDialog {
    id: dlg
    title: "Settings"
    visible: Sim.settingsOpen
    onClosed: Sim.settingsOpen = false
    readonly property var o: Sim.cfg.settings

    component Row2: Item {
        property string label
        default property alias control: slot.data
        width: parent ? parent.width : 300
        height: 32
        Text {
            anchors.verticalCenter: parent.verticalCenter
            text: parent.label
            color: Theme.muted
            font.family: Theme.sans
            font.pixelSize: 13
        }
        Item { id: slot; anchors.right: parent.right; width: 168; height: 32 }
    }

    Row2 { label: "Port"; Select { anchors.fill: parent; options: dlg.o.ports; current: Sim.port; onPicked: (v) => Sim.port = v } }
    Row2 { label: "Baud rate"; Select { anchors.fill: parent; options: dlg.o.bauds; current: Sim.baud; onPicked: (v) => Sim.baud = v } }
    Row2 { label: "Rotation speed"; Select { anchors.fill: parent; options: dlg.o.rpms; suffix: "RPM"; current: Sim.rpm; onPicked: (v) => Sim.rpm = v } }
    Row2 { label: "Sampling rate"; Select { anchors.fill: parent; options: dlg.o.rates; suffix: "Hz"; current: Sim.rate; onPicked: (v) => Sim.rate = v } }
    Row2 {
        label: "Min. signal strength"
        Field {
            anchors.fill: parent
            text: Sim.minStrength
            validator: IntValidator { bottom: 0; top: 65535 }
            onTextEdited: Sim.minStrength = Number(text) || 0
        }
    }
    Row2 {
        label: "Theme"
        Segmented {
            anchors.fill: parent
            fill: true
            outlined: true
            itemHeight: 26
            fontSize: 13
            options: [{ value: "dark", label: "Dark" }, { value: "light", label: "Light" }]
            value: Theme.dark ? "dark" : "light"
            onPicked: (v) => Theme.dark = (v === "dark")
        }
    }
}

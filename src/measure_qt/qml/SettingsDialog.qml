import QtQuick
import Measure
import UI

// One row for every option in settings.py. Save checks the values and writes settings.toml.
ModalDialog {
    id: dlg
    title: "Settings"
    width: 400
    visible: AppState.settingsOpen
    onClosed: AppState.settingsOpen = false
    onAboutToShow: {
        values = Object.assign({}, Device.settings);
        ports = Device.ports();
        error = "";
        rows.model = Device.options();
    }
    property var values: ({})
    property var ports: []
    property string error: ""
    readonly property bool busy: Device.phase === "scanning" || Device.phase === "processing"

    Column {
        width: parent.width
        spacing: 4
        Repeater {
            id: rows
            Item {
                id: row
                required property var modelData
                readonly property string name: modelData.name
                readonly property bool isPort: name === "port"
                readonly property bool isChoice: isPort || modelData.choices.length > 0
                property var current: dlg.values[name]
                width: parent.width
                height: 32
                function set(value) {
                    current = value;
                    dlg.values[name] = value;
                }
                Text {
                    anchors.verticalCenter: parent.verticalCenter
                    text: row.modelData.label
                    color: Theme.muted
                    font.family: Theme.sans
                    font.pixelSize: 13
                }
                Select {
                    visible: row.isChoice
                    anchors.right: parent.right
                    width: 168
                    options: row.isPort ? dlg.ports : row.modelData.choices
                    current: row.current === "" ? "Select" : row.current
                    onPicked: (v) => row.set(v)
                }
                Field {
                    visible: !row.isChoice
                    anchors.right: parent.right
                    width: 168
                    rightPadding: unit.width + 16
                    text: String(dlg.values[row.name])
                    onTextEdited: row.set(text.trim() === "" ? NaN : Number(text.replace(",", ".")))
                    Text {
                        id: unit
                        anchors.right: parent.right
                        anchors.rightMargin: 10
                        anchors.verticalCenter: parent.verticalCenter
                        text: row.modelData.unit
                        color: Theme.subtle
                        font: parent.font
                    }
                }
            }
        }
    }
    Text {
        width: parent.width
        visible: text !== ""
        text: dlg.error
        color: Theme.foreground
        wrapMode: Text.Wrap
        font.family: Theme.sans
        font.pixelSize: 13
    }
    UiButton {
        width: parent.width
        text: "Save"
        enabledState: !dlg.busy
        onClicked: {
            dlg.error = Device.saveSettings(dlg.values);
            if (!dlg.error) dlg.close();
        }
    }
}

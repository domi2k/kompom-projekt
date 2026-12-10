import QtQuick
import Measure
import UI

// All saved scans, newest first. A click shows the scan in the main window.
ModalDialog {
    id: dlg
    title: "History"
    width: 640
    visible: AppState.historyOpen
    onClosed: AppState.historyOpen = false
    onAboutToShow: {
        edited = null;
        reload();
    }
    property var edited: null  // scan whose real size is being entered
    property var averages: []
    property int known: 0
    property string error: ""

    function reload() {
        const scans = Device.scans(), y = list.contentY;
        list.model = scans;
        list.contentY = y;
        averages = Device.averageError(scans);
        known = scans.filter((s) => s.error.length).length;
    }
    function edit(scan) {
        edited = scan;
        error = "";
        // usually the same box is scanned several times in a row
        const size = scan.real.length ? scan.real : (list.model.find((s) => s.real.length) || scan).real;
        for (let i = 0; i < 3; i++) fields.itemAt(i).text = size.length ? String(size[i]) : "";
        fields.itemAt(0).forceActiveFocus();
    }
    function saveRealSize() {
        error = Device.setRealSize(edited.file, fields.itemAt(0).text, fields.itemAt(1).text, fields.itemAt(2).text);
        if (error) return;
        edited = null;
        reload();
    }

    readonly property var names: ({ box: "Box", cube: "Cube", empty: "Empty" })

    function summary(scan) {
        const r = scan.result;
        return r ? [r.length, r.width, r.height].map((v) => v.toFixed(1)).join(" × ") + " cm" : scan.message.split("\n")[0];
    }

    Text {
        visible: list.count === 0
        text: "No scans yet"
        color: Theme.muted
        font.family: Theme.sans
        font.pixelSize: 13
    }
    ListView {
        id: list
        width: parent.width
        height: Math.min(contentHeight, 400)
        clip: true
        delegate: Rectangle {
            id: row
            required property var modelData
            width: ListView.view.width
            height: 36
            radius: 6
            color: area.containsMouse || dlg.edited === modelData ? Theme.hover : "transparent"

            component Cell: Text {
                anchors.verticalCenter: parent.verticalCenter
                color: Theme.foreground
                elide: Text.ElideRight
                font.family: Theme.sans
                font.pixelSize: 13
            }

            MouseArea {
                id: area
                anchors.fill: parent
                hoverEnabled: true
                onClicked: {
                    Device.openScan(row.modelData.file, row.modelData.time);
                    dlg.close();
                }
            }
            Cell { x: 8; text: row.modelData.time; color: Theme.muted; font.family: Theme.mono; font.pixelSize: 12 }
            Cell { x: 164; text: dlg.names[row.modelData.purpose] }
            Cell { x: 220; width: (use.visible ? use.x : row.width) - x - 8; text: dlg.summary(row.modelData) }
            Cell { x: 350; visible: row.modelData.error.length > 0; text: "error " + row.modelData.error.map((v) => AppState.fmt(v, 1, true)).join(" "); font.family: Theme.mono; font.pixelSize: 12 }
            UiButton {
                id: use
                visible: row.modelData.calibrated || !!row.modelData.result
                anchors.right: parent.right
                anchors.rightMargin: 4
                anchors.verticalCenter: parent.verticalCenter
                height: 26
                variant: "outline"
                text: row.modelData.result ? "Real size" : "Use"
                onClicked: {
                    if (row.modelData.result) return dlg.edit(row.modelData);
                    Device.useCalibration(row.modelData.file);
                    dlg.close();
                }
            }
        }
    }
    Row {
        visible: !!dlg.edited
        spacing: 8
        Text {
            anchors.verticalCenter: parent.verticalCenter
            width: 212
            leftPadding: 8
            text: dlg.edited ? "Real size, " + dlg.edited.time.split(" ")[1] + " [cm]" : ""
            color: Theme.muted
            font.family: Theme.sans
            font.pixelSize: 13
        }
        Repeater {
            id: fields
            model: ["Length", "Width", "Height"]
            Field {
                required property string modelData
                width: 88
                placeholderText: modelData
                onAccepted: dlg.saveRealSize()
            }
        }
        UiButton { text: "Save"; onClicked: dlg.saveRealSize() }
    }
    Text {
        visible: text !== ""
        leftPadding: 8
        text: dlg.edited ? dlg.error : dlg.known ? "Average error of " + dlg.known + (dlg.known === 1 ? " scan" : " scans") + ":  length " + dlg.averages[0].toFixed(2) + "  ·  width " + dlg.averages[1].toFixed(2) + "  ·  height " + dlg.averages[2].toFixed(2) + " cm" : ""
        color: Theme.foreground
        font.family: Theme.sans
        font.pixelSize: 13
    }
}

import QtQuick
import QtGraphs
import Measure
import UI

// Collapsible, resizable chart panel (QtGraphs GraphsView).
Rectangle {
    id: panel
    readonly property int bar: 40
    property bool dragging: false
    color: Theme.background
    clip: true
    height: AppState.chartOpen ? AppState.chartHeight : bar
    Behavior on height {
        enabled: !panel.dragging
        NumberAnimation { duration: 280; easing.type: Easing.OutCubic }
    }

    Hairline { anchors.left: parent.left; anchors.right: parent.right; anchors.top: parent.top }

    // resize handle (top edge)
    MouseArea {
        id: handle
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.top: parent.top
        height: 6
        z: 10
        hoverEnabled: true
        cursorShape: Qt.SizeVerCursor
        property real startY
        property real startH
        onPressed: (e) => {
            startY = mapToItem(null, e.x, e.y).y;
            startH = AppState.chartOpen ? AppState.chartHeight : panel.bar;
            panel.dragging = true;
        }
        onPositionChanged: (e) => {
            if (!pressed) return;
            const y = mapToItem(null, e.x, e.y).y;
            const h = Math.round(startH - (y - startY));
            if (h < 120 - 40) AppState.chartOpen = false;
            else { AppState.chartOpen = true; AppState.chartHeight = Math.min(360, Math.max(120, h)); }
        }
        onReleased: panel.dragging = false
        onDoubleClicked: AppState.chartOpen = !AppState.chartOpen
        Rectangle {
            anchors.left: parent.left
            anchors.right: parent.right
            height: 1
            color: Theme.accent
            opacity: handle.pressed ? 0.8 : handle.containsMouse ? 0.6 : 0
            Behavior on opacity { NumberAnimation { duration: 150 } }
        }
    }

    Item {
        id: header
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.top: parent.top
        height: panel.bar
        anchors.leftMargin: 16
        anchors.rightMargin: 10

        Segmented {
            id: seg
            anchors.verticalCenter: parent.verticalCenter
            options: [{ value: "distance", label: "Distance" }, { value: "strength", label: "Signal strength" }]
            value: AppState.chartMode
            onPicked: (v) => { AppState.chartMode = v; AppState.chartOpen = true; }
        }
        Row {
            anchors.left: seg.right
            anchors.leftMargin: 16
            anchors.verticalCenter: parent.verticalCenter
            spacing: 12
            Repeater {
                model: [{ l: "Horizontal", c: Theme.chartH }, { l: "Vertical", c: Theme.chartV }]
                Row {
                    required property var modelData
                    spacing: 6
                    Rectangle { width: 12; height: 1.5; color: modelData.c; anchors.verticalCenter: parent.verticalCenter }
                    Text { text: modelData.l; color: Theme.muted; font.family: Theme.sans; font.pixelSize: 12 }
                }
            }
        }
        IconButton {
            anchors.right: parent.right
            anchors.verticalCenter: parent.verticalCenter
            icon: "chevron-down"
            iconRotation: AppState.chartOpen ? 0 : 180
            Behavior on iconRotation { NumberAnimation { duration: 250; easing.type: Easing.OutCubic } }
            onClicked: AppState.chartOpen = !AppState.chartOpen
        }
    }

    readonly property bool distance: AppState.chartMode === "distance"
    readonly property real yMax: distance ? 30 : 30000

    GraphsView {
        id: graph
        anchors.left: parent.left
        anchors.leftMargin: 8
        anchors.right: parent.right
        anchors.top: header.bottom
        height: Math.max(0, AppState.chartHeight - panel.bar - 8)
        marginLeft: 4
        marginRight: 16
        marginTop: 6
        marginBottom: 2
        gridSmoothing: 0
        axisXSmoothing: 0
        axisYSmoothing: 0
        theme: GraphsTheme {
            colorScheme: GraphsTheme.ColorScheme.Dark  // fixed; every color is overridden below
            backgroundVisible: false
            plotAreaBackgroundVisible: false
            labelFont.family: Theme.mono
            labelFont.pixelSize: 11
            labelTextColor: Theme.subtle
            labelBackgroundVisible: false
            grid.mainColor: Theme.chartGrid
            grid.subColor: Theme.chartGrid
            grid.mainWidth: 1
            axisX.mainColor: Theme.borderStrong
            axisX.subColor: Theme.chartGrid
            axisX.mainWidth: 1
            axisX.labelTextColor: Theme.subtle
            axisY.mainColor: "transparent"
            axisY.subColor: Theme.chartGrid
            axisY.labelTextColor: Theme.subtle
        }
        axisX: ValueAxis {
            min: 0
            max: 360
            tickInterval: 60
            subTickCount: 0
            labelFormat: "%.0f"
            lineVisible: true
            color: Theme.chartGrid
            subColor: Theme.chartGrid
            labelDelegate: Item {
                property string text
                implicitWidth: xl.implicitWidth
                implicitHeight: xl.implicitHeight
                Text { id: xl; text: parent.text + "\u00B0"; color: Theme.subtle; font.family: Theme.mono; font.pixelSize: 11 }
            }
        }
        axisY: ValueAxis {
            min: 0
            max: panel.yMax
            tickInterval: panel.yMax / 3
            subTickCount: 0
            labelFormat: "%.0f"
            lineVisible: false
            color: Theme.chartGrid
            subColor: Theme.chartGrid
            labelDelegate: Item {
                property string text
                implicitWidth: lbl.implicitWidth
                implicitHeight: lbl.implicitHeight
                Text {
                    id: lbl
                    anchors.right: parent.right
                    text: parent.text + (Number(parent.text) === panel.yMax ? (panel.distance ? " cm" : "") : "")
                    color: Theme.subtle
                    font.family: Theme.mono
                    font.pixelSize: 11
                }
            }
        }
        LineSeries { id: hSeries; color: Theme.chartH; width: 1.25 }
        LineSeries { id: vSeries; color: Theme.chartV; width: 1.25 }
    }

    // Every reading of the current scan. New ones are drawn at 20 Hz.
    property var samples: []
    property int plotted: 0
    function rebuild() {
        hSeries.clear();
        vSeries.clear();
        plotted = 0;
        update();
    }
    function update() {
        const points = { side: [], top: [] };
        for (; plotted < samples.length; plotted++) {
            const s = samples[plotted];
            const value = distance ? s.distance : s.strength;
            if (s.valid) points[s.sensor].push(Qt.point(s.angle, Math.min(value, yMax)));
        }
        if (points.side.length) hSeries.append(points.side);
        if (points.top.length) vSeries.append(points.top);
    }
    onYMaxChanged: rebuild()
    Connections {
        target: Device
        function onScanStarted() { panel.samples = []; panel.rebuild(); }
        function onSampled(sensor, angle, distance, strength, valid) { panel.samples.push({ sensor, angle, distance, strength, valid }); }
    }
    Timer {
        interval: 50
        running: true
        repeat: true
        onTriggered: panel.update()
    }
}

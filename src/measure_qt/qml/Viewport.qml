import QtQuick
import QtQuick.Shapes
import QtQuick3D
import Measure
import UI

// Interactive Qt Quick 3D scene: the platform with the scanned box. The platform stands still
// on screen, as if the camera turned with it, so the outline builds up in place.
// Data is Z-up millimetres; the scene lives in a Node rotated -90 deg about X
// so that it maps onto Qt's Y-up world.
Item {
    id: root
    required property var backend
    readonly property var platform: Device.platform
    readonly property var box: Device.boxGeometry
    readonly property var result: Device.result || ({ length: 0, width: 0, height: 0, x: 0, y: 0, orientation: 0 })
    readonly property var cam: backend.tokens.camera
    readonly property real deg: Math.PI / 180

    // ------------------------------------------------------------------ camera
    property real az: cam.views["3d"].az
    property real el: cam.views["3d"].el
    property real dist: cam.distance
    property real tx: cam.target[0]
    property real ty: cam.target[1]
    property real tz: cam.target[2]

    ParallelAnimation {
        id: camAnim
        property real az; property real el
        NumberAnimation { target: root; property: "az"; to: camAnim.az; duration: 650; easing.type: Easing.OutCubic }
        NumberAnimation { target: root; property: "el"; to: camAnim.el; duration: 650; easing.type: Easing.OutCubic }
        NumberAnimation { target: root; property: "dist"; to: root.cam.distance; duration: 650; easing.type: Easing.OutCubic }
        NumberAnimation { target: root; property: "tx"; to: root.cam.target[0]; duration: 650; easing.type: Easing.OutCubic }
        NumberAnimation { target: root; property: "ty"; to: root.cam.target[1]; duration: 650; easing.type: Easing.OutCubic }
        NumberAnimation { target: root; property: "tz"; to: root.cam.target[2]; duration: 650; easing.type: Easing.OutCubic }
    }
    function goTo(view) {
        const v = cam.views[view];
        // take the short way around
        let a = az;
        while (a - v.az > 180) a -= 360;
        while (a - v.az < -180) a += 360;
        az = a;
        camAnim.stop();
        camAnim.az = v.az;
        camAnim.el = v.el;
        camAnim.start();
    }
    Connections {
        target: AppState
        function onCameraNonceChanged() { root.goTo(AppState.view) }
    }

    // ------------------------------------------------------------------ reveal animation
    readonly property bool done: !!Device.result
    property real revealT: 0        // seconds since completion
    onDoneChanged: revealT = 0
    FrameAnimation {
        running: root.done && root.revealT < 2
        onTriggered: root.revealT += Math.min(frameTime, 0.1)
    }
    readonly property real eModel: done ? AppState.ease(revealT / 0.7) : 0
    readonly property real eDims: done ? AppState.ease((revealT - 0.35) / 0.6) : 0
    property real solidVis: AppState.showSolid ? 1 : 0
    Behavior on solidVis { NumberAnimation { duration: 220; easing.type: Easing.OutCubic } }
    property real pointVis: AppState.showPoints ? (done ? 0.8 : 1) : 0
    Behavior on pointVis { NumberAnimation { duration: 300; easing.type: Easing.OutCubic } }

    component LineMat: PrincipledMaterial {
        lighting: PrincipledMaterial.NoLighting
        alphaMode: opacity < 0.999 ? PrincipledMaterial.Blend : PrincipledMaterial.Opaque
        cullMode: Material.NoCulling
    }
    component Lines: Model {
        property alias segments: lg.segments
        property color color: Theme.foreground
        property real alpha: 1
        geometry: LineGeometry { id: lg }
        materials: LineMat { baseColor: Theme.lin(color); opacity: alpha }
    }
    component Solid: PrincipledMaterial {
        roughness: 0.85
        metalness: 0.05
    }

    View3D {
        id: view
        anchors.fill: parent
        camera: camera

        environment: SceneEnvironment {
            backgroundMode: SceneEnvironment.Color
            clearColor: Theme.viewport
            antialiasingMode: SceneEnvironment.MSAA
            antialiasingQuality: SceneEnvironment.High
        }

        // orbit origin (Y-up coordinates of the Z-up target)
        Node {
            id: orbit
            position: Qt.vector3d(root.tx, root.tz, -root.ty)
            eulerRotation: Qt.vector3d(-root.el, 90 + root.az, 0)
            PerspectiveCamera {
                id: camera
                z: root.dist
                fieldOfView: root.cam.fov
                clipNear: root.cam.near
                clipFar: root.cam.far
            }
        }

        DirectionalLight {
            eulerRotation: Qt.vector3d(-50, 35, 0)
            brightness: 1.3
            ambientColor: Qt.rgba(0.26, 0.26, 0.29, 1)
        }
        DirectionalLight {
            eulerRotation: Qt.vector3d(-20, 220, 0)
            brightness: 0.45
        }

        Node {
            id: zup
            eulerRotation.x: -90

            // ---------------------------------------------------------- platform
            Node {
                Model {
                    z: -root.platform.thickness / 2
                    geometry: CylinderGeometry { radius: root.platform.radius; height: root.platform.thickness }
                    materials: Solid { baseColor: Theme.platform }
                }
                Lines { segments: root.platform.marks; color: Theme.platformEdge }
                Lines { segments: root.platform.center; color: Theme.bbox; alpha: 0.8 }

                // ruler: distance from the centre
                Node {
                    visible: AppState.showRuler
                    Lines { segments: root.platform.ruler; color: Theme.dimension; alpha: 0.4; z: 0.3 }
                }

                // point cloud (GPU reveal by capture angle, see shaders/points.*)
                Model {
                    geometry: PointCloudGeometry { points: Device.cloud }
                    castsShadows: false
                    receivesShadows: false
                    materials: CustomMaterial {
                        shadingMode: CustomMaterial.Unshaded
                        vertexShader: root.backend.shaderDir + "points.vert"
                        fragmentShader: root.backend.shaderDir + "points.frag"
                        sourceBlend: CustomMaterial.SrcAlpha
                        destinationBlend: CustomMaterial.OneMinusSrcAlpha
                        depthDrawMode: Material.NeverDepthDraw
                        cullMode: Material.NoCulling
                        property real uAngle: Device.phase === "scanning" ? Device.angle : 10000
                        property real uSize: 3.2
                        property vector2d uViewport: Qt.vector2d(view.width, view.height)
                        property color uColor: Theme.points
                        property real uOpacity: root.pointVis
                    }
                }

                // measured box
                Node {
                    id: objectNode
                    position: Qt.vector3d(10 * root.result.x, 10 * root.result.y, 0)
                    eulerRotation.z: root.result.orientation
                    readonly property real len: 10 * root.result.length
                    readonly property real wid: 10 * root.result.width
                    readonly property real hgt: 10 * root.result.height

                    Node {
                        visible: root.eModel > 0.001 && root.solidVis > 0.01
                        scale.z: Math.max(0.001, root.eModel)
                        Model {
                            source: "#Cube"
                            z: objectNode.hgt / 2
                            scale: Qt.vector3d(objectNode.len / 100, objectNode.wid / 100, objectNode.hgt / 100)
                            opacity: 0.16 * root.eModel * root.solidVis
                            materials: PrincipledMaterial { baseColor: Theme.model; roughness: 1; alphaMode: PrincipledMaterial.Blend; depthDrawMode: Material.NeverDepthDraw }
                        }
                        Lines { segments: root.box.edges; color: Theme.model; alpha: root.eModel * root.solidVis }
                    }
                    // the measured outline at the height of the side beam, where the points are
                    Repeater3D {
                        model: [{ x: 0, y: 1 }, { x: 0, y: -1 }, { x: 1, y: 0 }, { x: -1, y: 0 }]
                        Model {
                            required property var modelData
                            source: "#Cube"
                            visible: root.done && root.solidVis > 0.01
                            position: Qt.vector3d(modelData.x * objectNode.len / 2, modelData.y * objectNode.wid / 2, root.box.beamHeight)
                            scale: Qt.vector3d(((modelData.y ? objectNode.len : 0) + 1.5) / 100, ((modelData.x ? objectNode.wid : 0) + 1.5) / 100, 0.015)
                            materials: LineMat { baseColor: Theme.model; opacity: root.eModel * root.solidVis }
                        }
                    }
                    Node {
                        visible: root.eDims > 0.001
                        z: 0.5  // above the platform surface
                        Lines { segments: root.box.dims; color: Theme.dimension; alpha: root.eDims }
                        Lines { segments: root.box.centerMark; color: Theme.dimension; alpha: 0.8 * root.eDims }
                    }
                    Repeater3D {
                        id: anchors3d
                        model: root.box.labelAnchors
                        Node {
                            required property var modelData
                            position: Qt.vector3d(modelData[0], modelData[1], modelData[2])
                        }
                    }
                }
            }
        }
    }

    // ------------------------------------------------------------------ dimension labels (screen space)
    readonly property var dimTexts: [result.length.toFixed(1), result.width.toFixed(1), result.height.toFixed(1)]
    Repeater {
        id: labels
        model: 3
        Rectangle {
            required property int index
            width: t.implicitWidth + 8
            height: 18
            radius: 3
            color: Qt.rgba(Theme.viewport.r, Theme.viewport.g, Theme.viewport.b, 0.8)
            opacity: root.eDims
            visible: opacity > 0
            Text {
                id: t
                anchors.centerIn: parent
                text: root.dimTexts[index]
                color: Theme.foreground
                font.family: Theme.mono
                font.pixelSize: 12
            }
        }
    }
    FrameAnimation {
        running: root.eDims > 0
        onTriggered: {
            for (let i = 0; i < 3; i++) {
                const n = anchors3d.objectAt(i);
                const it = labels.itemAt(i);
                if (!n || !it) continue;
                const p = view.mapFrom3DScene(n.scenePosition);
                it.x = p.x - it.width / 2;
                it.y = p.y - it.height / 2;
            }
        }
    }

    // ------------------------------------------------------------------ orbit / pan / zoom
    MouseArea {
        anchors.fill: parent
        acceptedButtons: Qt.LeftButton | Qt.RightButton | Qt.MiddleButton
        property point last
        property int button
        onPressed: (e) => { last = Qt.point(e.x, e.y); button = e.button; camAnim.stop(); }
        onPositionChanged: (e) => {
            const dx = e.x - last.x, dy = e.y - last.y;
            last = Qt.point(e.x, e.y);
            if (button === Qt.LeftButton) {
                root.az -= dx * 0.3;
                root.el = Math.max(-10, Math.min(89.5, root.el + dy * 0.3));
            } else {
                const k = 2 * root.dist * Math.tan(root.cam.fov * root.deg / 2) / view.height;
                const a = root.az * root.deg, b = root.el * root.deg;
                const r = [-Math.sin(a), Math.cos(a), 0];
                const u = [-Math.sin(b) * Math.cos(a), -Math.sin(b) * Math.sin(a), Math.cos(b)];
                root.tx += (-dx * r[0] + dy * u[0]) * k;
                root.ty += (-dx * r[1] + dy * u[1]) * k;
                root.tz += (-dx * r[2] + dy * u[2]) * k;
            }
        }
        onWheel: (e) => {
            camAnim.stop();
            root.dist = Math.max(root.cam.minDistance, Math.min(root.cam.maxDistance, root.dist * Math.pow(0.999, e.angleDelta.y)));
        }
    }

    // ------------------------------------------------------------------ axis gizmo
    Item {
        id: gizmo
        x: 48
        y: parent.height - 48
        readonly property real a: root.az * root.deg
        readonly property real b: root.el * root.deg
        function proj(v, len) {
            const r = [-Math.sin(a), Math.cos(a), 0];
            const u = [-Math.sin(b) * Math.cos(a), -Math.sin(b) * Math.sin(a), Math.cos(b)];
            return Qt.point((v[0] * r[0] + v[1] * r[1] + v[2] * r[2]) * len, -(v[0] * u[0] + v[1] * u[1] + v[2] * u[2]) * len);
        }
        Repeater {
            model: [{ v: [1, 0, 0], l: "X", c: Theme.axisX }, { v: [0, 1, 0], l: "Y", c: Theme.axisY }, { v: [0, 0, 1], l: "Z", c: Theme.axisZ }]
            Item {
                required property var modelData
                readonly property point e: gizmo.proj(modelData.v, 28)
                readonly property point lp: gizmo.proj(modelData.v, 38)
                Shape {
                    preferredRendererType: Shape.CurveRenderer
                    ShapePath {
                        strokeColor: modelData.c
                        strokeWidth: 1.25
                        fillColor: "transparent"
                        startX: 0; startY: 0
                        PathLine { x: e.x; y: e.y }
                    }
                }
                Text {
                    x: lp.x - width / 2
                    y: lp.y - height / 2
                    text: modelData.l
                    color: modelData.c
                    font.family: Theme.mono
                    font.pixelSize: 11
                    font.weight: Font.Medium
                }
            }
        }
    }
}

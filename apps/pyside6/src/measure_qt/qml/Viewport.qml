import QtQuick
import QtQuick.Shapes
import QtQuick3D
import Measure
import UI

// Interactive Qt Quick 3D scene. Data is Z-up millimetres; the whole station
// lives in a Node rotated -90 deg about X so that it maps onto Qt's Y-up world.
Item {
    id: root
    required property var backend
    readonly property var cfg: Sim.cfg
    readonly property var geo: backend.geometry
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
        target: Sim
        function onCameraNonceChanged() { root.goTo(Sim.view) }
    }

    // ------------------------------------------------------------------ reveal animation
    readonly property bool done: Sim.phase === "completed"
    readonly property real eModel: done ? Sim.ease(Sim.revealT / 0.7) : 0
    readonly property real eBox: done ? Sim.ease((Sim.revealT - 0.15) / 0.6) : 0
    readonly property real eDims: done ? Sim.ease((Sim.revealT - 0.35) / 0.6) : 0
    property real solidVis: Sim.showSolid ? 1 : 0
    Behavior on solidVis { NumberAnimation { duration: 220; easing.type: Easing.OutCubic } }
    property real pointVis: Sim.showPoints ? (done ? 0.55 : 1) : 0
    Behavior on pointVis { NumberAnimation { duration: 300; easing.type: Easing.OutCubic } }

    component LineMat: PrincipledMaterial {
        lighting: PrincipledMaterial.NoLighting
        alphaMode: opacity < 0.999 ? PrincipledMaterial.Blend : PrincipledMaterial.Opaque
        cullMode: Material.NoCulling
    }
    component Lines: Model {
        property alias segments: lg.segments
        property alias dash: lg.dash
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

            // floor grid
            Lines { segments: root.geo.gridMinor; color: Theme.gridMinor }
            Lines { segments: root.geo.gridMajor; color: Theme.gridMajor }

            // hub under the platform
            Model {
                z: (root.cfg.platform.floorZ - root.cfg.platform.thickness) / 2
                geometry: CylinderGeometry { radius: root.cfg.platform.hubRadius; height: -root.cfg.platform.floorZ - root.cfg.platform.thickness }
                materials: Solid { baseColor: Theme.frame; roughness: 0.6; metalness: 0.25 }
            }

            // frame
            Repeater3D {
                model: root.cfg.frame
                Model {
                    required property var modelData
                    source: "#Cube"
                    position: Qt.vector3d(modelData.center[0], modelData.center[1], modelData.center[2])
                    scale: Qt.vector3d(modelData.size[0] / 100, modelData.size[1] / 100, modelData.size[2] / 100)
                    materials: Solid { baseColor: Theme.frame; roughness: 0.6; metalness: 0.25 }
                }
            }

            // sensors
            Repeater3D {
                model: ["horizontal", "vertical"]
                Node {
                    required property string modelData
                    readonly property var s: root.cfg.sensors[modelData]
                    Model {
                        source: "#Cube"
                        position: Qt.vector3d(s.body.center[0], s.body.center[1], s.body.center[2])
                        scale: Qt.vector3d(s.body.size[0] / 100, s.body.size[1] / 100, s.body.size[2] / 100)
                        materials: Solid { baseColor: Theme.sensor; roughness: 0.5; metalness: 0.2 }
                    }
                    Model {
                        position: Qt.vector3d(s.origin[0] + s.direction[0] * 0.25, s.origin[1], s.origin[2] + s.direction[2] * 0.25)
                        eulerRotation: modelData === "horizontal" ? Qt.vector3d(0, 90, 0) : Qt.vector3d(0, 0, 0)
                        geometry: CylinderGeometry { radius: 3.2; height: 0.6 }
                        materials: LineMat { baseColor: Theme.lin(Theme.beam) }
                    }
                }
            }

            // beams
            Lines { segments: Sim.beamSegments; color: Theme.beam; alpha: 0.85 }
            Repeater3D {
                model: Sim.sensorsLive ? 2 : 0
                Model {
                    required property int index
                    readonly property var o: index === 0 ? root.cfg.sensors.horizontal.origin : root.cfg.sensors.vertical.origin
                    readonly property real d: index === 0 ? Sim.samples.h[Sim.sampleIndex] : Sim.samples.v[Sim.sampleIndex]
                    visible: d > 0
                    source: "#Sphere"
                    scale: Qt.vector3d(0.036, 0.036, 0.036)
                    position: index === 0 ? Qt.vector3d(o[0] - d, o[1], o[2]) : Qt.vector3d(o[0], o[1], o[2] - d)
                    materials: LineMat { baseColor: Theme.lin(Theme.beam) }
                }
            }

            // ---------------------------------------------------------- rotating platform
            Node {
                id: platform
                eulerRotation.z: Sim.angle

                Model {
                    z: -root.cfg.platform.thickness / 2
                    geometry: CylinderGeometry { radius: root.cfg.platform.diameter / 2; height: root.cfg.platform.thickness; }
                    materials: Solid { baseColor: Theme.platform }
                }
                Lines { segments: root.geo.platformMarks; color: Theme.platformEdge }
                Lines { segments: root.geo.platformCenter; color: Theme.bbox; alpha: 0.8 }

                // point cloud (GPU reveal by capture angle, see shaders/points.*)
                Model {
                    geometry: PointCloudGeometry { points: Sim.mock.cloud }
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
                        property real uAngle: Sim.phase === "idle" ? -1 : (Sim.phase === "processing" || Sim.phase === "completed") ? 10000 : Sim.angle
                        property real uSize: 2.6
                        property vector2d uViewport: Qt.vector2d(view.width, view.height)
                        property color uColor: Theme.lin(Theme.points)
                        property real uOpacity: root.pointVis
                    }
                }

                // object + reconstruction
                Node {
                    id: objectNode
                    position: Qt.vector3d(root.cfg.object.x, root.cfg.object.y, 0)
                    eulerRotation.z: root.cfg.object.orientation
                    readonly property real len: root.cfg.object.length
                    readonly property real wid: root.cfg.object.width
                    readonly property real hgt: root.cfg.object.height

                    Model {
                        source: "#Cube"
                        z: objectNode.hgt / 2
                        scale: Qt.vector3d(objectNode.len / 100, objectNode.wid / 100, objectNode.hgt / 100)
                        visible: opacity > 0.01
                        opacity: 0.5 * (1 - root.eModel) * root.solidVis
                        materials: Solid { baseColor: Theme.object; alphaMode: PrincipledMaterial.Blend; depthDrawMode: Material.NeverDepthDraw }
                    }
                    Lines {
                        segments: root.geo.objectEdges
                        color: Theme.object
                        alpha: 0.75 * (1 - root.eModel) * root.solidVis
                        visible: alpha > 0.01
                    }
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
                        Lines { segments: root.geo.objectEdges; color: Theme.model; alpha: root.eModel * root.solidVis }
                    }
                    Node {
                        visible: root.eBox > 0.001
                        Lines { segments: root.geo.bbox; dash: 4; color: Theme.bbox; alpha: 0.9 * root.eBox }
                        Lines { segments: root.geo.dims; color: Theme.dimension; alpha: root.eDims }
                        Lines { segments: root.geo.centerMark; color: Theme.dimension; alpha: 0.8 * root.eDims }
                    }
                    Repeater3D {
                        id: anchors3d
                        model: root.geo.labelAnchors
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
    readonly property var dimTexts: [cfg.object.length.toFixed(1), cfg.object.width.toFixed(1), cfg.object.height.toFixed(1)]
    Repeater {
        id: labels
        model: 3
        Rectangle {
            required property int index
            width: t.implicitWidth + 8
            height: 16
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
                font.pixelSize: 11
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
        x: 46
        y: parent.height - 46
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
                    font.pixelSize: 10
                    font.weight: Font.Medium
                }
            }
        }
    }
}

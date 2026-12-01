VARYING vec2 vCorner;
VARYING float vFresh;

void MAIN()
{
    float age = uAngle - UV1.x;
    vCorner = UV0;
    vFresh = 1.0 - clamp(age / 30.0, 0.0, 1.0);
    if (age < 0.0) {
        POSITION = vec4(2.0, 2.0, 2.0, 1.0);  // outside the clip volume
        return;
    }
    vec4 clip = MODELVIEWPROJECTION_MATRIX * vec4(VERTEX, 1.0);
    float size = uSize * (1.0 + 0.7 * vFresh);
    clip.xy += UV0 * size / uViewport * clip.w;
    POSITION = clip;
}

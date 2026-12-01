VARYING vec2 vCorner;
VARYING float vFresh;

void MAIN()
{
    float d = length(vCorner);
    float a = 1.0 - smoothstep(0.76, 1.0, d);
    if (a <= 0.0)
        discard;
    vec3 col = mix(uColor.rgb, vec3(1.0), vFresh * 0.45);
    FRAGCOLOR = vec4(col, a * uOpacity * (0.78 + 0.22 * vFresh));
}

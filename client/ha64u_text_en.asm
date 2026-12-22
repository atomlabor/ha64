; Bildschirmtexte des Ultimate-Programms (englisch). Jeder Text endet mit 0 und ist kuerzer als 256 Zeichen.
ap_title:
        .text "HA64U - SET UP SERVER"
        .byte 13,13,0
ap_noconn:
        .text "SERVER DOES NOT ANSWER."
        .byte 13,13,0
ap_now: .text "CURRENT: "
        .byte 0
ap_help:
        .byte 13,13
        .text "IP/HOST[:PORT] OR HTTP://..."
        .byte 13
        .text "E.G. 192.168.178.2:8064"
        .byte 13
        .text "EMPTY RETURN = KEEP CURRENT"
        .byte 13
        .text "WITHOUT PORT = PREVIOUS PORT"
        .byte 13
        .text "RUN/STOP = QUIT"
        .byte 13,0
ap_promptstr:
        .byte 13
        .text "NEW ADDRESS:"
        .byte 13,0
ap_invalid:
        .text "INVALID! HOST[:PORT], PORT 1-65535."
        .byte 13,0
nouci:  .byte 13
        .text "HA64: NO ULTIMATE COMMAND INTERFACE."
        .byte 13
        .text "PLEASE ENABLE THE SETTING"
        .byte 13
        .text "COMMAND INTERFACE IN THE ULTIMATE"
        .byte 13
        .text "MENU (F2)."
        .byte 13,0

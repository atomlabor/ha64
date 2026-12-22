; Bildschirmtexte des Ultimate-Programms (deutsch). Jeder Text endet mit 0 und ist kuerzer als 256 Zeichen.
ap_title:
        .text "HA64U - SERVER EINSTELLEN"
        .byte 13,13,0
ap_noconn:
        .text "SERVER ANTWORTET NICHT."
        .byte 13,13,0
ap_now: .text "AKTUELL: "
        .byte 0
ap_help:
        .byte 13,13
        .text "IP/HOST[:PORT] ODER HTTP://..."
        .byte 13
        .text "Z.B. 192.168.178.2:8064"
        .byte 13
        .text "RETURN LEER = AKTUELL BEHALTEN"
        .byte 13
        .text "OHNE PORT = BISHERIGER PORT"
        .byte 13
        .text "RUN/STOP = BEENDEN"
        .byte 13,0
ap_promptstr:
        .byte 13
        .text "NEUE ADRESSE:"
        .byte 13,0
ap_invalid:
        .text "UNGUELTIG! HOST[:PORT], PORT 1-65535."
        .byte 13,0
nouci:  .byte 13
        .text "HA64: KEIN ULTIMATE COMMAND INTERFACE."
        .byte 13
        .text "BITTE IM ULTIMATE-MENUE (F2) DIE"
        .byte 13
        .text "EINSTELLUNG COMMAND INTERFACE"
        .byte 13
        .text "EINSCHALTEN."
        .byte 13,0

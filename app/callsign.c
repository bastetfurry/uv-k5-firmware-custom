#include "app/callsign.h"

#include <stdbool.h>
#include <stdint.h>

#include "driver/bk4819.h"
#include "driver/eeprom.h"
#include "radio.h"

// 0 = ID due (so the first keyup after boot always identifies).
static uint16_t idCountdown_500ms;

void CALLSIGN_TimeSlice500ms(void)
{
    if (idCountdown_500ms > 0)
        idCountdown_500ms--;
}

static bool LoadCallsign(char *out, uint8_t size)
{
    char raw[16];
    uint8_t n = 0;

    EEPROM_ReadBuffer(0x0EB0, raw, sizeof(raw));

    for (uint8_t i = 0; i < sizeof(raw) && (n + 1) < size; i++) {
        char c = raw[i];

        if (c == 0 || c == ' ')
            break;

        if (c >= 'a' && c <= 'z')
            c -= 'a' - 'A';

        if ((c >= 'A' && c <= 'Z') || (c >= '0' && c <= '9') || c == '/')
            out[n++] = c;
    }

    out[n] = 0;
    return n > 0;
}

void CALLSIGN_EndOfTransmission(void)
{
    if (idCountdown_500ms > 0)
        return;

    idCountdown_500ms = 10u * 60u * 2u; // about 10 minutes

    char callsign[17];
    if (LoadCallsign(callsign, sizeof(callsign)))
        BK4819_PlayMorse(callsign);
    else
        BK4819_PlayRogerBeep();
}

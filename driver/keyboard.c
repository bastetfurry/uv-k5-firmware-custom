/* Copyright 2023 Manuel Jinger
 * Copyright 2023 Dual Tachyon
 * https://github.com/DualTachyon
 *
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 *     http://www.apache.org/licenses/LICENSE-2.0
 *
 *     Unless required by applicable law or agreed to in writing, software
 *     distributed under the License is distributed on an "AS IS" BASIS,
 *     WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 *     See the License for the specific language governing permissions and
 *     limitations under the License.
 */

#include "bsp/dp32g030/gpio.h"
#include "driver/gpio.h"
#include "driver/keyboard.h"
#include "driver/systick.h"
#include "driver/i2c.h"
#include "misc.h"

KEY_Code_t gKeyReading0     = KEY_INVALID;
KEY_Code_t gKeyReading1     = KEY_INVALID;
uint16_t   gDebounceCounter = 0;
bool       gWasFKeyPressed  = false;

#ifdef ENABLE_FEAT_F4HWN_K5VIEWER_REMOTE
// K5Viewer remote keypad.
// PC -> radio: 55 AA 00 00 keepalive, AA 55 03 <key> short, AA 55 04 <key> long.
#define SERIAL_KEY_SHORT_POLLS     5
#define SERIAL_KEY_LONG_POLLS      45
#define K5VIEWER_KEEPALIVE_TICKS   100
#define SERIAL_KEY_QUEUE_LEN       4

volatile KEY_Code_t gKeyFromSerial    = KEY_INVALID;
volatile uint16_t   gK5ViewerKeepAlive = 0;
volatile bool       gK5ViewerForceFull = false;

// Pending keys, packed as key | 0x80 for a long press. 4 slots are enough to
// cover screens that stop polling (the spectrum blocks input while a sweep is
// running) without dropping a key that arrives before the previous one is
// consumed.
static uint8_t gSerialKeyQueue[SERIAL_KEY_QUEUE_LEN];
static uint8_t gSerialKeyHead;
static uint8_t gSerialKeyCount;
static uint8_t gSerialKeyHoldCount;
static bool    gSerialKeyLong;
static uint8_t gSerialParseState;

enum {
    SERIAL_PARSE_IDLE = 0,
    SERIAL_PARSE_KA_1,
    SERIAL_PARSE_KA_2,
    SERIAL_PARSE_KA_3,
    SERIAL_PARSE_KEY_1,
    SERIAL_PARSE_KEY_2,
    SERIAL_PARSE_KEY_3,
    SERIAL_PARSE_KEY_3_LONG,
};

void KEYBOARD_ResetProtocolParser(void)
{
    gSerialParseState = SERIAL_PARSE_IDLE;
}

static void KEYBOARD_InjectKey(uint8_t keyCode, bool keyLong)
{
    if (keyCode >= KEY_INVALID || gSerialKeyCount >= SERIAL_KEY_QUEUE_LEN)
        return;

    gSerialKeyQueue[(gSerialKeyHead + gSerialKeyCount) % SERIAL_KEY_QUEUE_LEN] =
        (uint8_t)(keyCode | (keyLong ? 0x80 : 0));
    gSerialKeyCount++;
}

bool KEYBOARD_ProcessProtocolByte(uint8_t b)
{
    bool connected = false;

    switch (gSerialParseState) {
        case SERIAL_PARSE_IDLE:
            if (b == 0x55)      gSerialParseState = SERIAL_PARSE_KA_1;
            else if (b == 0xAA) gSerialParseState = SERIAL_PARSE_KEY_1;
            break;

        case SERIAL_PARSE_KA_1:
            gSerialParseState = (b == 0xAA) ? SERIAL_PARSE_KA_2 : SERIAL_PARSE_IDLE;
            break;

        case SERIAL_PARSE_KA_2:
            gSerialParseState = (b == 0x00) ? SERIAL_PARSE_KA_3 : SERIAL_PARSE_IDLE;
            break;

        case SERIAL_PARSE_KA_3:
            if (b == 0x00)
                connected = true;
            gSerialParseState = SERIAL_PARSE_IDLE;
            break;

        case SERIAL_PARSE_KEY_1:
            gSerialParseState = (b == 0x55) ? SERIAL_PARSE_KEY_2 : SERIAL_PARSE_IDLE;
            break;

        case SERIAL_PARSE_KEY_2:
            if (b == 0x03)
                gSerialParseState = SERIAL_PARSE_KEY_3;
            else if (b == 0x04)
                gSerialParseState = SERIAL_PARSE_KEY_3_LONG;
            else
                gSerialParseState = SERIAL_PARSE_IDLE;
            break;

        case SERIAL_PARSE_KEY_3:
        case SERIAL_PARSE_KEY_3_LONG:
            KEYBOARD_InjectKey(b, gSerialParseState == SERIAL_PARSE_KEY_3_LONG);
            connected = true;
            gSerialParseState = SERIAL_PARSE_IDLE;
            break;

        default:
            gSerialParseState = SERIAL_PARSE_IDLE;
            break;
    }

    if (connected) {
        // First packet after a disconnect: ask the screenshot path for a
        // complete frame, even if the UI is currently static.
        if (gK5ViewerKeepAlive == 0)
            gK5ViewerForceFull = true;
        gK5ViewerKeepAlive = K5VIEWER_KEEPALIVE_TICKS;
    }

    return connected;
}

void KEYBOARD_K5ViewerTimeSlice10ms(void)
{
    if (gK5ViewerKeepAlive > 0)
        gK5ViewerKeepAlive--;
}

void KEYBOARD_FlushInjectedKeys(void)
{
    gKeyFromSerial      = KEY_INVALID;
    gSerialKeyHoldCount = 0;
    gSerialKeyLong      = false;
    gSerialKeyHead      = 0;
    gSerialKeyCount     = 0;
}
#endif

static const struct {

    // Using a 16 bit pre-calculated shift and invert is cheaper
    // than using 8 bit and doing shift and invert in code.
    uint16_t set_to_zero_mask;

    // We are very fortunate.
    // The key and pin defines fit together in a single u8, making this very efficient
    struct {
        KEY_Code_t key : 5;
        uint8_t    pin : 3; // Pin 6 is highest
    } pins[4];

} keyboard[] = {

    {   // Zero row
        // Set to zero to handle special case of nothing pulled down
        .set_to_zero_mask = 0xffff,
        .pins = {
            { .key = KEY_SIDE1,   .pin = GPIOA_PIN_KEYBOARD_0},
            { .key = KEY_SIDE2,   .pin = GPIOA_PIN_KEYBOARD_1},

            // Duplicate to fill the array with valid values
            { .key = KEY_INVALID, .pin = GPIOA_PIN_KEYBOARD_1},
            { .key = KEY_INVALID, .pin = GPIOA_PIN_KEYBOARD_1}
        }
    },
    {   // First row
        .set_to_zero_mask = ~(1u << GPIOA_PIN_KEYBOARD_4) & 0xffff,
        .pins = {
            { .key = KEY_MENU,  .pin = GPIOA_PIN_KEYBOARD_0},
            { .key = KEY_1,     .pin = GPIOA_PIN_KEYBOARD_1},
            { .key = KEY_4,     .pin = GPIOA_PIN_KEYBOARD_2},
            { .key = KEY_7,     .pin = GPIOA_PIN_KEYBOARD_3}
        }
    },
    {   // Second row
        .set_to_zero_mask = ~(1u << GPIOA_PIN_KEYBOARD_5) & 0xffff,
        .pins = {
            { .key = KEY_UP,    .pin = GPIOA_PIN_KEYBOARD_0},
            { .key = KEY_2 ,    .pin = GPIOA_PIN_KEYBOARD_1},
            { .key = KEY_5 ,    .pin = GPIOA_PIN_KEYBOARD_2},
            { .key = KEY_8 ,    .pin = GPIOA_PIN_KEYBOARD_3}
        }
    },
    {   // Third row
        .set_to_zero_mask = ~(1u << GPIOA_PIN_KEYBOARD_6) & 0xffff,
        .pins = {
            { .key = KEY_DOWN,  .pin = GPIOA_PIN_KEYBOARD_0},
            { .key = KEY_3   ,  .pin = GPIOA_PIN_KEYBOARD_1},
            { .key = KEY_6   ,  .pin = GPIOA_PIN_KEYBOARD_2},
            { .key = KEY_9   ,  .pin = GPIOA_PIN_KEYBOARD_3}
        }
    },
    {   // Fourth row
        .set_to_zero_mask = ~(1u << GPIOA_PIN_KEYBOARD_7) & 0xffff,
        .pins = {
            { .key = KEY_EXIT,  .pin = GPIOA_PIN_KEYBOARD_0},
            { .key = KEY_STAR,  .pin = GPIOA_PIN_KEYBOARD_1},
            { .key = KEY_0   ,  .pin = GPIOA_PIN_KEYBOARD_2},
            { .key = KEY_F   ,  .pin = GPIOA_PIN_KEYBOARD_3}
        }
    }
};

KEY_Code_t KEYBOARD_Poll(void)
{
#ifdef ENABLE_FEAT_F4HWN_K5VIEWER_REMOTE
    // Pop the next queued key once the previous one has been released.
    if (gKeyFromSerial == KEY_INVALID && gSerialKeyCount != 0) {
        const uint8_t entry = gSerialKeyQueue[gSerialKeyHead];

        gSerialKeyHead = (gSerialKeyHead + 1) % SERIAL_KEY_QUEUE_LEN;
        gSerialKeyCount--;
        gKeyFromSerial      = (KEY_Code_t)(entry & 0x7F);
        gSerialKeyHoldCount = 0;
        gSerialKeyLong      = (entry & 0x80) != 0;
    }

    // Serial-injected key: hold it for a few polls so the debounce/repeat
    // logic in app.c sees a press and then a release.
    if (gKeyFromSerial != KEY_INVALID) {
        const KEY_Code_t injected = gKeyFromSerial;
        const uint8_t threshold = gSerialKeyLong ? SERIAL_KEY_LONG_POLLS : SERIAL_KEY_SHORT_POLLS;

        if (++gSerialKeyHoldCount >= threshold) {
            gKeyFromSerial      = KEY_INVALID;
            gSerialKeyHoldCount = 0;
            gSerialKeyLong      = false;
        }
        return injected;
    }
#endif

    KEY_Code_t Key = KEY_INVALID;

//  if (!GPIO_CheckBit(&GPIOC->DATA, GPIOC_PIN_PTT))
//      return KEY_PTT;

    // *****************

    for (unsigned int j = 0; j < ARRAY_SIZE(keyboard); j++)
    {
        uint16_t reg;
        unsigned int i;
        unsigned int k;

        // Set all high
        GPIOA->DATA |=  1u << GPIOA_PIN_KEYBOARD_4 |
                        1u << GPIOA_PIN_KEYBOARD_5 |
                        1u << GPIOA_PIN_KEYBOARD_6 |
                        1u << GPIOA_PIN_KEYBOARD_7;

        // Clear the pin we are selecting
        GPIOA->DATA &= keyboard[j].set_to_zero_mask;

        // Read all 4 GPIO pins at once .. with de-noise, max of 8 sample loops
        for (i = 0, k = 0, reg = 0; i < 3 && k < 8; i++, k++) {
            SYSTICK_DelayUs(1);
            uint16_t reg2 = GPIOA->DATA;
            i *= reg == reg2;
            reg = reg2;
        }

        if (i < 3)
            break;  // noise is too bad

        for (unsigned int i = 0; i < ARRAY_SIZE(keyboard[j].pins); i++)
        {
            const uint16_t mask = 1u << keyboard[j].pins[i].pin;
            if (!(reg & mask))
            {
                Key = keyboard[j].pins[i].key;
                break;
            }
        }

        if (Key != KEY_INVALID)
            break;
    }

    // Create I2C stop condition since we might have toggled I2C pins
    // This leaves GPIOA_PIN_KEYBOARD_4 and GPIOA_PIN_KEYBOARD_5 high
    I2C_Stop();

    // Reset VOICE pins
    GPIO_ClearBit(&GPIOA->DATA, GPIOA_PIN_KEYBOARD_6);
    GPIO_SetBit(  &GPIOA->DATA, GPIOA_PIN_KEYBOARD_7);

    return Key;
}

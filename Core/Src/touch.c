#include "touch.h"
#include "main.h"
#include "ILI9341_driver.h"
#include "stm32g4xx_ll_gpio.h"
#include "stm32g4xx_ll_spi.h"

#define XPT2046_CMD_X   0xD0
#define XPT2046_CMD_Y   0x90
#define XPT2046_CMD_Z1  0xB0
#define XPT2046_CMD_Z2  0xC0

static TouchCalibration active_calibration;
static bool calibrated;

/* At least 1 us at 150 MHz, covering CS setup and DOUT disable time. */
static void Touch_CS_Delay(void)
{
    for (unsigned i = 0; i < 160; ++i) __NOP();
}

/* --------------------------------------------------------------------------
 * SPI transfer with timeout
 * -------------------------------------------------------------------------- */
static bool Touch_SPI_Transfer(uint8_t tx, uint8_t *rx)
{
    uint32_t timeout;

    if (rx == NULL)
        return false;

    /* Wait for transmit buffer to be empty */
    timeout = 100000;

    while (!LL_SPI_IsActiveFlag_TXE(SPI1))
    {
        if (--timeout == 0)
            return false;
    }

    /* Send byte */
    LL_SPI_TransmitData8(SPI1, tx);

    /* Wait for received byte */
    timeout = 100000;

    while (!LL_SPI_IsActiveFlag_RXNE(SPI1))
    {
        if (--timeout == 0)
            return false;
    }

    /* Read received byte */
    *rx = LL_SPI_ReceiveData8(SPI1);

    return true;
}


/* --------------------------------------------------------------------------
 * Prepare SPI1 for touch controller
 *
 * LCD uses DIV16 (9.375 MHz from 150 MHz APB2).
 * XPT2046 uses DIV128: 1.172 MHz, allowing >1.5 us acquisition in 3 clocks.
 * -------------------------------------------------------------------------- */
static void Touch_SPI_Begin(void)
{
    /* Complete LCD DMA and all queued SPI bits before releasing its CS. */
    ILI9341_WaitForIdle();
    /* Make sure LCD is deselected */
    LL_GPIO_SetOutputPin(DISP_CS_GPIO_Port, DISP_CS_Pin);

    /* Disable SPI before changing prescaler */
    LL_SPI_Disable(SPI1);

    /* Touch SPI speed */
    LL_SPI_SetBaudRatePrescaler(
        SPI1,
        LL_SPI_BAUDRATEPRESCALER_DIV128
    );

    /*
     * Re-enable SPI.
     */
    LL_SPI_Enable(SPI1);

    /*
     * Drain any stale received byte.
     */
    while (LL_SPI_IsActiveFlag_RXNE(SPI1))
    {
        (void)LL_SPI_ReceiveData8(SPI1);
    }

    /*
     * Select XPT2046.
     */
    LL_GPIO_ResetOutputPin(TCH_CS_GPIO_Port, TCH_CS_Pin);
    __DSB();
    Touch_CS_Delay();
}


/* --------------------------------------------------------------------------
 * Restore SPI1 for LCD
 * -------------------------------------------------------------------------- */
static void Touch_SPI_End(void)
{
    /* RXNE can precede the end of the last SPI clock pulse. */
    ILI9341_WaitForIdle();
    /* Deselect touch */
    LL_GPIO_SetOutputPin(TCH_CS_GPIO_Port, TCH_CS_Pin);
    __DSB();
    Touch_CS_Delay();

    /*
     * Return SPI1 to the LCD speed.
     *
     * IMPORTANT:
     * Keep this equal to MX_SPI1_Init() and Touch.ioc: 9.375 MHz.
     */
    LL_SPI_Disable(SPI1);

    LL_SPI_SetBaudRatePrescaler(
        SPI1,
        LL_SPI_BAUDRATEPRESCALER_DIV16
    );

    LL_SPI_Enable(SPI1);
}


/* --------------------------------------------------------------------------
 * Read one 12-bit XPT2046 value
 * -------------------------------------------------------------------------- */
static bool Touch_Read12(uint8_t command, uint16_t *value)
{
    uint8_t rx;
    uint8_t high;
    uint8_t low;

    if (value == NULL)
        return false;

    /*
     * Send command.
     */
    if (!Touch_SPI_Transfer(command, &rx))
        return false;

    /*
     * First data byte.
     */
    if (!Touch_SPI_Transfer(0x00, &high))
        return false;

    /*
     * Second data byte.
     */
    if (!Touch_SPI_Transfer(0x00, &low))
        return false;

    /*
     * XPT2046 returns a 12-bit ADC value packed
     * after one null bit, followed by three trailing bits (datasheet fig. 12).
     */
    *value = (((uint16_t)high << 8 | low) >> 3) & 0x0fffU;

    return true;
}


/* --------------------------------------------------------------------------
 * Read averaged value
 * -------------------------------------------------------------------------- */
static bool Touch_ReadAverage(uint8_t command, uint16_t *value)
{
    uint32_t sum = 0;
    uint16_t sample;

    if (value == NULL)
        return false;

    /* Discard the first conversion after changing the driven panel axis. */
    if (!Touch_Read12(command, &sample)) return false;

    for (uint8_t i = 0; i < 5; i++)
    {
        if (!Touch_Read12(command, &sample))
        {
            return false;
        }

        sum += sample;
    }

    *value = (uint16_t)(sum / 5);

    return true;
}


/* --------------------------------------------------------------------------
 * Read raw X/Y/Z values
 * -------------------------------------------------------------------------- */
void Touch_GetRaw(uint16_t *x,
                  uint16_t *y,
                  uint16_t *z1,
                  uint16_t *z2)
{
    bool ok = true;

    if ((x == NULL) ||
        (y == NULL) ||
        (z1 == NULL) ||
        (z2 == NULL))
    {
        return;
    }

    /*
     * Default values in case SPI communication fails.
     */
    *x  = 0;
    *y  = 0;
    *z1 = 0;
    *z2 = 0;

    /*
     * Switch SPI to touch speed and select XPT2046.
     */
    Touch_SPI_Begin();

    /*
     * Read pressure first.
     */
    if (!Touch_Read12(XPT2046_CMD_Z1, z1))
        ok = false;

    if (ok)
    {
        if (!Touch_Read12(XPT2046_CMD_Z2, z2))
            ok = false;
    }

    /*
     * Read X and Y.
     */
    if (ok)
    {
        if (!Touch_ReadAverage(XPT2046_CMD_X, x))
            ok = false;
    }

    if (ok)
    {
        if (!Touch_ReadAverage(XPT2046_CMD_Y, y))
            ok = false;
    }

    /*
     * Restore LCD SPI speed.
     */
    Touch_SPI_End();

    /*
     * If communication failed, return zeroes.
     */
    if (!ok)
    {
        *x  = 0;
        *y  = 0;
        *z1 = 0;
        *z2 = 0;
    }
}


void Touch_Init(void)
{
    uint16_t x, y, z1, z2;
    calibrated = false;
    /* Issue PD0=0 commands once so PENIRQ is enabled after controller power-up. */
    Touch_GetRaw(&x, &y, &z1, &z2);
}

bool Touch_IsPressed(void)
{
    return !LL_GPIO_IsInputPinSet(TCH_IRQ_GPIO_Port, TCH_IRQ_Pin);
}

void Touch_SetCalibration(const TouchCalibration *cal)
{
    if (cal != NULL) {
        active_calibration = *cal;
        calibrated = true;
    }
}

bool Touch_ReadRawPoint(uint16_t *x, uint16_t *y)
{
    uint16_t rx, ry, z1, z2;
    if (x == NULL || y == NULL || !Touch_IsPressed()) return false;
    Touch_GetRaw(&rx, &ry, &z1, &z2);
    if (!Touch_IsPressed() || z1 < 80 || z2 < z1 || rx == 0 || ry == 0 ||
        rx >= 4095 || ry >= 4095) return false;
    *x = rx;
    *y = ry;
    return true;
}

bool Touch_GetPoint(uint16_t *x, uint16_t *y)
{
    uint16_t rx, ry;
    return calibrated && Touch_ReadRawPoint(&rx, &ry) &&
           TouchCal_Apply(&active_calibration, rx, ry, x, y);
}

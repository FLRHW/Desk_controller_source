/*
 * fonts.h
 *
 *  Created on: Jul 13, 2025
 *      Author: Felipe
 */

#ifndef INC_FONTS_H_
#define INC_FONTS_H_

#include <stdint.h>

#define	CHARHEIGHT			23
#define CHARWIDTH			11

#define FONT_FIRST_CHAR 32U
#define FONT_LAST_CHAR 126U
#define FONT_GLYPH_COUNT (FONT_LAST_CHAR - FONT_FIRST_CHAR + 1U)

/* Expanded once during LCD initialization, then treated as read-only.
 * RAM is traded for flash; glyph dimensions, rows and lookup addresses stay stable. */
extern uint16_t font11x23[FONT_GLYPH_COUNT][CHARHEIGHT];
void Font_Init(void); /* Call before any glyph lookup; ILI9341_Init does this. */

/* Accept unsigned bytes so signed char cannot index before the table.
 * Unsupported control/extended bytes render as '?' in every text path. */
static inline const uint16_t *Font_Glyph(uint8_t character)
{
    unsigned index = (character >= FONT_FIRST_CHAR && character <= FONT_LAST_CHAR)
                   ? character - FONT_FIRST_CHAR : '?' - FONT_FIRST_CHAR;
    return font11x23[index];
}


#endif /* INC_FONTS_H_ */

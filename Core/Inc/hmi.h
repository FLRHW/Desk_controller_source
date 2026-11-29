/*
 * hmi.h
 *
 *  Created on: Jul 18, 2025
 *      Author: Felipe
 */

#ifndef INC_HMI_H_
#define INC_HMI_H_


void hmi_main(void);
void uTIM2_IRQHandler(void);
void uDMA1_Channel3_IRQHandler(void);
void uDMA1_Channel4_IRQHandler(void);


void Beep_Stop(void);
void Beep_Tick(void);
void Beep_TimerIRQ(void);
#endif

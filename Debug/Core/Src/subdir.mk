################################################################################
# Automatically-generated file. Do not edit!
# Toolchain: GNU Tools for STM32 (14.3.rel1)
################################################################################

# Add inputs and outputs from these tool invocations to the build variables 
C_SRCS += \
../Core/Src/ILI9341_driver.c \
../Core/Src/device_settings.c \
../Core/Src/fonts.c \
../Core/Src/hmi.c \
../Core/Src/desk_usb.c \
../Core/Src/watchdog.c \
../Core/Src/main.c \
../Core/Src/stm32g4xx_hal_msp.c \
../Core/Src/stm32g4xx_it.c \
../Core/Src/syscalls.c \
../Core/Src/sysmem.c \
../Core/Src/system_stm32g4xx.c \
../Core/Src/touch.c \
../Core/Src/touch_calibration.c  \
../Core/Src/motor_control.c \
../Core/Src/motor_io.c \
../Core/Src/encoder.c \
../Core/Src/encoder_io.c

OBJS += \
./Core/Src/ILI9341_driver.o \
./Core/Src/device_settings.o \
./Core/Src/fonts.o \
./Core/Src/hmi.o \
./Core/Src/desk_usb.o \
./Core/Src/watchdog.o \
./Core/Src/main.o \
./Core/Src/stm32g4xx_hal_msp.o \
./Core/Src/stm32g4xx_it.o \
./Core/Src/syscalls.o \
./Core/Src/sysmem.o \
./Core/Src/system_stm32g4xx.o \
./Core/Src/touch.o \
./Core/Src/touch_calibration.o  \
./Core/Src/motor_control.o \
./Core/Src/motor_io.o \
./Core/Src/encoder.o \
./Core/Src/encoder_io.o

C_DEPS += \
./Core/Src/ILI9341_driver.d \
./Core/Src/device_settings.d \
./Core/Src/fonts.d \
./Core/Src/hmi.d \
./Core/Src/desk_usb.d \
./Core/Src/watchdog.d \
./Core/Src/main.d \
./Core/Src/stm32g4xx_hal_msp.d \
./Core/Src/stm32g4xx_it.d \
./Core/Src/syscalls.d \
./Core/Src/sysmem.d \
./Core/Src/system_stm32g4xx.d \
./Core/Src/touch.d \
./Core/Src/touch_calibration.d  \
./Core/Src/motor_control.d \
./Core/Src/motor_io.d \
./Core/Src/encoder.d \
./Core/Src/encoder_io.d


# Each subdirectory must supply rules for building sources it contributes
Core/Src/%.o Core/Src/%.su Core/Src/%.cyclo: ../Core/Src/%.c Core/Src/subdir.mk
	arm-none-eabi-gcc "$<" -mcpu=cortex-m4 -std=gnu11 -g3 -DDEBUG -DSTM32G431xx -DUSE_FULL_LL_DRIVER -DUSE_HAL_DRIVER -c -I../Core/Inc -I../Drivers/STM32G4xx_HAL_Driver/Inc -I../Drivers/CMSIS/Device/ST/STM32G4xx/Include -I../Drivers/CMSIS/Include -I../Drivers/STM32G4xx_HAL_Driver/Inc/Legacy -I../USB_Device/App -I../USB_Device/Target -I../Middlewares/ST/STM32_USB_Device_Library/Core/Inc -I../Middlewares/ST/STM32_USB_Device_Library/Class/CDC/Inc -Os -flto -ffunction-sections -fdata-sections -Wall -fstack-usage -fcyclomatic-complexity -MMD -MP -MF"$(@:%.o=%.d)" -MT"$@" --specs=nano.specs -mfpu=fpv4-sp-d16 -mfloat-abi=hard -mthumb -o "$@"

clean: clean-Core-2f-Src

clean-Core-2f-Src:
	-$(RM) ./Core/Src/watchdog.o ./Core/Src/watchdog.d ./Core/Src/watchdog.su ./Core/Src/watchdog.cyclo
	-$(RM) ./Core/Src/encoder.o ./Core/Src/encoder.d ./Core/Src/encoder.su ./Core/Src/encoder.cyclo ./Core/Src/encoder_io.o ./Core/Src/encoder_io.d ./Core/Src/encoder_io.su ./Core/Src/encoder_io.cyclo
	-$(RM) ./Core/Src/motor_control.o ./Core/Src/motor_control.d ./Core/Src/motor_control.su ./Core/Src/motor_control.cyclo ./Core/Src/motor_io.o ./Core/Src/motor_io.d ./Core/Src/motor_io.su ./Core/Src/motor_io.cyclo
	-$(RM) ./Core/Src/ILI9341_driver.cyclo ./Core/Src/ILI9341_driver.d ./Core/Src/ILI9341_driver.o ./Core/Src/ILI9341_driver.su ./Core/Src/device_settings.cyclo ./Core/Src/device_settings.d ./Core/Src/device_settings.o ./Core/Src/device_settings.su ./Core/Src/fonts.cyclo ./Core/Src/fonts.d ./Core/Src/fonts.o ./Core/Src/fonts.su ./Core/Src/hmi.cyclo ./Core/Src/desk_usb.cyclo ./Core/Src/hmi.d ./Core/Src/desk_usb.d ./Core/Src/hmi.o ./Core/Src/desk_usb.o ./Core/Src/hmi.su ./Core/Src/desk_usb.su ./Core/Src/main.cyclo ./Core/Src/main.d ./Core/Src/main.o ./Core/Src/main.su ./Core/Src/stm32g4xx_hal_msp.cyclo ./Core/Src/stm32g4xx_hal_msp.d ./Core/Src/stm32g4xx_hal_msp.o ./Core/Src/stm32g4xx_hal_msp.su ./Core/Src/stm32g4xx_it.cyclo ./Core/Src/stm32g4xx_it.d ./Core/Src/stm32g4xx_it.o ./Core/Src/stm32g4xx_it.su ./Core/Src/syscalls.cyclo ./Core/Src/syscalls.d ./Core/Src/syscalls.o ./Core/Src/syscalls.su ./Core/Src/sysmem.cyclo ./Core/Src/sysmem.d ./Core/Src/sysmem.o ./Core/Src/sysmem.su ./Core/Src/system_stm32g4xx.cyclo ./Core/Src/system_stm32g4xx.d ./Core/Src/system_stm32g4xx.o ./Core/Src/system_stm32g4xx.su ./Core/Src/touch.cyclo ./Core/Src/touch.d ./Core/Src/touch.o ./Core/Src/touch.su ./Core/Src/touch_calibration.cyclo ./Core/Src/touch_calibration.d ./Core/Src/touch_calibration.o ./Core/Src/touch_calibration.su

.PHONY: clean-Core-2f-Src



# Runs on the simulated Pi when you press Run. gpiozero and RPi.GPIO work as on a real board.
from gpiozero import LED
from RPLCD.i2c import CharLCD
#from picamera2 import Picamera2
from signal import pause
import neopixel
import board

from hardware.button_controller import ButtonController

#picam2 = Picamera2()
#config = picam2.create_preview_configuration(transform=Transform(hflip=True))
#picam2.configure(config)
#picam2.start()

LCD_EXPANDER = 'PCF8574'
LCD_ADDRESS = 0X27
STRIP_PIN = board.D18
STRIP_LEDS = 8
YELLOW_BUTTON_PIN = 25
BLUE_BUTTON_PIN = 8
WHITE_BUTTON_PIN = 7
RED_BUTTON_PIN = 21


# picam2.capture_array("main") - doesnt work because no numpy/opencv

class HardwareController():
  """co-ordinate the hardware operation of rackform"""

  def __init__(self, exercise_list, yellow_button_pin, blue_button_pin, white_button_pin, red_button_pin, strip_pin, strip_leds, lcd_expander="PCF8574", lcd_address=0x27):
    '''Initialise main hardware components for the Hardware Controller, as well as any data it needs'''
    self.exercises = exercise_list
    self.exercise_index = 0
    self.current_exercise = self.exercise_list[self.exercise_index]
    self.button_controller = ButtonController(yellow_button_pin, blue_button_pin, white_button_pin, red_button_pin)

    self.lcd = CharLCD(lcd_expander, lcd_address)
    self.strip = neopixel.NeoPixel(strip_pin, strip_leds)

    self.lcd.write_string('Hello, Welcome to Rackform')

  def display_select_menu(self):
    self.current_exercise = self.exercises[self.exercise_index]
    self.lcd.write_string(f'select {self.current_exercise}')
    





    


from gpiozero import Button

class ButtonController():
    """handles button input, returning a numerical value associated with that button"""
    def __init__(self, yellow_button_pin, blue_button_pin, white_button_pin, red_button_pin):
        self.yellow_button = Button(yellow_button_pin)
        self.blue_button = Button(blue_button_pin)
        self.white_button = Button(white_button_pin)
        self.red_button = Button(red_button_pin)

    def get_input(self):

        if self.red_button.is_pressed:
            return 1

        elif self.blue_button.is_pressed:
            return 2

        elif self.yellow_button.is_pressed:
            return 3

        elif self.white_button.is_pressed:
            return 4

        return None


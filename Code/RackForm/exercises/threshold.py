class Threshold:
    def __init__(self, name, angle_name, value, type_of, message, severity, personalisation):
        self.__name = name
        self.__value = value
        self.__type = type_of
        self.__severity = severity
        self.__angle_name = angle_name
        self.__message = message
        self.personalisation_vals = personalisation

    def get_value(self):
        return self.__value

    def get_type(self):
        return self.__type
    
    def get_severity(self):
        return self.__severity

    def get_message(self):
        return self.__message

    def get_angle_val(self, angle_dict):
        '''Returns the value of the angle in this threshold. returns none if the angle is not found'''
        try:
            return angle_dict[self.__angle_name]
        except KeyError:
            return

    def exceeded(self, angle_val):
        '''checks if threshold is exceeded. returns True if so'''
        if angle_val is None:
            return False
        
        if self.__type == 'min':
            return angle_val < self.__value
        elif self.__type == 'max':
            return angle_val > self.__value


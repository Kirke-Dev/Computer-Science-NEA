import threading
import queue
import pyttsx3
import time
class SpeechController():
    def __init__(self):
        self.speech_queue = queue.Queue()
        self.danger_queue = queue.Queue()
        self.danger_active = False
        self.speaking_danger = False
        self.danger_event = threading.Event()
        self.thread_active = False
        self.speech_thread = threading.Thread(target=self.speak_message) 


    def add_message(self, severity, message):
        # message is a tuple of form (message, severity)
        # this function will validate that the message is different and should actually be added.
        # It may also determine (in the case of danger) to interrupt the current speech and 
        # signals to the caller that the engine needs to be stopped
        #if message["severity"] == 'DANGER':
        #    self.danger_active = True
        #    self.danger_message = message["message"]
        if severity == "DANGER":
            if not self.danger_active:
                self.danger_active = True
            self.danger_queue.put(message)
            self.danger_event.set()
        elif not self.danger_active:
            self.speech_queue.put(message)

    def __deal_with_danger(self):
        """Stop current spoken message, activate danger message"""
        self.engine.stop()
        while not self.danger_queue.empty():
            message = self.danger_queue.get()
            self.engine.say(message)
            self.engine.runAndWait()
        self.danger_event.clear()

    
    def speak_message(self):
        self.engine = pyttsx3.init()
        while self.thread_active:
            # check for items in danger queue
            # if item in danger queue, then deal with it
            # then check for items in normal queue
            # if item, then start speaking it
            # for every word spoken, check for a danger alert
            # if there is a danger alert, then deal with the danger
            # otherwise carry on speaking until the queues are clear
            if self.danger_event.is_set():
                self.__deal_with_danger()
            elif not self.speech_queue.empty():
                while not self.danger_event.is_set():
                    message = self.speech_queue.get()
                    if message is None:
                        break
                    
                    self.engine.say(message)
                    print("Starting speech")
                    self.engine.runAndWait()
                    print("Speech finished")



    def start(self):
        self.thread_active = True
        self.speech_thread.start()


    def shutdown(self):
        self.thread_active = False
        controller.speech_thread.join()
        

controller = SpeechController()

controller.add_message('hey guys, stephen hawking here')
controller.add_message('hahahahahahahahahahahahahahahahaha')


controller.start()
print('is this working')
print('concurrent dreams')

controller.shutdown()
import threading
import queue
import pyttsx3

class SpeechController():
    def __init__(self):
        self.speech_queue = queue.Queue()
        self.current_messages = []
        self.thread_active = False
        self.speech_thread = threading.Thread(target=self.speak_messages)
        
    def add_message(self, severity, message):
        if message not in self.current_messages:
            self.speech_queue.put(message)
            self.current_messages.append(message)
            return True
        return False

    def speak_messages(self):
        self.engine = pyttsx3.init()
        try:
            while self.thread_active:
                try:
                    message = self.speech_queue.get(timeout=0.1)
                except queue.Empty:
                    continue
                try:
                    if not self.thread_active:
                        break
                    self.engine.say(message)
                    self.engine.runAndWait()
                finally:
                    self.current_messages.remove(message)
                    self.speech_queue.task_done()
        finally:
            self.engine.stop()

        def start(self):
                self.thread_active = True
                self.speech_thread.start()

    
    def shutdown(self):
        self.thread_active = False
        self.speech_thread.join()
        while True:
            try:
                self.speech_queue.get_nowait()
                self.speech_queue.task_done()
            except queue.Empty:
                break

        self.current_messages.clear()

